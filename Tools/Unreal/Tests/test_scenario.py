"""Exercise cleanup and entry guards without connecting to a running editor."""
import builtins
import importlib
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.editor = MagicMock()
        self.vibe = MagicMock()
        self.vibe.exec_tool.return_value = False
        self.flow = self.editor.WorkflowService
        self.perf = self.editor.PerformanceService
        self.perf.get_background_throttling.return_value = '{"success":true,"throttling_enabled":true}'
        self.perf.set_background_throttling.return_value = '{"success":true}'
        self.flow.run_scenario.return_value = '{"success":true,"scenarioId":"sample"}'
        self.suite = MagicMock(entry="/Game/Test", done=False, results={}, state="loading", checks=10)
        self.suite.name = "Sample"
        self.enterContext(patch.dict(sys.modules, unreal=self.editor, vibeue=self.vibe))
        self.module = importlib.import_module("Tools.Unreal.Common.scenario")
        self.enterContext(patch.object(self.module, "world", side_effect=lambda pie=False: None if pie else "world"))
        self.enterContext(patch.object(self.module, "package", return_value="/Game/Test"))
        self.enterContext(patch.object(self.module, "output", return_value=Path("mock-output")))
        self.write = self.enterContext(patch.object(self.module, "write"))

    def tearDown(self):
        if hasattr(builtins, self.module.KEY):
            delattr(builtins, self.module.KEY)

    def test_refuse_active_pie_and_wrong_map(self):
        self.vibe.exec_tool.return_value = True
        with self.assertRaises(RuntimeError):
            self.module.start(self.suite)
        self.vibe.exec_tool.return_value = False
        self.suite.entry = "/Game/AnotherMap"
        with self.assertRaises(RuntimeError):
            self.module.start(self.suite)
        self.perf.set_background_throttling.assert_not_called()
        self.flow.run_scenario.assert_not_called()

    def test_enqueue_failure_restores_settings(self):
        self.flow.run_scenario.return_value = '{"success":false}'
        with self.assertRaises(RuntimeError):
            self.module.start(self.suite)
        self.perf.set_background_throttling.assert_called_with(True)
        self.assertFalse(hasattr(builtins, self.module.KEY))

    def test_cancel_or_fail(self):
        for terminal in ("cancelled", "failed"):
            self.module.start(self.suite)
            job = getattr(builtins, self.module.KEY)
            with self.assertRaises(TimeoutError):
                job.complete()
            self.flow.get_scenario.return_value = json.dumps(dict(
                id="sample", status=terminal, steps=[], teardownSucceeded=True))
            job.watch(0.1)
            self.assertFalse(hasattr(builtins, self.module.KEY))
            self.perf.set_background_throttling.assert_called_with(True)
            path, report = self.write.call_args.args
            self.assertEqual(path, Path("mock-output/sample.json"))
            self.assertEqual(report["status"], terminal)
            self.assertTrue(report["teardown"])
        self.assertEqual(self.editor.unregister_slate_post_tick_callback.call_count, 2)
