# template-sync: shared
"""Exercise the actual OS lock with separate processes and different project directories."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from Tools.Unreal import Common
from Tools.Unreal.Common import editor_guard as guard


class LockTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))

    def test_process_contention_and_owner_exit(self):
        code = """
import sys
from Tools.Unreal.Common.editor_guard import Lease, Busy
try:
    held = Lease(sys.argv[1], "switch", "other")
except Busy:
    sys.exit(17)
# Process exit without an explicit release must drop the lock.
"""
        def child():
            return subprocess.run([sys.executable, "-B", "-c", code, str(self.folder)],
                                  cwd=Path(__file__).resolve().parents[3], timeout=15).returncode
        first = guard.Lease(self.folder, "blueprint", "session-a")
        try:
            self.assertEqual(child(), 17)
            with self.assertRaises(guard.Busy):
                guard.Lease(self.folder, "settings", "session-a")
            with self.assertRaises(PermissionError):
                first.authorize("unrelated")
            with TemporaryDirectory() as second:
                guard.Lease(second, "settings", "another").release()
        finally:
            first.release()
        self.assertEqual(child(), 0)
        guard.Lease(self.folder, "PIE", "session-b").release()

    def test_edit_exception_and_active_play(self):
        world = False
        mocks = {"vibeue": Obj(exec_tool=lambda *args: world),
                 "Tools.Unreal.Common.scenario": Obj(KEY="_fixture_editor_lock")}
        with patch.dict(sys.modules, mocks), patch.object(guard, "_folder", return_value=self.folder), \
                patch.object(Common, "runtime", Obj(world=lambda pie: None), create=True):
            with self.assertRaisesRegex(ValueError, "aborted"):
                with guard.edit("switch", "one"):
                    with self.assertRaises(guard.Busy), guard.edit("write", "two"):
                        self.fail("concurrent write")
                    raise ValueError("aborted")
            world = True
            with self.assertRaises(guard.Busy), guard.edit("write", "two"):
                self.fail("editing during play")
            world = False
            with patch.object(guard.session, "invalidate") as invalidate:
                with guard.edit("write", "two"):
                    self.assertEqual(invalidate.call_count, 1)
                self.assertEqual(invalidate.call_count, 2)
