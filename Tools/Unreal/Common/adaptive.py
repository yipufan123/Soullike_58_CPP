# template-sync: shared
"""Nonblocking single-world PIE checks. Each window is a native scenario, not a verdict."""
import builtins
import json
import re
import time
import traceback
from pathlib import Path

from . import diagnostics, editor_guard, retries, runtime
from .scenario import KEY
import unreal

FLOW = unreal.WorkflowService
PERF = unreal.PerformanceService
WINDOW = 8
LIMIT = 120


def _id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", value):
        raise ValueError("Invalid scenario ID")
    return value


def _step(method):
    return dict(action="python_assert", expected="True",
                expression=f"__import__('builtins').{KEY}.{method}()")


def _busy():
    import vibeue
    return bool(runtime.world(True) or vibeue.exec_tool("EditorToolset.EditorAppToolset", "IsPIERunning"))


def _throttle(enabled):
    runtime.checked(PERF.set_background_throttling(enabled))
    actual = runtime.checked(PERF.get_background_throttling())["throttling_enabled"]
    if actual is not enabled:
        raise RuntimeError("Background throttling mismatch")
    return actual


class Job:
    def __init__(self, suite):
        self.suite = suite
        self.recent, self.incident = [], None
        self.previous = runtime.checked(PERF.get_background_throttling())["throttling_enabled"]
        self.started = time.monotonic()
        self.window_start = self.started
        self.next_poll = 0
        self.handle = self.error = self.outcome = self.active = None
        self.owned = self.final = self.confirmed = False
        self.used = self.calls = 0
        self.parts = []
        self.failure = {}
        self.logs = []
        self.teardown = None
        self.recorded = False

    def enqueue(self):
        steps = []
        if not self.parts:
            steps.extend([dict(action="start_pie"), dict(action="wait_for_pie", timeout_seconds=30)])
        self.final = self.suite.done or self.used == LIMIT
        if self.final:
            steps.append(_step("complete"))
        else:
            size = min(WINDOW, LIMIT - self.used)
            steps += [_step("tick"), dict(action="wait", seconds=0.2)] * size
            self.used += size
        self.expected = len(steps)
        spec = dict(name=f"{self.suite.name} [{len(self.parts) + 1}]", steps=steps,
                    teardown=dict(stop_pie=self.final))
        result = runtime.checked(FLOW.run_scenario(json.dumps(spec, ensure_ascii=False)))
        self.active = _id(result["scenarioId"])
        if self.active in self.parts:
            raise RuntimeError("Duplicate scenario ID")
        self.parts.append(self.active)
        self.window_start = time.monotonic()
        if len(self.parts) == 1:
            self.id = "job-" + self.active
            self.path = runtime.output() / (self.id + ".json")

    def report(self):
        r = json.loads(FLOW.get_scenario(self.active))
        if r.get("id") != self.active or r.get("status") not in ("running", "passed", "failed", "cancelled"):
            raise RuntimeError("Missing or mismatched native report")
        return r

    def _claim(self, report):
        steps = report.get("steps") or []
        if len(self.parts) == 1 and steps:
            first = steps[0]
            self.owned = (first.get("action") == "start_pie" and first.get("status") == "passed"
                          and first.get("actual") != "already running")

    def _world(self):
        if not self.owned or runtime.package(runtime.world(True)) != self.suite.entry:
            raise RuntimeError("Unexpected PIE ownership or map")

    def tick(self):
        try:
            if not self.owned:
                self._claim(self.report())
            self._world()
            if not self.suite.done:
                self.calls += 1
                diagnostics.advance(self)
            return True
        except Exception:
            self.error = traceback.format_exc()
            raise

    def complete(self):
        self._world()
        if self.error or self.suite.done is not True:
            diagnostics.capture_failure(self)
            self.error = self.error or f"Readiness limit reached: {self.suite.state}"
            raise TimeoutError(self.error)
        self.confirmed = True
        return True

    def watch(self, delta):
        if time.monotonic() >= self.next_poll:
            self.next_poll = time.monotonic() + 0.15
            self.poll()

    def fail(self, message):
        self.outcome = "failed"
        self.error = (self.error + "\n" if self.error else "") + message

    def finish(self, state):
        self.outcome = state
        self.stop_time = time.monotonic()
        # A native teardown result only acknowledges the request. Wait for actual exit.
        if self.owned and not self.final and runtime.world(True):
            try:
                self._world()
                runtime.checked(PERF.stop_pie())
            except Exception as exc:
                self.fail(f"PIE stop failed: {exc}")
        self.close_when_idle()

    def close_when_idle(self):
        if self.owned and _busy():
            if time.monotonic() - self.stop_time < 15:
                return
            self.fail("PIE still active after teardown")
        self.teardown = not _busy() and self.teardown is not False
        restored = None
        try:
            restored = _throttle(self.previous)
        except Exception as exc:
            self.fail(f"Throttle restore failed: {exc}")
        try:
            data = dict(scenario=self.id, name=self.suite.name, status=self.outcome, state=self.suite.state,
                        error=self.error, failure=self.failure, segments=self.parts, teardown=self.teardown,
                        log_issues=self.logs,
                        previous=self.previous, throttling=restored, confirmed=self.confirmed,
                        durationMs=round((time.monotonic() - self.started) * 1000),
                        advances=self.calls, scheduled=self.used, results=self.suite.results)
            if self.incident:
                data["incident"] = self.incident
            diagnostics.collect_project_log(data, self.path.parent)
            retries.finish(self.lease.history, self.lease.scope, data,
                           lambda record: runtime.write(self.path, record))
            self.recorded = True
        finally:
            self.release()

    def release(self):
        if getattr(builtins, KEY, None) is self:
            delattr(builtins, KEY)
        try:
            if self.handle is not None:
                unreal.unregister_slate_post_tick_callback(self.handle)
                self.handle = None
        finally:
            self.lease.release()

    def poll(self, cancel=False):
        if self.outcome:
            self.close_when_idle()
            return
        try:
            report = self.report()
            self._claim(report)
            if report["status"] == "running":
                if not cancel and time.monotonic() - self.window_start < 90:
                    return
                if not cancel:
                    self.fail("Native window timeout")
                FLOW.cancel_scenario(self.active)
                report = self.report()
            rows = report.get("steps", [])
            if len(self.logs) < 2:
                self.logs = (self.logs + diagnostics.log_issues(report))[:2]
            self.failure = next((s for s in rows if s.get("status") == "failed"), {})
            state = report["status"]
            if self.final:
                self.teardown = report.get("teardownSucceeded") is True
            if self.outcome == "failed" or state == "failed" or self.error:
                self.error = self.error or report.get("error", "Native assertion failed")
                outcome = "failed"
            elif cancel or state == "cancelled":
                outcome = "cancelled"
            elif (state != "passed" or report.get("passed") is not True or not self.owned
                  or report.get("teardownSucceeded") is not True or len(rows) != self.expected
                  or any(row.get("status") != "passed" or row.get("index") != i
                         for i, row in enumerate(rows))):
                raise RuntimeError("Incomplete native window")
            elif self.final:
                if not self.confirmed or self.suite.done is not True:
                    raise RuntimeError("Final confirmation missing")
                outcome = "passed"
            else:
                self._world()
                self.enqueue()
                return
        except Exception as exc:
            self.fail(str(exc))
            outcome = "failed"
            try:
                FLOW.cancel_scenario(self.active)
            except Exception as cancel_error:
                self.fail(f"Cancel failed: {cancel_error}")
        self.finish(outcome)


