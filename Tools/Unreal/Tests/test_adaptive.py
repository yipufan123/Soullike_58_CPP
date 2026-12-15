# template-sync: shared
"""Drive native windows in memory, with the same one-step transitions as the editor."""
import builtins
import importlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import Mock, patch

from Tools.Unreal import Common
from Tools.Unreal.Common import editor_guard, retries


class Windows(unittest.TestCase):
    def setUp(self):
        self.world = False
        self.suite = Obj(entry="TestMap", name="test", state="start", done=False,
                         advance=self.advance, results={})
        self.after = 9
        self.calls = 0
        self.specs = []
        self.reports = {}
        self.throttled = True
        self.ue = Mock()
        self.flow = self.ue.WorkflowService
        self.flow.run_scenario.side_effect = self.run_native
        self.flow.get_scenario.side_effect = lambda sid: json.dumps(self.reports[sid])
        self.flow.cancel_scenario.side_effect = lambda sid: self.reports[sid].update(status="cancelled")
        perf = self.ue.PerformanceService
        perf.get_background_throttling.side_effect = lambda: dict(throttling_enabled=self.throttled)
        perf.set_background_throttling.side_effect = self.set_throttle
        perf.stop_pie.side_effect = self.stop
        self.saved = []
        self.runtime = Obj(root=lambda: Path(__file__).resolve().parents[3], checked=lambda arg: arg,
                           output=lambda: Path("test-output"), write=lambda p, d: self.saved.append(d),
                           world=lambda pie=False: "TestMap" if not pie or self.world else None,
                           package=lambda x: x)
        self.key = "_fixture_window_job"
        sc = Obj(KEY=self.key)
        mocks = {"unreal": self.ue, "vibeue": Obj(exec_tool=lambda *args: self.world),
                 "Tools.Unreal.Common.scenario": sc, "Tools.Unreal.Common.runtime": self.runtime}
        self.enterContext(patch.dict(sys.modules, mocks))
        self.enterContext(patch.object(Common, "runtime", self.runtime, create=True))
        self.enterContext(patch.object(Common, "adaptive", None, create=True))
        sys.modules.pop("Tools.Unreal.Common.adaptive", None)
        self.driver = importlib.import_module("Tools.Unreal.Common.adaptive")
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(editor_guard, "_folder", return_value=self.folder))

    def tearDown(self):
        if hasattr(builtins, self.key):
            getattr(builtins, self.key).release()

    def set_throttle(self, enabled):
        self.throttled = enabled

    def stop(self):
        self.world = False
        return {}

    def advance(self):
        self.calls += 1
        if self.calls == self.after:
            self.suite.done = True
            self.suite.state = "complete"

    def run_native(self, payload):
        sid = "part-" + str(len(self.specs))
        self.specs.append(json.loads(payload))
        self.reports[sid] = dict(id=sid, status="running", steps=[])
        return dict(scenarioId=sid)

    def start(self):
        result = self.driver.start(self.suite)
        self.root = result["scenarioId"]
        self.permit = result["cancelPermit"]
        self.job = getattr(builtins, self.key)
        self.assertFalse(self.throttled)

    def window(self):
        job = self.job
        spec = self.specs[-1]
        r = self.reports[job.active]
        for i, s in enumerate(spec["steps"]):
            action = s["action"]
            row = dict(index=i, action=action, status="passed")
            if action == "start_pie":
                self.world = True
            if action == "python_assert":
                try:
                    if s["expression"].endswith(".complete()"):
                        job.complete()
                    else:
                        job.tick()
                except Exception:
                    row.update(status="failed", error="Python assertion failed")
            if action == "wait":
                self.assertEqual(s["seconds"], 0.2)
            r["steps"].append(row)
            if row["status"] == "failed":
                break
        ok = r["steps"][-1]["status"] == "passed"
        r.update(status="passed" if ok else "failed", passed=ok, teardownSucceeded=True)
        if spec["teardown"]["stop_pie"]:
            self.stop()
        job.poll()

    def test_multiple_windows_and_final_confirmation(self):
        self.start()
        self.window()
        self.assertEqual(self.driver.status(self.root)["status"], "running")
        self.assertTrue(self.world)
        self.window()
        self.assertEqual(self.calls, 9)
        self.assertEqual(self.saved, [])
        self.window()
        result, = self.saved
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["scheduled"], 16)
        self.assertEqual(result["advances"], 9)
        self.assertEqual(len(result["segments"]), 3)
        self.assertTrue(result["confirmed"] and result["teardown"] and self.throttled)
        self.assertFalse(self.world or hasattr(builtins, self.key))
        self.ue.unregister_slate_post_tick_callback.assert_called_once()

    def test_unchanged_limit_and_last_tick(self):
        self.after = 120
        self.start()
        for _ in range(16):
            self.window()
        self.assertEqual((self.calls, self.saved[0]["status"]), (120, "passed"))

    def test_timeout_is_not_success(self):
        self.after = 121
        self.start()
        for _ in range(16):
            self.window()
        self.assertEqual(self.calls, 120)
        self.assertIn("Readiness", self.saved[0]["error"])
        self.assertEqual(self.saved[0]["status"], "failed")

    def test_failure_stops_and_restores(self):
        self.suite.advance = Mock(side_effect=AssertionError("wrong result"))
        self.suite.failure_probe = Mock(side_effect=lambda: dict(active=self.world, distance=0.25))
        self.start()
        self.window()
        self.assertEqual(self.saved[0]["status"], "failed")
        self.suite.failure_probe.assert_called_once()
        self.assertEqual(self.saved[0]["incident"], dict(recent=["start"],
                                                      observations=dict(active=True, distance=0.25)))
        self.assertIn("wrong result", self.saved[0]["error"])
        self.assertFalse(self.world)
        self.assertTrue(self.throttled)
        self.assertEqual(len(self.specs), 1)

    def test_cancellation_during_second_window(self):
        self.start()
        self.window()
        with self.assertRaises(PermissionError):
            self.driver.status(self.root, cancel=True, permit="unrelated")
        self.flow.cancel_scenario.assert_not_called()
        self.job.lease.authorize(self.permit)
        self.job.poll(cancel=True)
        self.flow.cancel_scenario.assert_called_once_with("part-1")
        self.assertEqual(self.saved[0]["status"], "cancelled")
        self.assertFalse(self.world)
        self.assertTrue(self.throttled)

    def test_lock_spans_windows_and_releases_on_exception(self):
        self.start()
        self.window()
        with self.assertRaises(editor_guard.Busy):
            editor_guard.Lease(self.folder, "map", "another")
        self.job.poll(cancel=True)
        editor_guard.Lease(self.folder, "map", "another").release()

    def test_repeat_failure_blocks_enqueue(self):
        self.suite.advance = Mock(side_effect=AssertionError("wrong result"))
        for count in (1, 2):
            self.start()
            self.window()
            self.assertEqual(self.saved[-1]["retry"]["failures"], count)
        with self.assertRaises(retries.RetryBlocked):
            self.start()
        self.assertEqual(len(self.specs), 2)
        self.assertTrue(self.throttled)
        editor_guard.Lease(self.folder, "asset", "test").release()

    def test_do_not_stop_unowned_pie(self):
        self.start()
        self.world = True
        self.reports[self.job.active].update(status="failed", steps=[
            dict(action="start_pie", status="passed", actual="already running")])
        self.job.poll()
        self.assertTrue(self.world)
        self.ue.PerformanceService.stop_pie.assert_not_called()
        self.assertEqual(self.saved[0]["status"], "failed")

    def test_bad_enqueue_restores(self):
        self.flow.run_scenario.side_effect = RuntimeError("Queue unavailable")
        with self.assertRaises(RuntimeError):
            self.start()
        self.assertTrue(self.throttled)
        self.assertFalse(hasattr(builtins, self.key))

    def test_later_enqueue_failure_and_original_false(self):
        self.throttled = False
        self.start()
        self.flow.run_scenario.side_effect = RuntimeError("queue failed")
        self.window()
        self.assertFalse(self.world)
        self.assertFalse(self.throttled)
        self.assertEqual(self.saved[0]["status"], "failed")

    def test_stop_request_is_not_exit(self):
        self.after = 2
        self.start()
        self.window()
        self.stop = lambda: None
        self.window()
        self.assertEqual(self.saved, [])
        self.assertFalse(self.throttled)
        self.world = False
        self.job.poll()
        self.assertTrue(self.saved[0]["teardown"] and self.throttled)

    def test_teardown_timeout(self):
        self.after = 2
        self.start()
        self.window()
        self.stop = lambda: None
        self.window()
        self.job.stop_time -= 16
        self.job.poll()
        self.assertFalse(self.saved[0]["teardown"])
        self.assertEqual(self.saved[0]["status"], "failed")
        self.assertTrue(self.throttled)

    def test_fail_closed_on_incomplete_native_result(self):
        self.start()
        self.reports[self.job.active].update(status="passed", passed=True, teardownSucceeded=True)
        self.job.watch(0.1)
        self.assertEqual(self.saved[0]["status"], "failed")

    def test_busy(self):
        self.world = True
        with self.assertRaises(RuntimeError):
            self.start()
        self.flow.run_scenario.assert_not_called()

    def test_restore_failure_rejects_pass(self):
        self.after = 1
        self.start()
        self.window()
        self.ue.PerformanceService.set_background_throttling.side_effect = lambda v: None
        self.window()
        self.assertEqual(self.saved[0]["status"], "failed")
        self.assertFalse(hasattr(builtins, self.key))


if __name__ == "__main__":
    unittest.main()
