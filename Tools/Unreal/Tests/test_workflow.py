# template-sync: shared
"""Offline, no assets. Simulate changed plans, editor state, partial operations and cold reads."""
from copy import deepcopy
from graphlib import CycleError
import importlib
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import Mock, patch

from Tools.Unreal import Common
from Tools.Unreal.Blueprint import dependencies
from Tools.Unreal.Common import diagnostics, editor_guard, session, workflow


LEVEL, A, B = "/Game/Example/TestMap", "/Game/Example/Consumer", "/Game/Example/Base"


class Workflow(unittest.TestCase):
    def setUp(self):
        self.world = LEVEL
        self.play = None
        self.rows = []
        self.dirty = []
        self.actor_scan = Mock(return_value=["first", "second"])
        self.adapter = Obj(root=lambda: Path(__file__).resolve().parents[3], __file__=__file__,
                           world=lambda pie=False: self.play if pie else self.world, package=lambda x: x,
                           output=lambda: Path("results"),
                           write=lambda p, data: self.rows.append(deepcopy(data)))
        ue = Obj(EditorActorSubsystem=object,
                 get_editor_subsystem=lambda _: Obj(get_all_level_actors=self.actor_scan),
                 EditorLoadingAndSavingUtils=Obj(get_dirty_map_packages=lambda: [],
                                                 get_dirty_content_packages=lambda: self.dirty))
        self.enterContext(patch.dict(sys.modules, unreal=ue))
        self.enterContext(patch.object(Common, "runtime", self.adapter, create=True))
        self.enterContext(patch.object(editor_guard, "_acquire", return_value=Mock()))
        self.edges = [dict(relation="depends_on", asset=A, target=B)]
        self.enterContext(patch.object(dependencies, "live", return_value=Obj(edges=lambda: self.edges)))
        self.version = {A: 1, B: 1}
        self.inspect = lambda p: dict(before=dict(version=self.version[p]), intent=dict(version=2))
        self.steps = {n: Mock(return_value=True) for n in ("change", "compile_asset", "save", "verify")}

    def test_one_scan_per_call_and_summary(self):
        readers = dict(names=lambda actors: list(actors), count=lambda actors: [len(actors)])
        r = workflow.read_batch(LEVEL, readers, limit=1)
        self.assertEqual(r["checks"]["names"], dict(total=2, sample=["first"]))
        self.assertEqual(self.rows[-1]["results"]["names"], ["first", "second"])
        self.actor_scan.assert_called_once()
        self.actor_scan.return_value = ["new"]
        self.assertEqual(workflow.read_batch(LEVEL, readers)["actor_count"], 1)
        self.assertIsNone(workflow.read_batch(LEVEL, readers, actors=False)["actor_count"])
        self.assertEqual(self.actor_scan.call_count, 2)

    def test_reject_pie_world_change_wrong_root_or_object(self):
        self.play = LEVEL
        with self.assertRaises(RuntimeError):
            workflow.read_batch(LEVEL, {"count": len})
        self.actor_scan.assert_not_called()
        self.play = None
        with self.assertRaises(TypeError):
            workflow.read_batch(LEVEL, {"bad": lambda _: [object()]})
        def switch(_):
            self.world = "/Game/Example/Other"
            return []
        with self.assertRaises(RuntimeError):
            workflow.read_batch(LEVEL, {"switch": switch})
        self.adapter.root = lambda: Path("different")
        with self.assertRaises(RuntimeError):
            workflow.read_batch(self.world, {"scan": list})
        self.assertEqual(self.rows, [])

    def test_order_and_scope(self):
        self.assertEqual(workflow.order([A, B, B], [], after={A: [B]})["order"], [B, A])
        self.assertEqual(workflow.order([A], self.edges)["order"], [A])
        with self.assertRaises(CycleError):
            workflow.order([A, B], self.edges, after={B: [A]})
        with self.assertRaises(ValueError):
            workflow.order([A], [], after={A: [B]})
        with self.assertRaises(ValueError):
            workflow.order([A, A.lower()], [])

    def plan(self):
        return workflow.preview(LEVEL, [A, B, A], self.inspect)

    def run_plan(self, plan):
        return workflow.apply(plan, "test", self.inspect, **self.steps)

    def test_ordered_once_and_guarded(self):
        result = self.run_plan(self.plan())
        self.assertEqual(result["order"], [B, A])
        for op in self.steps.values():
            self.assertEqual([c.args[0] for c in op.call_args_list], [B, A])
        self.assertEqual(self.rows[-1]["status"], "completed")
        self.assertEqual(len(self.rows[-1]["completed"]), 8)
        editor_guard._acquire.assert_called_once()

    def test_stale_or_busy_never_starts(self):
        plan = self.plan()
        self.version[A] += 1
        with self.assertRaisesRegex(RuntimeError, "Stale"):
            self.run_plan(plan)
        plan = self.plan()
        self.edges.clear()
        with self.assertRaisesRegex(RuntimeError, "Stale"):
            self.run_plan(plan)
        self.dirty.append(Obj(get_name=lambda: A))
        with self.assertRaisesRegex(RuntimeError, "Unsaved"):
            self.run_plan(plan)
        editor_guard._acquire.side_effect = editor_guard.Busy("held")
        with self.assertRaises(editor_guard.Busy):
            self.run_plan(plan)
        self.steps["change"].assert_not_called()

    def test_partial_failure_blocks_save_and_later_packages(self):
        self.steps["compile_asset"].return_value = None
        with self.assertRaisesRegex(RuntimeError, "Missing explicit"):
            self.run_plan(self.plan())
        self.steps["save"].assert_not_called()
        self.steps["change"].assert_called_once_with(B)
        self.assertEqual(self.rows[-1]["current"], [B, "compile"])
        self.assertEqual(self.rows[-1]["status"], "stopped")

    def test_unexpected_dirty_package_stops_before_save(self):
        def compile_one(_):
            self.dirty.append(Obj(get_name=lambda: "/Game/Example/Unrelated"))
            return True
        self.steps["compile_asset"].side_effect = compile_one
        with self.assertRaisesRegex(RuntimeError, "Unrelated"):
            self.run_plan(self.plan())
        self.steps["save"].assert_not_called()

    def test_side_effect_rechecks_next_package(self):
        def save(_):
            self.version[A] += 1
            return True
        self.steps["save"].side_effect = save
        with self.assertRaisesRegex(RuntimeError, "Target changed"):
            self.run_plan(self.plan())
        self.assertEqual(self.rows[-1]["current"], [A, "recheck"])
        self.steps["change"].assert_called_once_with(B)