def start(suite):
    if runtime.root() != Path(__file__).resolve().parents[3]:
        raise RuntimeError("Wrong project")
    lease = editor_guard.start_pie(suite)
    try:
        if runtime.package(runtime.world()) != suite.entry or suite.done is not False:
            raise RuntimeError("Check entry world and initial state")
        job = Job(suite)
        job.lease = lease
    except BaseException:
        lease.release()
        raise
    setattr(builtins, KEY, job)
    try:
        _throttle(False)
        job.handle = unreal.register_slate_post_tick_callback(job.watch)
        job.enqueue()
        return dict(success=True, scenarioId=job.id, status="running", reportPath=str(job.path),
                    cancelPermit=lease.permit)
    except BaseException:
        try:
            if job.active:
                FLOW.cancel_scenario(job.active)
        finally:
            try:
                _throttle(job.previous)
            finally:
                job.release()
        raise


def status(scenario_id, *, cancel=False, permit=None):
    """Poll only the matching managed job. Never interpret a passed window as a completed run."""
    path = runtime.output() / (_id(scenario_id) + ".json")
    job = getattr(builtins, KEY, None)
    if job and getattr(job, "id", None) == scenario_id:
        if cancel:
            job.lease.authorize(permit)
        job.poll(cancel)
        if not job.recorded:
            return dict(status="running", part=job.active, state=job.suite.state, advances=job.calls,
                        teardown=None, summary=None, failed=[])
    data = json.loads(path.read_bytes())
    if data["scenario"] != scenario_id or not data.get("segments"):
        raise ValueError("Wrong job summary")
    brief = diagnostics.summarize(data, folder=path.parent)
    return dict(status=data["status"], teardown=data["teardown"], summary=str(path),
                failed=[brief["error"]] if "error" in brief else [], diagnosis=brief)
