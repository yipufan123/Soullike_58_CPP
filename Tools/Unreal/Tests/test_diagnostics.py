# template-sync: shared
"""A pass needs positive evidence. History can suggest a lead, never issue a verdict."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from Tools.Unreal.Common import diagnostics as d


def native(sid, steps=("python_assert",)):
    return dict(id=sid, status="passed", passed=True, teardownSucceeded=True,
                steps=[dict(index=i, action=name, status="passed") for i, name in enumerate(steps)])


def summary(sid="abc"):
    return dict(scenario=sid, status="passed", state="complete", results={},
                teardown=True, previous=False, throttling=False)


class Diagnostics(unittest.TestCase):
    def test_empty_delta_recovers_only_job_interval(self):
        base = Path(self.enterContext(TemporaryDirectory()))
        project = (base / base.name).with_suffix(".uproject")
        project.touch()
        logs = base / "Saved" / "Logs"
        logs.mkdir(parents=True)
        folder = logs.parent / "Results"
        raw = dict(native("abc"), logDelta="", startedAtIso="2026-01-01T02:03:04.000Z",
                   finishedAtIso="2026-01-01T02:03:06.000Z")
        self.assertIn("missing_project_log", d.summarize(summary(), raw, folder=folder)["reasons"])
        log = logs / (project.stem + "-backup-test.log")
        log.write_text("[2026.01.01-02.03.03:999][0]LogTest: Error: previous\n"
                       "[2026.01.01-02.03.05:000][1]LogTest: Started\n"
                       "[2026.01.01-02.03.06:001][2]LogTest: Error: later\n", encoding="utf8")
        self.assertEqual(d.summarize(summary(), raw, folder=folder)["verdict"], "passed")
        with log.open("a", encoding="utf8") as stream:
            stream.write("[2026.01.01-02.03.06:000][2]LogUI: Error: focus\n")
        for delta in ("", "x" * 50000):
            data = summary()
            d.collect_project_log(data, folder, dict(raw, logDelta=delta))
            self.assertEqual(data["project_log"]["lines"], 2)
            self.assertEqual(d.summarize(data, raw)["verdict"], "review")
        windows = base / "windows"
        windows.mkdir()
        for sid, sec in [("a", "04"), ("b", "06")]:
            (windows / (sid + ".json")).write_text(json.dumps(dict(raw, id=sid,
                startedAtIso=f"2026-01-01T02:03:{sec}.000Z",
                finishedAtIso=f"2026-01-01T02:03:{sec}.000Z")), encoding="utf8")
        data = dict(summary("job-a"), segments=["a", "b"])
        d.collect_project_log(data, folder, native_dir=windows)
        self.assertEqual(data["project_log"]["lines"], 2)
        self.assertIn("focus", data["project_log"]["errors"][0])

    def test_ids_and_legacy(self):
        data = summary()
        with self.assertRaises(ValueError):
            d.summarize(data, native("other"))
        with self.assertRaises(ValueError):
            d.read("../x", Path())
        self.assertEqual(d.summarize(data)["verdict"], "review")
        self.assertEqual(d.summarize(data, native("abc"))["verdict"], "passed")
        data.pop("previous")
        self.assertIsNone(d.summarize(data, native("abc"))["restored"])
        self.assertEqual(d.summarize(data, native("abc"))["verdict"], "review")

    def test_failure_and_partial(self):
        for kw in [dict(teardown=False), dict(throttling=True), dict(status="cancelled")]:
            self.assertEqual(d.summarize({**summary(), **kw}, native("abc"))["verdict"], "failed")
        self.assertEqual(d.summarize(summary(), native("abc", ()))["verdict"], "review")
        r = native("abc")
        r["compileResults"] = [{"success": False}]
        self.assertEqual(d.summarize(summary(), r)["verdict"], "failed")

    def test_failure_fingerprint_and_frame(self):
        error = '  File "/Example/lib.py", line 7, in check\nAssertionError: missing item 3 (0xabc)'
        old = d._error(error, {})
        self.assertEqual(old["frames"], ["lib.py:7 check"])
        self.assertEqual(old["fingerprint"], d._error(error.replace("7,", "8,").replace("0xabc", "0xdef"), {})["fingerprint"])
        self.assertNotEqual(old["fingerprint"], d._error(error.replace("missing", "duplicate"), {})["fingerprint"])
        native_report = native("abc")
        native_report["steps"][0].update(status="failed", actual="Traceback " + "..." * 1000, expected="True")
        with patch.object(d.lookup, "records", return_value=[]):
            r = d.summarize({**summary(), "error": error}, native_report)
        self.assertEqual(r["verdict"], "failed")
        self.assertEqual(r["error"]["index"], 0)
        self.assertNotIn("actual", r["error"])

    def test_scoped_case_hints(self):
        row = dict(title="Hidden pin", path="cases.md", scope="shared", line=4,
                   现象="Broken reference to WidgetTarget", 处理="Read the pin")
        with patch.object(d.lookup, "records", return_value=[row]):
            self.assertEqual(d._cases({"message": "Missing WidgetTarget"}, "")[0]["line"], 4)
            self.assertEqual(d._cases({"message": "Other failure"}, ""), [])
            self.assertEqual(d._cases({"message": "Other failure",
                                       "frames": ["WidgetTarget.py:5 advance"]}, ""), [])

    def test_log_errors_require_review(self):
        r = native("abc")
        r["logDelta"] = "[1]PIE: Error: Runtime failure\n" * 50
        result = d.summarize(summary(), r)
        self.assertEqual(result["verdict"], "review")
        self.assertEqual(len(result["log_issues"]), 2)
        self.assertIn("log_review", result["reasons"])
        self.assertFalse(d.acceptance({"abc": "scenario"}, {"abc": result})["passed"])

    def test_native_only_has_diagnostic_but_no_suite_pass(self):
        raw = native("abc")
        with patch.object(Path, "is_file", return_value=False), \
                patch.object(Path, "read_bytes", lambda p: json.dumps(raw).encode()), \
                patch.object(d.lookup, "records", return_value=[]), patch.object(Path, "glob", return_value=[]):
            self.assertEqual(d.read("abc", Path())["verdict"], "review")
            raw.update(status="failed", passed=False, error="Python assertion failed")
            raw["steps"][0].update(status="failed", actual="Traceback\nValueError: Wrong property")
            result = d.read("abc", Path())
            self.assertEqual(result["error"]["message"], "ValueError: Wrong property")
            self.assertEqual(result["verdict"], "failed")
            self.assertIn("suite_evidence", result["reasons"])

    def test_match_only_prior_failures(self):
        sid = "20241213T004100Z-A"
        old = {**summary(sid), "status": "failed", "error": "Missing test"}
        path = Path(sid + ".json")
        with patch.object(Path, "glob", return_value=[path]), patch.object(Path, "is_symlink", return_value=False), \
                patch.object(Path, "stat") as stat, patch.object(Path, "read_bytes") as content:
            stat.return_value.st_size = 100
            content.return_value = json.dumps(old).encode()
            error = d._error("Missing test", {})
            self.assertEqual(d._similar(Path(), sid, error), [])
            self.assertEqual(d._similar(Path(), "20241214T004100Z-B", error), [sid])
            content.return_value = b"invalid"
            self.assertEqual(d._similar(Path(), "20241214T004100Z-B", error), [])

    def test_crosscheck_segments(self):
        job = dict(**summary("job-ab"), confirmed=True, scheduled=1, advances=1, segments=["ab", "cd"])
        files = {"job-ab": job, "ab": native("ab", ["start_pie", "wait_for_pie", "python_assert", "wait"]),
                 "cd": native("cd")}
        with patch.object(Path, "is_file", lambda p: p.stem in files), \
                patch.object(Path, "read_bytes", lambda p: json.dumps(files[p.stem]).encode()):
            self.assertEqual(d.read("job-ab", Path())["verdict"], "passed")
            files["cd"]["id"] = "wrong"
            self.assertEqual(d.read("job-ab", Path())["verdict"], "failed")
            del files["cd"]
            self.assertEqual(d.read("job-ab", Path())["verdict"], "review")

    def test_explicit_requirements(self):
        graph = dict(passed=True, report="snapshot", comparison="comparison", checked=1, requires_review=False)
        plan = dict(graph="graph", abc="scenario", inputs="check", headset="manual")
        evidence = dict(graph=graph, abc=d.summarize(summary(), native("abc")),
                        inputs=dict(passed=True, issues=[]))
        self.assertEqual(d.acceptance(plan, evidence)["review"], {"headset": "missing"})
        evidence["headset"] = dict(passed=True, evidence="observed")
        self.assertTrue(d.acceptance(plan, evidence)["passed"])
        for change in [dict(baseline=False), dict(requires_review=True), dict(incomplete=["graph"]),
                       dict(errors=1), dict(compile_issues={"Main": "Error"}), dict(comparison=None)]:
            self.assertFalse(d.acceptance(plan, {**evidence, "graph": {**graph, **change}})["passed"])
        evidence["abc"]["scenario"] = "other"
        self.assertFalse(d.acceptance(plan, evidence)["passed"])
        with self.assertRaises(ValueError):
            d.acceptance({}, {})
        with self.assertRaises(ValueError):
            d.acceptance({"abc": "scenario"}, evidence)


if __name__ == "__main__":
    unittest.main()
