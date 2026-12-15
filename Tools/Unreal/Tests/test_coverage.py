# template-sync: shared
import unittest
from unittest.mock import patch

from Tools.Unreal.Blueprint import coverage, dependencies, impact

A, B, C = "/Example/A", "/Example/B", "/Example/C"
KEYS = ("main", "detail", "extra")


class Coverage(unittest.TestCase):
    def plan(self, graphs=(), **options):
        index = dependencies.Index()
        index.packages = [A]
        index.graphs = [(A, graph) for graph in graphs]
        result = impact.plan({A: list(graphs)}, index, {A: ["main"]}, KEYS)
        return coverage.assess(result, KEYS, **options)

    def test_escalate_never_shrink(self):
        self.assertEqual(self.plan()["risk"]["level"], "low")
        self.assertEqual(self.plan(["Start"])["risk"]["level"], "medium")
        for options in (dict(risks=["release"]), dict(critical=[A]), dict(unavailable=["main"])):
            p = self.plan(**options)
            self.assertEqual(p["risk"]["level"], "high")
            self.assertFalse(p["risk"]["reuse"])
            self.assertEqual(p["suites"], list(KEYS))
            self.assertIn("coverage", p["checks"])

    def test_untested_behavior_survives_merge_and_passing_suites(self):
        before = self.plan(behaviors=["new"])
        after = self.plan(behaviors=["new"], tests={"new": ["detail"]})
        self.assertEqual(after["suites"], ["main", "detail"])
        p = impact.merge(before, after)
        self.assertEqual(p["risk"]["level"], "high")
        self.assertEqual(p["gaps"], ["untested:new"])
        p["since"] = "20260101T000000Z"
        jobs = {k: "20260101T000001Z-" + k for k in KEYS}
        names = {k: k for k in KEYS}
        def passed(sid, folder):
            return dict(name=sid.split("-")[-1], scenario=sid, verdict="passed", status="passed",
                        teardown=True, restored=True, reasons=[])
        checks = {k: dict(passed=True, evidence="verified", checked=1) for k in p["checks"]}
        gap = checks.pop("gap:untested:new")
        with patch.object(impact.diagnostics, "read", side_effect=passed):
            result = impact.accept(p, checks, jobs, names, ".")
            self.assertFalse(result["passed"])
            self.assertEqual(result["coverage"]["missing_checks"], ["gap:untested:new"])
            checks["gap:untested:new"] = gap
            result = impact.accept(p, checks, jobs, names, ".")
            self.assertTrue(result["passed"])
            self.assertFalse(result["coverage"]["complete"])
            self.assertEqual(result["coverage"]["verified"], sorted(KEYS))
            p["suites"].remove("main")
            with self.assertRaises(ValueError):
                impact.accept(p, checks, {}, names, ".")

    def test_missing_cancelled_and_failed_are_not_verified(self):
        p = self.plan(risks=["interface"])
        audit = coverage.audit(p, {"main": "m", "detail": "d"}, {},
                               dict(review={"d": "unfinished"}, failures={"m": "failed"}, passed=False))
        self.assertEqual(audit["missing_suites"], ["extra"])
        self.assertEqual(audit["verified"], [])
        self.assertEqual(audit["unverified"], sorted(KEYS))
        self.assertFalse(audit["complete"])
