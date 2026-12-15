# template-sync: shared
import unittest
from Tools.Unreal.Common import sections


DOC = "# 说明\n## 连线\n内容\n~~~py\n# 忽略\n~~~\n### 细节\n更多\n## 其他\n结束\n"


class SectionTests(unittest.TestCase):
    def test_outline_and_fences(self):
        text = DOC + "\x60\x60\x60\x60\n\x60\x60\x60\n# 又一个\n\x60\x60\x60\x60\n"
        index = sections.select(text)
        self.assertNotIn("忽略", index)
        self.assertNotIn("又一个", index)
        self.assertIn("headings=4", index)
        self.assertIn("2 ## 连线", sections.select(DOC, match="线"))
        self.assertIn("headings=0", sections.select(DOC, match="不存在"))

    def test_parent_scope_and_exact_paging(self):
        piece = sections.select(DOC, title="连线")
        self.assertIn("lines=2-8", piece)
        self.assertNotIn("其他", piece)
        self.assertIn("细节", piece)
        start = sections.select(DOC, title="连线", limit=5)
        self.assertIn("next=5", start)
        rest = sections.select(DOC, line=2, offset=5)
        self.assertEqual(start.split("\n", 1)[1] + rest.split("\n", 1)[1], piece.split("\n", 1)[1])

    def test_ambiguous_or_missing_headings(self):
        doc = DOC + "## 连线 ###\n第二处\n"
        for args in (dict(title="连线"), dict(title="缺失"), dict(line=3), dict(limit=0), dict(offset=-1)):
            with self.assertRaises(ValueError):
                sections.select(doc, **args)
        self.assertIn("第二处", sections.select(doc, line=11, title="连线"))

    def test_path_scope(self):
        for name in ("Docs/../other.md", "other.md", "Docs/read.py", ".agents/other/README.md",
                     "/Docs/root.md", "Docs/read:stream.md"):
            with self.assertRaises(ValueError):
                sections._document(name)


if __name__ == "__main__":
    unittest.main()
