# template-sync: shared
"""Only whole jobs count. Compare identical payload scopes with an explicit encoder."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from Tools.Unreal.Common import metrics
from Tools.Unreal.Tests.test_diagnostics import native, summary


class Metrics(unittest.TestCase):
    def setUp(self):
        self.data = {
            "local/f.json": summary("f"),
            "native/f.json": dict(native("f", ["wait"]), durationMs=35, name="检查"),
            "local/job-a.json": dict(summary("job-a"), segments=["a", "b"], scheduled=1,
                                     advances=1, durationMs=10, confirmed=True, name="检查"),
            "native/a.json": dict(native("a", ["start_pie", "wait_for_pie", "python_assert", "wait"]),
                                  durationMs=5, name="检查 [1]"),
            "native/b.json": dict(native("b"), durationMs=4, name="检查 [2]"),
        }
        self.enterContext(patch.object(Path, "is_file", lambda p: p.as_posix() in self.data))
        self.enterContext(patch.object(Path, "read_bytes", lambda p: json.dumps(self.data[p.as_posix()]).encode()))

    def report(self, *ids, **kw):
        return metrics.report("local", list(ids), native_dir="native", **kw)

    def test_elapsed_dedup_and_units(self):
        m = self.report("f", "job-a", "f")
        t = m["totals"]
        self.assertEqual((t["jobs"], t["duplicate_ids"], t["windows"], t["sum_duration_ms"]), (2, 1, 3, 45))
        self.assertEqual(t["unverified"], 0)
        self.assertNotIn("tokens", t)
        self.assertEqual(t["bytes"]["full"], sum(r["bytes"]["full"] for r in m["jobs"]))
        self.assertEqual(m["jobs"][1]["scheduled"], 1)
        self.assertEqual(m["jobs"][1]["advances"], 1)
        with self.assertRaises(ValueError):
            self.report("a", "job-a")

    def test_single_parse_per_document_and_fresh_next_call(self):
        reads = []
        def load(path):
            reads.append(path.as_posix())
            return json.dumps(self.data[reads[-1]]).encode()
        with patch.object(Path, "read_bytes", load):
            self.report("f", "job-a", "f")
            self.assertCountEqual(reads, self.data.keys())
            self.data["native/f.json"]["passed"] = False
            self.assertEqual(self.report("f")["totals"]["unverified"], 1)

    def test_exact_payload_accounting(self):
        def fake(texts):
            self.assertEqual(len(texts), 2)
            self.assertEqual(json.loads(texts[0]), [self.data["local/f.json"], self.data["native/f.json"]])
            self.assertEqual(json.loads(texts[1])["scenario"], "f")
            return [23, 7]
        m = self.report("f", counter=fake, encoding="test")
        self.assertEqual(m["totals"]["tokens"]["saved"], 16)
        self.assertEqual(m["encoding"], "test")
        for response in ([], [1, -1], [1, True]):
            with self.assertRaises(ValueError):
                self.report("f", counter=lambda texts: response, encoding="test")
        with self.assertRaises(ValueError):
            self.report("f", counter=fake)

    def test_incomplete_or_mislabelled_evidence(self):
        self.data["native/f.json"].pop("durationMs")
        self.data["local/f.json"].pop("previous")
        self.data["native/b.json"]["name"] = "Other"
        result = self.report("f", "job-a")
        self.assertEqual(result["totals"]["unverified"], 2)
        self.assertIsNone(result["totals"]["sum_duration_ms"])
        self.assertEqual(result["jobs"][1]["verdict"], "failed")
        self.data["native/b.json"].update(name="检查 [2]", compileResults=[{"success": False}])
        self.assertEqual(self.report("job-a")["jobs"][0]["verdict"], "failed")
        with self.assertRaises(ValueError):
            self.report("../not-valid")
        with self.assertRaises(ValueError):
            self.report()
