"""One non-blocking PIE job per editor, driven by VibeUE scenario ticks."""
import builtins
import json
import re
import time
import traceback

import unreal
from .runtime import checked, output, package, world, write

FLOW = unreal.WorkflowService
PERF = unreal.PerformanceService
KEY = "_ue_blueprint_pie_job"
TERMINAL = {"passed", "failed", "cancelled"}


def step(method):
    return dict(action="python_assert", expected="True",
                expression=f"__import__('builtins').{KEY}.{method}()")


class Job:
    def __init__(self, suite):
        self.suite = suite
        self.previous = checked(PERF.get_background_throttling())["throttling_enabled"]
        self.next_poll = 0
        self.handle = None
        self.error = None

    def tick(self):
        try:
            if not self.suite.done:
                self.suite.advance()
            return True
        except Exception:
            self.error = traceback.format_exc()
            raise

    def complete(self):
        if not self.suite.done:
            self.error = f"Readiness limit reached: {self.suite.state}, {package(world(True))}"
            raise TimeoutError(self.error)
        return True

    def watch(self, delta):
        # Covers cancelled scenarios and clients that disconnect after enqueue.
        if time.monotonic() >= self.next_poll:
            self.next_poll = time.monotonic() + 1
            status(self.id)

    def close(self, report):
        PERF.set_background_throttling(self.previous)
        restored = checked(PERF.get_background_throttling())["throttling_enabled"]
        if restored != self.previous:
            raise RuntimeError("Background throttling restoration failed")
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None
        delattr(builtins, KEY)
        return write(output() / (self.id + ".json"), dict(
            scenario=self.id, status=report["status"], error=self.error or report.get("error"),
            teardown=report.get("teardownSucceeded"), throttling=restored,
            state=self.suite.state, results=self.suite.results))


def start(suite):
    import vibeue
    if hasattr(builtins, KEY) or world(True) or vibeue.exec_tool(
            "EditorToolset.EditorAppToolset", "IsPIERunning"):
        raise RuntimeError("PIE or another automation job is active")
    if package(world()) != suite.entry:
        raise RuntimeError(f"Open {suite.entry} before running, current: {package(world())}")
    job = Job(suite)
    # VibeUE 5.0 has wait_for_pie but no wait_for_world. Each tick inspects
    # current state once. Remaining ticks after success never repeat interactions.
    steps = [dict(action="start_pie"), dict(action="wait_for_pie", timeout_seconds=30)]
    checks = getattr(suite, "checks", 120)
    if not isinstance(checks, int) or checks < 1:
        raise ValueError("A positive integer is required for the check count")
    steps += [step("tick"), dict(action="wait", seconds=0.2)] * checks
    steps.append(step("complete"))
    spec = dict(name=suite.name, steps=steps, teardown=dict(stop_pie=True))
    setattr(builtins, KEY, job)
    try:
        checked(PERF.set_background_throttling(False))
        queued = checked(FLOW.run_scenario(json.dumps(spec, ensure_ascii=False)))
        job.id = queued["scenarioId"]
        job.handle = unreal.register_slate_post_tick_callback(job.watch)
        return queued
    except Exception:
        if hasattr(job, "id"):
            FLOW.cancel_scenario(job.id)
        PERF.set_background_throttling(job.previous)
        delattr(builtins, KEY)
        raise


def status(scenario_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", scenario_id):
        raise ValueError("Invalid scenario ID")
    report = json.loads(FLOW.get_scenario(scenario_id))
    if report.get("id") != scenario_id:
        raise RuntimeError(report)
    job = getattr(builtins, KEY, None)
    summary = output() / (scenario_id + ".json")
    if job and job.id == scenario_id and report["status"] in TERMINAL:
        job.close(report)
    return dict(status=report["status"], teardown=report.get("teardownSucceeded"),
                failed=[s for s in report.get("steps", []) if s["status"] == "failed"],
                summary=str(summary) if summary.exists() else None)