class SessionTests(unittest.TestCase):
    def test_fixed_driver_preserves_first_exception(self):
        ue = Mock()
        adapter = Mock()
        adapter.checked.return_value = dict(throttling_enabled=True)
        suite = Obj(state="touch", done=False, advance=Mock(side_effect=AssertionError("first")),
                    failure_probe=Mock(return_value=dict(enabled=False)))
        with patch.dict(sys.modules, {"unreal": ue, "Tools.Unreal.Common.runtime": adapter,
                                      "Tools.Unreal.Common.scenario": Obj(KEY="_test_fixed")}), patch.object(
                Common, "fixed", None, create=True):
            sys.modules.pop("Tools.Unreal.Common.fixed", None)
            fixed = importlib.import_module("Tools.Unreal.Common.fixed")
            job = fixed.Job(suite)
            with self.assertRaisesRegex(AssertionError, "first"):
                job.tick()
            self.assertIn("AssertionError: first", job.error)
            self.assertEqual(job.incident, dict(recent=["touch"], observations=dict(enabled=False)))

    def test_exclusive_timing_and_failure(self):
        with patch.object(session, "monotonic", side_effect=[0, 1, 2, 5, 8, 10]):
            ctx = session.Session()
            with ctx.phase("outer"):
                with self.assertRaises(ValueError), ctx.phase("inner"):
                    raise ValueError("stop")
            t = ctx.summary()["timing"]
        self.assertEqual(t["wall_ms"], 10000)
        self.assertEqual(t["unclassified_ms"], 3000)
        self.assertEqual(t["phases"]["outer"]["elapsed_ms"], 4000)
        self.assertEqual(t["phases"]["inner"], dict(calls=1, failures=1, elapsed_ms=3000))

    def test_high_risk_cannot_reuse(self):
        ctx = session.Session(high_risk=True)
        with patch.object(session.sections, "_document", return_value="# Guide\n## Test\ntext"):
            for _ in range(2):
                self.assertIn("text", ctx.document("guide", title="Test"))
        self.assertEqual(ctx.stats()["document"]["hits"], 0)

    def test_wait_is_offline_bounded_and_no_verdict(self):
        with patch.dict(sys.modules, unreal=object()), self.assertRaises(RuntimeError):
            diagnostics.wait_for_summary("id", "reports", 1)
        with self.assertRaises(ValueError):
            diagnostics.wait_for_summary("../id", "reports", 1)
        with patch.object(Path, "is_file", return_value=False), patch.object(
                diagnostics.time, "monotonic", side_effect=[0, 2]):
            self.assertFalse(diagnostics.wait_for_summary("id", "reports", 1))
        with patch.object(Path, "is_file", return_value=True):
            self.assertTrue(diagnostics.wait_for_summary("job-test", "reports", 1))

    def test_probe_exception_cannot_hide_failure_or_reprobe(self):
        for probe in [Mock(side_effect=RuntimeError("probe")), Mock(return_value={"raw": "private"}),
                      Mock(return_value={"length": float("nan")})]:
            suite = Obj(state="check", advance=Mock(side_effect=AssertionError("initial")), failure_probe=probe)
            job = Obj(suite=suite, recent=list("abcde"), incident=None)
            with self.assertRaisesRegex(AssertionError, "initial"):
                diagnostics.advance(job)
            diagnostics.capture_failure(job)
            probe.assert_called_once()
            self.assertEqual(job.incident["recent"], ["b", "c", "d", "e", "check"])
            self.assertIn("probe_error", job.incident)
            self.assertNotIn("observations", job.incident)
