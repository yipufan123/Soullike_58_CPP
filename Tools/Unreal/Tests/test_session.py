# template-sync: shared
"""Session boundaries, live validation and payload accounting without a running editor."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from Tools.Unreal import Blueprint, Common
from Tools.Unreal.Blueprint import brief
from Tools.Unreal.Common import sections, session
from Tools.Unreal.Tests.test_connections import folded
from Tools.Unreal.Tests.test_refactor import audited


DOC = "# Guide\n## Check\n" + ("内容\n" * 80) + "## Other\nEnd"


class DocumentTests(unittest.TestCase):
    def setUp(self):
        self.source = self.enterContext(patch.object(sections, "_document", return_value=DOC))
        self.ctx = session.Session()

    def test_condition_includes_query_project_and_content(self):
        text = sections.read("one", show_stamp=True, title="Check")
        stamp = text.split()[0].split("=")[1]
        self.assertEqual(sections.read("one", known=stamp, title="Check"), "unchanged\n")
        self.assertIn("stamp=", sections.read("two", known=stamp, title="Check"))
        self.assertIn("stamp=", sections.read("one", known=stamp, title="Other"))
        self.assertIn("stamp=", sections.read("one", known=stamp, title="Check", offset=2))
        self.source.return_value = DOC.replace("内容", "改动")
        self.assertIn("改动", sections.read("one", known=stamp, title="Check"))

    def test_content_change_refresh_missing_and_pages(self):
        def query(**kw):
            return self.ctx.document("guide", title="Check", **kw)
        self.assertIn("text", query())
        self.assertEqual(query(), {"unchanged": True})
        self.assertIn("text", query(offset=1))
        self.assertIn("text", query(refresh=True))
        self.source.return_value = DOC.replace("内容", "新版")
        self.assertIn("新版", query()["text"])
        self.source.side_effect = FileNotFoundError()
        with self.assertRaises(FileNotFoundError):
            query()

    def test_fresh_session_and_process_scope(self):
        key = session.start()
        session.get(key).document("guide")
        second = session.start()
        with self.assertRaises(RuntimeError):
            session.get(key)
        self.assertIn("text", session.get(second).document("guide"))
        with patch.object(session.os, "getpid", return_value=-1), self.assertRaises(RuntimeError):
            session.get(second).document("guide")
        self.assertEqual(session.finish(second)["document"]["hits"], 0)
        with self.assertRaises(RuntimeError):
            session.get(second)

    def test_bounded_storage_and_clear(self):
        for i in range(65):
            self.ctx.document(str(i))
        self.assertIn("text", self.ctx.document("0"))
        self.ctx.clear()
        self.assertIn("text", self.ctx.document("0"))

    def test_elapsed_includes_validation_on_reuse(self):
        with patch.object(session, "perf_counter_ns", side_effect=[0, 8000000, 20000000, 22000000]):
            self.ctx.document("guide")
            self.ctx.document("guide")
        self.assertEqual(self.ctx.summary()["reuse"]["elapsed_ms"], 10)
        self.assertEqual(self.ctx.stats()["document"]["hits"], 1)

    def test_compact_json_and_optional_counter(self):
        # A deterministic test double, not a claim about any model's tokenizer.
        ctx = session.Session(count_tokens=lambda text: len(text.split()))
        a = ctx.document("guide", title="Check")
        b = ctx.document("guide", title="Check")
        encode = lambda obj: json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
        row = ctx.stats()["document"]
        self.assertEqual((row["calls"], row["hits"]), (2, 1))
        self.assertEqual(row["full_bytes"], 2 * len(encode(a).encode()))
        self.assertEqual(row["saved_bytes"], len(encode(a).encode()) - len(encode(b).encode()))
        self.assertEqual(row["returned_tokens"], len(encode(a).split()) + len(encode(b).split()))
        self.ctx.document("guide")
        self.assertNotIn("saved_tokens", self.ctx.stats()["document"])


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.ctx = session.Session()
        self.version = 5
        self.engine = "example"
        self.world = "First"
        self.root = session._root()
        self.runtime = Obj(__file__=__file__, root=lambda: self.root,
                           package=lambda w: w, world=lambda pie=False: None if pie else self.world)

        def signature():
            """X.inspect(path) -> Summary"""
            raise AssertionError("Introspection must not call a service")

        self.editor = Obj(BlueprintService=Obj(inspect=signature),
                          PluginBlueprintLibrary=Obj(get_plugin_version=lambda _: self.version,
                                                     get_plugin_version_name=lambda _: "test"),
                          SystemLibrary=Obj(get_engine_version=lambda: self.engine))
        self.enterContext(patch.dict(sys.modules, unreal=self.editor))
        self.enterContext(patch.object(Common, "runtime", self.runtime, create=True))

        self.data = audited(folded())["graphs"]
        self.writes = 0
        self.files = {}
        self.enterContext(patch.object(Path, "read_bytes", lambda p: self.files[p]))
        self.enterContext(patch.object(Path, "is_symlink", lambda p: False))
        self.collects = 0

        def collect(path, names, recursive):
            self.assertTrue(recursive)
            self.collects += 1
            return deepcopy(self.data)

        def analyze(raw, grid, helpers):
            self.writes += 1
            path = Path(f"graphs-{self.writes}.json")
            self.files[path] = json.dumps(raw).encode()
            return dict(report=str(path), graphs=[dict(name=g["graph"]) for g in raw])

        fake = Obj(__file__=__file__, _collect=collect, _analyze=analyze, rules=Obj(inspect=object()))
        self.enterContext(patch.object(Blueprint, "audit", fake, create=True))

    def graph(self, **kw):
        return self.ctx.graph("Example", ["Main"], **kw)

    def api(self):
        return self.ctx.api("BlueprintService", "inspect")

    def test_reflection_and_plugin_engine_world_changes(self):
        self.assertIn("signature", self.api())
        self.assertIn("unchanged", self.api())
        self.editor.BlueprintService.inspect.__doc__ = "X.inspect(path, graph) -> Summary"
        self.assertIn("graph", self.api()["signature"])
        self.version += 1
        self.assertIn("signature", self.api())
        self.engine = "another"
        self.assertIn("signature", self.api())
        self.world = "Second"
        self.assertIn("signature", self.api())
        self.editor.BlueprintService.inspect.__doc__ = None
        with self.assertRaises(ValueError):
            self.api()

    def test_unknown_version_or_wrong_project(self):
        self.api()
        self.graph()
        self.version = 0
        for _ in range(2):
            self.assertIn("signature", self.api())
            self.assertIn("report", self.graph())
        self.root = self.root / "different"
        with self.assertRaises(RuntimeError):
            self.api()
        with self.assertRaises(RuntimeError):
            self.graph()

    def test_signature_during_play_and_scope_change(self):
        self.api()
        self.runtime.world = lambda pie=False: self.world if pie else None
        self.assertIn("signature", self.api())
        self.assertIn("unchanged", self.api())
        self.runtime.world = lambda pie=False: None if pie else self.world
        self.assertIn("signature", self.api())

    def test_reuse_and_settings(self):
        original = self.graph()
        self.assertEqual(self.graph(), {"unchanged": original["report"]})
        self.assertEqual((self.collects, self.writes), (2, 1))
        self.assertIn("report", self.graph(grid=32))
        self.assertIn("report", self.graph(set_helpers=["Init"]))
        self.assertIn("report", self.graph(refresh=True))
        self.assertIn("report", self.ctx.graph("Other", ["Main"]))
        self.assertIn("report", self.ctx.graph("Example", ["Nested"]))
        self.assertEqual(self.ctx.stats()["graph"]["hits"], 1)

    def test_nested_same_count_rewire_pin_and_position(self):
        self.graph()
        child = self.data[1]
        child["wires"][0][3] = "changed"
        self.assertIn("report", self.graph())
        child["nodes"]["via"]["defaults"]["value"] = "new"
        self.assertIn("report", self.graph())
        child["nodes"]["via"]["x"] = 22
        self.assertIn("report", self.graph())
        self.assertIn("unchanged", self.graph())

    def test_upstream_changes_failures_and_absolute_expiry(self):
        upstream = deepcopy(self.data)
        def collect(path, names, recursive):
            return deepcopy(upstream if path == "Source" else self.data)
        def read(**kw):
            return self.graph(upstream={"Source": ["Main"]}, **kw)
        with patch.object(Blueprint.audit, "_collect", side_effect=collect) as source, \
                patch.object(session, "monotonic", return_value=0) as clock:
            self.assertIn("report", read())
            clock.return_value = 119
            self.assertIn("unchanged", read())
            clock.return_value = 120
            self.assertIn("report", read())
            self.assertEqual(self.ctx.stats()["graph"]["expired"], 1)
            upstream[1]["wires"][0][3] = "other"
            self.assertIn("report", read())
            source.side_effect = RuntimeError("missing")
            with self.assertRaises(RuntimeError):
                read()
            source.side_effect = collect
            self.assertIn("report", read())
            self.assertIn("report", read(max_age=0))
            upstream[1]["compile_status"] = "Dirty"
            for _ in range(2):
                self.assertIn("report", read())
            with self.assertRaises(ValueError):
                read(max_age=-1)

    def test_changed_report_dirty_missing_defaults_and_rechecks(self):
        path = self.graph()["report"]
        self.files[Path(path)] = b"changed"
        self.assertIn("report", self.graph())
        self.data[1]["compile_status"] = "Dirty"
        for _ in range(2):
            self.assertIn("report", self.graph())
        self.data[1]["compile_status"] = "UpToDate"
        del self.data[1]["nodes"]["via"]["defaults"]
        for _ in range(2):
            self.assertIn("report", self.graph())
        self.assertEqual(self.ctx.stats()["graph"]["hits"], 0)

    def test_plugin_change_read_failure_and_delivery_bypass(self):
        self.graph()
        self.version += 1
        self.assertIn("report", self.graph())
        with patch.object(Blueprint.audit, "_collect", side_effect=RuntimeError("unavailable")):
            with self.assertRaises(RuntimeError):
                self.graph()
        # The ordinary acceptance path never consults or returns an intermediate cache hit.
        with patch.object(brief, "_capture", side_effect=RuntimeError("fresh read")) as capture:
            result = brief.batch([dict(asset="Example", graphs=["Main"], before={"graphs": []})])
            capture.assert_called_once()
            self.assertFalse(result["Example"]["passed"])
            self.assertEqual(result["Example"]["failure"], "fresh read")

    def test_outdated_editor_module_discards_cached_report(self):
        self.graph()
        with patch.object(Blueprint.audit, "_collect", None), self.assertRaisesRegex(RuntimeError, "Outdated"):
            self.graph()
        self.assertIn("report", self.graph())


if __name__ == "__main__":
    unittest.main()
