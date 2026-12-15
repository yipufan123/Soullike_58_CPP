# template-sync: shared
"""Verify project-local navigation, opt-in shared evidence and independent accounting."""
import unittest
from unittest.mock import patch

from Tools.Unreal.Common import lookup, sections, session


def book(title):
    return (f"# Cases\n## {title}\n- 环境 UE\n- 现象 Missing pin\n- 处理 Inspect it\n"
            "- 验证 Recheck\n- 依据 Example test\n- 日期 2026-01-01\n")


class LookupTests(unittest.TestCase):
    def setUp(self):
        self.docs = {"Docs/Guide.md": "# Guide\n## 蓝图检查\nOpen Door\n~~~\n# Fake\n~~~\n",
                     "Docs/Tools.md": "# Tools\n## 入口\nOpenDoor\n",
                     lookup.BOOKS["project"]: book("Project Only"),
                     lookup.BOOKS["shared"]: book("Shared Only")}
        self.read = self.enterContext(patch.object(sections, "_document", side_effect=self.docs.__getitem__))
        self.enterContext(patch.object(lookup, "_markdown", side_effect=lambda:
                          [k for k in self.docs if k not in lookup.BOOKS.values()]))

    def test_search_exact_position_and_rebuild(self):
        idx = lookup.Docs()
        result = idx.find("蓝图 OpenDoor")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["line"], 2)
        self.assertEqual(result["items"][0]["match_line"], 3)
        self.assertEqual(idx.rebuilt, 2)
        self.assertEqual(idx.find("OpenDoor")["total"], 2)
        self.assertEqual(idx.rebuilt, 0)
        self.docs["Docs/Guide.md"] = self.docs["Docs/Guide.md"].replace("Open Door", "Open File")
        self.assertEqual(idx.find("OpenDoor")["total"], 1)
        self.assertEqual(idx.rebuilt, 1)
        del self.docs["Docs/Tools.md"]
        self.assertEqual(idx.find("OpenDoor")["total"], 0)
        self.docs["Docs/New.md"] = "# OpenDoor"
        self.assertEqual(idx.find("OpenDoor")["total"], 1)
        with self.assertRaises(ValueError):
            idx.find("  ")

    def test_rank_and_page(self):
        self.docs["Docs/New.md"] = "# OpenDoor\n"
        idx = lookup.Docs()
        first = idx.find("open_door", limit=1)
        self.assertEqual(first["items"][0]["path"], "Docs/New.md")
        self.assertEqual(len(idx.find("OpenDoor", offset=first["next"])["items"]), 2)
        self.assertNotIn("next", idx.find("unknown"))

    def test_scopes_do_not_load_the_other_book(self):
        for scope in ("project", "shared"):
            self.read.reset_mock()
            data = lookup.cases("pin", scope=scope)
            self.assertEqual(data["total"], 1)
            self.assertEqual(data["items"][0]["scope"], scope)
            self.read.assert_called_once_with(lookup.BOOKS[scope])
        self.assertEqual(lookup.cases("Missing pin")["total"], 2)
        self.assertEqual(lookup.cases("project", scope="shared")["total"], 0)
        self.assertEqual(lookup.cases("shared", scope="project")["total"], 0)
        with self.assertRaises(ValueError):
            lookup.cases("pin", scope="other")

    def test_missing_local_book_and_bad_evidence(self):
        self.read.side_effect = FileNotFoundError()
        self.assertEqual(lookup.cases("pin", scope="project")["total"], 0)
        with self.assertRaises(FileNotFoundError):
            lookup.cases("pin", scope="shared")
        for bad in (book("x").replace("- 验证 Recheck", ""), book("x") + "- 日期 2026-01-01",
                    book("x").replace("2026-01-01", "unknown")):
            self.read.side_effect = None
            self.read.return_value = bad
            with self.assertRaises(ValueError):
                lookup.cases("pin")


class MetricsTests(unittest.TestCase):
    def test_separate_totals_and_refresh(self):
        s = session.Session(count_tokens=lambda text: len(text.split()))
        with patch.object(sections, "_document", return_value="# A\n" + "test " * 40) as read:
            s.document("example", title="A")
            s.document("example", title="A")
            s.document("example", title="A", refresh=True)
            read.return_value = "# A\nchanged"
            s.document("example", title="A")
        session.page("test", ["one", "two", "three"], limit=1, meter=s)
        results = s.summary()
        self.assertEqual(results["reuse"]["hit_percent"], 25)
        self.assertEqual([results["reuse"][k] for k in ("misses", "refreshes", "changed")], [1, 1, 1])
        self.assertEqual(results["pagination"]["omitted"], 2)
        self.assertIn("saved_tokens", results["pagination"])
        self.assertNotIn("hit_percent", results["pagination"])

    def test_no_savings_claim_on_empty_or_short_page(self):
        s = session.Session()
        self.assertEqual(s.summary(), {})
        session.page("example", [], meter=s)
        self.assertEqual(s.summary()["pagination"]["saved_bytes"], 0)
        session.page("example", [1, 2], limit=1, meter=s)
        self.assertLess(s.summary()["pagination"]["saved_bytes"], 0)
        self.assertNotIn("saved_tokens", s.summary()["pagination"])


if __name__ == "__main__":
    unittest.main()
