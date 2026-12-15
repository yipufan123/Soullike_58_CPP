# template-sync: shared
"""Small in-memory documents exercise the same parser as the offline command."""
from contextlib import redirect_stdout
import io
import json
from unittest import TestCase
from unittest.mock import patch

from Tools.Unreal.Common import health, lookup


def case(title):
    return (f"## {title}\n- 环境 UE\n- 现象 missing pin\n- 处理 inspect\n"
            "- 验证 compiled\n- 依据 report\n- 日期 2026-01-02\n")


def inspect(docs, **options):
    audit = health.Audit(**options)
    audit.docs = docs
    with patch.object(health, "_exists", return_value=False):
        return audit.inspect()


class Health(TestCase):
    def test_local_links_code_and_duplicate_anchors(self):
        audit = inspect({"AGENTS.md": "[A](Docs/A.md#中文-a)\n[B](Docs/A.md#中文-a-1)\n"
                         "[bad](Docs/A.md#example)\n[no](Docs/gone.md)\n"
                         "~~~md\n[x](missing)\n~~~\n" + chr(96) + "[x](missing)" + chr(96),
                         "Docs/A.md": "# 中文 A\n## 中文 A\n~~~\n## Example\n~~~\n"
                         "[home](../AGENTS.md) [web](https://example.org/)"})
        self.assertEqual(audit.counts["links"], 5)
        self.assertEqual([(i["line"], i["code"]) for i in audit.issues],
                         [(3, "anchor"), (4, "missing_link")])

    def test_escape_and_optional_sources(self):
        docs = {"Docs/a.md": "[x](%2e%2e/../file)\n[n](../scratch/old.log)\n"
                "[source](../../Example/file.md)\n[x](file:///foo)"}
        audit = inspect(docs, optional_roots=("scratch",), reference_prefix="source")
        self.assertEqual(audit.counts["references"], 1)
        self.assertEqual(audit.report()["errors"], 2)
        self.assertEqual(audit.report()["warnings"], 1)
        self.assertFalse(audit.report()["passed"])

    def test_no_link_traversal(self):
        with patch.object(health, "_linked", return_value=True) as check:
            with self.assertRaises(ValueError):
                health._exists("Docs/child.md", set())
            check.assert_called_once_with(health.ROOT / "Docs")

    def test_collect_multiple_invalid_cases_and_keep_line_numbers(self):
        book = "# Cases\n" + case("a").replace("- 依据 report\n", "") + case("b").replace("01-02", "02-30")
        book += case("c") + case("c") + case("d").replace("- 日期", "- 验证 again\n- 日期")
        audit = inspect({lookup.BOOKS["project"]: book, lookup.BOOKS["shared"]: "# Cases\n" + case("ok")})
        self.assertEqual(audit.counts["shared_cases"], 1)
        self.assertEqual([i["line"] for i in audit.issues], [2, 8, 22, 29])
        self.assertIn("依据", audit.issues[0]["detail"])
        self.assertEqual(audit.issues[2]["code"], "duplicate_case")

    def test_metadata_and_misdirected_link(self):
        path = ".agents/skills/ue-a/SKILL.md"
        audit = inspect({path: "---\nname: ue-b\ndescription: \nname: ue-b\n---\n",
                         "AGENTS.md": f"[ue-b]({path})"})
        self.assertEqual({i["code"] for i in audit.issues},
                         {"skill_name", "skill_field", "skill_description", "skill_body", "skill_link"})
        valid = inspect({path: "---\nname: ue-a\ndescription: Works\n---\nRead me."})
        self.assertEqual(valid.issues, [])

    def test_exit_code_and_machine_readable_report(self):
        for expected, doc in ((0, "# Ok"), (1, "[Missing](none)")):
            audit = inspect({"AGENTS.md": doc})
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(health.output(audit), expected)
            self.assertEqual(json.loads(out.getvalue())["passed"], expected == 0)
