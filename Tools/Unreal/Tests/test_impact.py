# template-sync: shared
"""Offline checks for selection, completeness and evidence identity."""
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from Tools.Unreal.Blueprint import dependencies, impact

A, B, C, LEVEL = "/Example/A", "/Example/B", "/Example/C", "/Example/Map"
SUITES = ("buttons", "panel", "login")
ROUTES = {A: ("buttons",), B: ("panel", "buttons"), C: ("login",)}


class Impact(unittest.TestCase):
    def setUp(self):
        self.idx = dependencies.Index()
        self.idx._graph(A, "Click", [])
        self.idx.packages.extend([A, B, C])
        self.changes = {A: ["Click"]}

    def edge(self, asset, target, relation="referenced_by"):
        self.idx._rows.append(dict(asset=asset, target=target, relation=relation))

    def plan(self, **kw):
        return impact.plan(self.changes, self.idx, ROUTES, SUITES, terminals=[LEVEL], **kw)

    def test_reverse_closure_cycles_union_and_leaf(self):
        self.edge(B, A, "depends_on")
        self.edge(B, A)
        self.edge(A, C, "depends_on")
        self.edge(B, LEVEL)
        p = self.plan()
        self.assertEqual(p["suites"], ["buttons", "panel"])
        self.assertEqual((p["via"], p["terminals"]), ({A: None, B: A}, [LEVEL]))
        self.changes[C] = []
        self.assertEqual(self.plan()["suites"], list(SUITES))
        self.assertNotIn("graph:" + C, self.plan()["checks"])

    def test_all_pages_and_missing_coverage(self):
        for i in range(55):
            self.edge(A, "/Example/Other" + str(i))
        self.edge(A, B)
        self.idx.packages.remove(B)
        p = self.plan()
        self.assertIn("missing_package:" + B, p["fallback"])
        self.assertIn("unmapped:/Example/Other54", p["fallback"])
        self.assertEqual(p["suites"], list(SUITES))
        self.assertIn("coverage", p["checks"])

    def test_ambiguous_call_and_dynamic_never_narrow(self):
        self.idx._graph(B, "Run", [("x", "K2Node_CallFunction", "Click")],
                        lambda key: Obj(node_id=key, function_name="Click", function_class=A + ".A_C"))
        self.assertTrue(self.plan()["callers"][0]["confirmed"])
        self.assertEqual(self.plan()["suites"], ["buttons", "panel"])
        self.assertIn("dynamic", self.plan(dynamic=True)["fallback"])
        self.idx._graph(C, "Run", [("y", "K2Node_CallFunction", "Click")])
        self.assertTrue(self.plan()["fallback"][0].startswith("ambiguous_call"))
        self.changes[A] = ["Absent"]
        self.assertTrue(self.plan()["fallback"][0].startswith("missing_graph"))

    def test_invalid_input_or_failed_read(self):
        for bad in ({}, {"A": []}, {A: "Click"}, {A: [""]}):
            with self.assertRaises(ValueError):
                impact.plan(bad, self.idx, ROUTES, SUITES)
        with self.assertRaises(ValueError):
            impact.plan(self.changes, self.idx, {A: ("unknown",)}, SUITES)
        with patch.object(dependencies, "live", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            impact.live(self.changes, ROUTES, SUITES)

    def test_matching_recent_job_and_complete_checks(self):
        p = self.plan()
        key = "job-20301214T000000Z-A"
        p["since"] = "20301213T235900Z"
        result = dict(name="Controls", scenario=key, status="passed", verdict="passed", teardown=True,
                      restored=True, reasons=[])
        checks = {"graph:" + A: dict(passed=True, report="file", comparison="file", checked=1,
                                    requires_review=False),
                  "preflight": dict(passed=True, checked=2), "scope": dict(passed=True, evidence="checked")}
        def run(**jobs):
            return impact.accept(p, checks, jobs, {"buttons": "Controls"}, ".")
        with patch.object(impact.diagnostics, "read", return_value=result):
            self.assertEqual(run()["verdict"], "review")
            self.assertTrue(run(buttons=key)["passed"])
            with self.assertRaises(ValueError):
                run(buttons="20290101T000000Z-A")
            result["name"] = "Other"
            with self.assertRaises(ValueError):
                run(buttons=key)
            result.update(name="Controls", verdict="failed")
            self.assertEqual(run(buttons=key)["verdict"], "failed")
            result["verdict"] = "passed"
            checks.pop("scope")
            self.assertFalse(run(buttons=key)["passed"])

    def test_merge_keeps_earliest_requirements_and_manual_additions(self):
        before = self.plan()
        self.changes = {B: []}
        merged = impact.merge(before, self.plan(), mandatory=["login", "buttons"])
        self.assertEqual(merged["suites"], list(SUITES))
        self.assertIn("graph:" + A, merged["checks"])
