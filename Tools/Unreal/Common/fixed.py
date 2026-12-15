# template-sync: shared
"""One non-blocking PIE job per editor, driven by VibeUE scenario ticks."""
import builtins
import json
import time
import re
import traceback

import unreal
from .runtime import checked, output, package, world, write

from .scenario import KEY
from . import diagnostics, editor_guard, retries

FLOW = unreal.WorkflowService
PERF = unreal.PerformanceService
TERMINAL = {"passed", "failed", "cancelled"}


def step(method):
    return dict(action="python_assert", expected="True",
                expression=f"__import__('builtins').{KEY}.{method}()")


class Job:
    def __init__(self, suite):
        self.suite = suite
        self.recent, self.incident = [], None
        self.previous = checked(PERF.get_background_throttling())["throttling_enabled"]
        self.next_poll = 0
        self.handle = None
        self.error = None
        self.stopping = None
        self.last_report = time.monotonic()

    def tick(self):
        try:
            if not self.suite.done:
                diagnostics.advance(self)
            return True
        except Exception:
            self.error = traceback.format_exc()
            raise

    def complete(self):
        if not self.suite.done:
            diagnostics.capture_failure(self)
            self.error = f"Readiness limit reached: {self.suite.state}, {package(world(True))}"
            raise TimeoutError(self.error)
        return True

    def watch(self, delta):
        # Covers cancelled scenarios and clients that disconnect after enqueue.
        if time.monotonic() >= self.next_poll:
            self.next_poll = time.monotonic() + 1
            try:
                status(self.id)
            except Exception:
                if getattr(builtins, KEY, None) is self and time.monotonic() - self.last_report > 90:
                    self.error = "Native report unavailable"
                    try:
                        FLOW.cancel_scenario(self.id)
                    finally:
                        self.close(dict(id=self.id, status="failed", steps=[], teardownSucceeded=False))
                raise

    def release(self):
        if getattr(builtins, KEY, None) is self:
            delattr(builtins, KEY)
        try:
            if self.handle is not None:
                unreal.unregister_slate_post_tick_callback(self.handle)
                self.handle = None
        finally:
            self.lease.release()

    def close(self, report):
        import vibeue
        active = bool(world(True) or vibeue.exec_tool("EditorToolset.EditorAppToolset", "IsPIERunning"))
        if active:
            if self.stopping is None:
                self.stopping = time.monotonic()
            if time.monotonic() - self.stopping < 15:
                return False
            self.error = "PIE still active after teardown"
        try:
            restored = None
            try:
                checked(PERF.set_background_throttling(self.previous))
                restored = checked(PERF.get_background_throttling())["throttling_enabled"]
                if restored is not self.previous:
                    raise RuntimeError("Background throttling restoration failed")
            except Exception as exc:
                self.error = f"Throttle restore failed: {exc}"
            data = dict(scenario=self.id, name=self.suite.name, status=report["status"],
                        error=self.error or report.get("error"), teardown=not active and report.get("teardownSucceeded"),
                        previous=self.previous, throttling=restored, state=self.suite.state, results=self.suite.results)
            if self.incident:
                data["incident"] = self.incident
            diagnostics.collect_project_log(data, output(), report)
            retries.finish(self.lease.history, self.lease.scope, data,
                           lambda record: write(output() / (self.id + ".json"), record), report)
            return True
        finally:
            self.release()


def start(suite):
    lease = editor_guard.start_pie(suite)
    try:
        if package(world()) != suite.entry or suite.done is not False:
            raise RuntimeError(f"Open {suite.entry} before running, current: {package(world())}")
        checks = getattr(suite, "checks", 120)
        if type(checks) is not int or checks < 1:
            raise ValueError("Provide a positive check count")
        job = Job(suite)
        job.lease = lease
        steps = [dict(action="start_pie"), dict(action="wait_for_pie", timeout_seconds=30)]
        steps += [step("tick"), dict(action="wait", seconds=0.2)] * checks
        steps.append(step("complete"))
        spec = dict(name=suite.name, steps=steps, teardown=dict(stop_pie=True))
    except BaseException:
        lease.release()
        raise
    setattr(builtins, KEY, job)
    try:
        checked(PERF.set_background_throttling(False))
        queued = checked(FLOW.run_scenario(json.dumps(spec, ensure_ascii=False)))
        job.id = queued["scenarioId"]
        job.handle = unreal.register_slate_post_tick_callback(job.watch)
        return dict(queued, cancelPermit=lease.permit)
    except BaseException:
        try:
            if hasattr(job, "id"):
                FLOW.cancel_scenario(job.id)
        finally:
            try:
                PERF.set_background_throttling(job.previous)
            finally:
                job.release()
        raise


def status(scenario_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", scenario_id) or scenario_id.startswith("job-"):
        raise ValueError("Expected a fixed scenario ID")
    report = json.loads(FLOW.get_scenario(scenario_id))
    if report.get("id") != scenario_id:
        raise RuntimeError(report)
    job = getattr(builtins, KEY, None)
    summary = output() / (scenario_id + ".json")
    if job and getattr(job, "id", None) == scenario_id:
        job.last_report = time.monotonic()
        if report["status"] in TERMINAL and not job.close(report):
            return dict(status="running", teardown=None, summary=None, failed=[])
    result = dict(status=report["status"], teardown=report.get("teardownSucceeded"),
                  failed=[s for s in report["steps"] if s["status"] == "failed"],
                  summary=str(summary) if summary.exists() else None)
    if result["summary"] and report["status"] in TERMINAL:
        data = json.loads(summary.read_bytes())
        result["diagnosis"] = diagnostics.summarize(data, report, folder=summary.parent)
        if result["failed"]:
            result["failed"] = [result["diagnosis"]["error"]]
    return result


def cancel(scenario_id, *, permit):
    job = getattr(builtins, KEY, None)
    if not job or getattr(job, "id", None) != scenario_id or scenario_id.startswith("job-"):
        raise ValueError("No matching project job")
    job.lease.authorize(permit)
    FLOW.cancel_scenario(scenario_id)
    return status(scenario_id)
