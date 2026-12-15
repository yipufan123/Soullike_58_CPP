"""Check map validation and the successful cleanup path with a fake editor."""
import builtins
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class SmokeTests(unittest.TestCase):
    def setUp(self):
        self.editor = MagicMock()
        self.vibe = MagicMock()
        self.vibe.exec_tool.return_value = False
        self.enterContext(patch.dict(sys.modules, unreal=self.editor, vibeue=self.vibe))
        self.smoke = importlib.import_module("Tools.Unreal.Regression.smoke")
        self.enterContext(patch.object(self.smoke, "require_asset"))
        self.enterContext(patch.object(self.smoke, "world", return_value=None))
        self.package = self.enterContext(patch.object(self.smoke, "package", return_value=""))

    def test_explicit_map_only(self):
        for bad in ("", "Map", "/Engine/Example", "/Game/A.A", "/Game/../Bad"):
            with self.assertRaises(ValueError):
                self.smoke.Smoke(bad)
        suite = self.smoke.Smoke("/Game/Example")
        suite.advance()
        self.assertFalse(suite.done)
        self.package.return_value = "/Game/Elsewhere"
        with self.assertRaises(AssertionError):
            suite.advance()

    def test_success_and_restore(self):
        api = self.smoke.scenario
        self.enterContext(patch.object(api, "package", return_value="/Game/Example"))
        self.enterContext(patch.object(api, "world", return_value=None))
        self.enterContext(patch.object(api, "output", return_value=Path("fake")))
        writer = self.enterContext(patch.object(api, "write"))
        api.PERF.get_background_throttling.return_value = '{"success":true,"throttling_enabled":false}'
        api.PERF.set_background_throttling.return_value = '{"success":true}'
        api.FLOW.run_scenario.return_value = '{"success":true,"scenarioId":"sample"}'
        api.FLOW.get_scenario.return_value = '{"status":"passed","id":"sample","teardownSucceeded":true}'
        self.package.return_value = "/Game/Example"
        try:
            self.smoke.start("/Game/Example")
            job = getattr(builtins, api.KEY)
            job.tick()
            self.assertTrue(job.complete())
            self.assertTrue(api.status("sample")["teardown"])
            self.assertEqual(writer.call_args.args[1]["results"]["map"], "/Game/Example")
            api.PERF.set_background_throttling.assert_called_with(False)
            self.assertFalse(hasattr(builtins, api.KEY))
        finally:
            if hasattr(builtins, api.KEY):
                delattr(builtins, api.KEY)
