# template-sync: shared
from tempfile import TemporaryDirectory
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from Tools.Unreal.Common import retries, session


READS = dict(current="state at callback", upstream="checked sender", downstream="read listener")


class Escalation(unittest.TestCase):
    def setUp(self):
        self.folder = self.enterContext(TemporaryDirectory())
        self.history = retries.History(self.folder)

    def test_gates_persist_and_recovery_resets(self):
        h = self.history
        self.assertEqual(h.record("door", "a", failure="x")["action"], "diagnose")
        with patch.object(session, "invalidate") as clear:
            gate = h.record("door", "b", failure="x")
            clear.assert_called_once()
        self.assertEqual(gate["action"], "reread")
        self.assertTrue(gate["blocked"])
        again = retries.History(self.folder)
        with self.assertRaises(retries.RetryBlocked):
            again.check("door")
        with self.assertRaises(retries.RetryBlocked):
            again.record("door", "c", verified=True)
        for attempt, fields in (("a", READS), ("b", {}), ("b", dict(READS, current=" "))):
            with self.assertRaises(ValueError):
                h.review(attempt, **fields)
        h.review("b", **READS)
        self.assertFalse(again.check("door")["blocked"])
        gate = again.record("door", "c", failure="x")
        self.assertEqual(gate["action"], "stop_and_replan")
        with self.assertRaises(ValueError):
            again.review("c", **READS)
        evidence = dict(READS, cause="late event", new_plan="wait for event")
        again.review("c", **evidence)
        again.record("door", "d", failure="x")
        with self.assertRaises(ValueError):
            again.review("d", **evidence)
        again.review("d", **dict(evidence, new_plan="change binding order"))
        self.assertEqual(h.record("door", "e", verified=True)["failures"], 0)
        self.assertEqual(h.record("door", "f", failure="x")["failures"], 1)

    def test_dedup_and_scope(self):
        obj = Obj(name="Guide", entry="Map", retry_variant=["One", True])
        a = retries.suite_scope(obj)
        obj.retry_variant[1] = False
        b = retries.suite_scope(obj)
        h = self.history
        for _ in range(3):
            self.assertEqual(h.record(a, "a", failure="one")["failures"], 1)
        with self.assertRaises(ValueError):
            h.record(b, "a", failure="one")
        self.assertEqual(h.record(b, "b", failure="one")["failures"], 1)
        self.assertEqual(h.record(a, "c", failure="two")["failures"], 1)
        self.assertEqual(h.record(a, "d", failure="one")["failures"], 2)
        self.assertFalse(h.check(b)["blocked"])

    def test_cancel_review_and_failed_persistence_do_not_reset(self):
        h = self.history
        h.record("scope", "a", failure="one")
        for status in ("cancelled", "passed"):
            saved = []
            retries.finish(h, "scope", dict(scenario="b", status=status), saved.append)
            self.assertNotIn("retry", saved[0])
            self.assertEqual(h.check("scope")["failures"], 1)
        def broken(gate):
            raise OSError("storage")
        with self.assertRaises(OSError):
            h.record("scope", "b", verified=True, save=broken)
        self.assertEqual(h.check("scope")["failures"], 1)

    def test_editor_investigation_invalidates_fingerprints(self):
        from Tools.Unreal.Common.editor_guard import Busy
        ctx = session.Session()
        ctx._entries["sample"] = "cached"
        h = self.history
        with self.assertRaises(Busy), retries.attempt("edit", "busy", history=h):
            raise Busy("occupied")
        for i in range(2):
            with self.assertRaises(RuntimeError), retries.attempt("edit", str(i), history=h):
                raise RuntimeError("Wrong node")
        self.assertFalse(ctx._entries)
        with self.assertRaises(retries.RetryBlocked), retries.attempt("edit", "new", history=h):
            self.fail("unexpected retry")
        h.review("1", **READS)
        with retries.attempt("edit", "new", history=h) as result:
            result.update(verified=True, evidence="retested")
        self.assertEqual(h.check("edit")["action"], "verified")
