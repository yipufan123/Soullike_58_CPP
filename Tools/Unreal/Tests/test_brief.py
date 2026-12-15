# template-sync: shared
"""Equivalence and failure paths for compact reviews. No editor needed."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from Tools.Unreal.Blueprint import brief
from Tools.Unreal.Tests.test_connections import simple, folded
from Tools.Unreal.Tests.test_refactor import audited
from Tools.Unreal.Validation import refactor


def report(asset="Example"):
    g = audited(simple())
    g["asset"] = asset
    g["findings"] = [dict(level="review", rule="note", nodes=["b"])]
    return dict(grid=16, set_helpers=[], graphs=[g])


class ReviewTests(unittest.TestCase):
    def test_history_is_retained_only_on_disk(self):
        old = report()
        case = dict(before=old, after=old, graph="Main")
        result = brief.check(old, old, ["Main"])
        self.assertEqual(result, refactor.verify_batch({"Main": case}))
        small = brief.summary(result)
        self.assertEqual(small, dict(passed=True, requires_review=True, checked=1,
                                     errors=0, review=0, existing=1))
        self.assertEqual(brief.detail(result, "Main", "existing")["items"][0]["rule"], "note")

    def test_new_errors_first_and_pages_do_not_change_verdict(self):
        old, new = report(), report()
        findings = new["graphs"][0]["findings"]
        findings += [deepcopy(findings[0]), dict(level="error", rule="bad", nodes=["a"])]
        result = brief.check(old, new, ["Main"])
        first = brief.summary(result, 1)
        second = brief.summary(result, 1, first["issues"]["next"])
        self.assertEqual((first["existing"], first["review"], first["errors"]), (1, 1, 1))
        self.assertEqual(first["issues"]["items"][0]["rule"], "bad")
        self.assertEqual(second["issues"]["items"][0]["rule"], "note")
        self.assertNotIn("next", second["issues"])
        self.assertFalse(second["passed"])

    def test_wire_diff_and_expectations(self):
        old, new = report(), report()
        wire = new["graphs"][0]["wires"].pop()
        bad = brief.check(old, new, ["Main"], {"Main": {"required": [wire]}})
        self.assertFalse(brief.summary(bad)["passed"])
        self.assertEqual(brief.summary(bad)["changes"]["Main"]["logical.removed"], 1)
        self.assertEqual(brief.detail(bad, "Main", "logical.removed")["items"], [wire])
        good = brief.check(old, new, ["Main"], {"Main": {"removed": [wire]}})
        self.assertTrue(brief.summary(good)["passed"])
        with self.assertRaises(ValueError):
            brief.check(old, new, ["Main"], {"Typo": {}})

    def test_compilation_defaults_and_incomplete_composites(self):
        old = audited(folded())
        for field, value in [("compile_status", "Error"), ("findings", None)]:
            new = deepcopy(old)
            new["graphs"][1][field] = value
            self.assertFalse(brief.summary(brief.check(old, new, ["Main"]))["passed"])
        new = deepcopy(old)
        new["graphs"].pop()
        small = brief.summary(brief.check(old, new, ["Main"]))
        self.assertFalse(small["passed"])
        self.assertEqual(small["incomplete"], ["Main"])
        new = deepcopy(old)
        new["graphs"][0]["nodes"]["a"]["defaults"]["param"] = "changed"
        result = brief.check(old, new, ["Main"])
        self.assertEqual(brief.detail(result, "Main", "structural_nodes")["items"], ["a"])
        self.assertFalse(brief.summary(result)["passed"])

    def test_detail_guid_and_pages(self):
        sample = report()
        page = brief.detail(sample, "Main", limit=1)
        self.assertEqual(page["items"][0]["guid"], "a")
        self.assertEqual(brief.detail(sample, "Main", offset=page["next"])["items"][0]["guid"], "b")
        self.assertEqual(brief.detail(sample, "Main", node="b")["wires"]["total"], 1)
        with self.assertRaises(KeyError):
            brief.detail(sample, "Main", node="missing")
        with self.assertRaises(ValueError):
            brief.detail(sample, "Main", limit=0)
        with self.assertRaises(ValueError):
            brief.detail(sample, "Wrong")

    def test_invalid_baselines_fail_closed(self):
        for old in (report("Another"), dict(report(), grid=8), {}, dict(report(), set_helpers=["Init"])):
            self.assertFalse(brief.summary(brief.check(old, report(), ["Main"]))["passed"])


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.folder = (Path.cwd() / "mock-reports").resolve()
        self.files = {}
        reader = patch.object(Path, "read_text", lambda path, **kwargs: self.files[path])
        reader.start()
        self.addCleanup(reader.stop)
        runtime = SimpleNamespace(output=lambda: self.folder,
                                  write=lambda p, v: self.files.update({p: json.dumps(v)}))
        mods = patch.dict(sys.modules, {"Tools.Unreal.Common.runtime": runtime,
                                       "Tools.Unreal.Blueprint.audit": SimpleNamespace(audit=self.capture)})
        mods.start()
        self.addCleanup(mods.stop)
        self.calls = []

    def capture(self, asset, names, **options):
        self.calls.append((asset, names, options))
        if asset == "Broken":
            raise RuntimeError("Unavailable")
        data = report(asset)
        path = self.folder / f"graphs-{len(self.calls)}.json"
        graphs = []
        for name in names:
            g = dict(data["graphs"][0], graph=name)
            if name == "Dirty":
                g["compile_status"] = "Dirty"
            graphs.append(g)
        data["graphs"] = graphs
        self.files[path] = json.dumps(data)
        return dict(report=str(path), graphs=[dict(name=n, errors=0, review=1, nodes=2, wires=1)
                                               for n in names])

    def test_multi_asset_one_call_each_and_partial_failure(self):
        req = [dict(asset="Broken", graphs=["Main"]), dict(asset="Example", graphs=["Main", "Aux", "Main"])]
        out = brief.batch(req)
        self.assertFalse(out["Broken"]["passed"])
        self.assertIsNone(out["Example"]["passed"])
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.calls[1][1], ["Main", "Aux"])
        self.assertTrue(self.calls[1][2]["include_composites"])
        again = brief.batch([dict(req[1], before=out["Example"]["report"])])["Example"]
        self.assertTrue(again["passed"])
        self.assertEqual(again["existing"], 2)
        self.assertEqual(brief.detail(again["comparison"], "Aux", "existing")["total"], 1)

    def test_no_false_success_or_missing_requests(self):
        req = dict(asset="Example", graphs=["Dirty"])
        self.assertFalse(brief.batch([req])["Example"]["passed"])
        self.assertFalse(brief.batch([dict(req, expect={"Dirty": {}})])["Example"]["passed"])
        self.assertFalse(brief.batch([dict(req, before="graphs-missing.json")])["Example"]["passed"])
        with self.assertRaises(ValueError):
            brief.batch([req, req])
        with self.assertRaises(ValueError):
            brief.batch([])

    def test_report_path_is_scoped(self):
        for path in (self.folder.parent / "graphs-other.json", self.folder / "other.json"):
            self.files[path] = "{}"
            with self.assertRaises(ValueError):
                brief.detail(path, "Main")


if __name__ == "__main__":
    unittest.main()
