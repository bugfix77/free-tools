import tempfile
import unittest
from pathlib import Path

import markdown_tools as mt

SAMPLE = """# 产品说明

欢迎使用 **77工作室** 的工具，见 [官网](https://example.com)。

## 安装

- 第一步：下载
- 第二步：运行 `python tool.py`

## 使用方法

| 功能 | 命令 |
|---|---|
| 转换 | to-html |
| 目录 | toc |

> 提示：先复现，再修复。

### 进阶用法

细节见 [安装](#安装) 与 [示例](sample_doc.md)。

```python
# 这不是标题
print("hi")
```
"""


class TestHeadingsToc(unittest.TestCase):
    def test_extract_headings_skips_code_fence(self):
        hs = mt.extract_headings(SAMPLE)
        titles = [h["title"] for h in hs]
        self.assertEqual(titles, ["产品说明", "安装", "使用方法", "进阶用法"])

    def test_toc_anchors_and_indent(self):
        toc = mt.build_toc(SAMPLE)
        self.assertIn("- [产品说明](#产品说明)", toc)
        self.assertIn("  - [安装](#安装)", toc)
        self.assertIn("    - [进阶用法](#进阶用法)", toc)

    def test_toc_max_level(self):
        toc = mt.build_toc(SAMPLE, max_level=2)
        self.assertNotIn("进阶用法", toc)

    def test_duplicate_heading_slugs(self):
        hs = mt.extract_headings("# A\n\n## A\n\n## A\n")
        self.assertEqual([h["slug"] for h in hs], ["a", "a-1", "a-2"])


class TestToHtml(unittest.TestCase):
    def test_blocks(self):
        out = mt.md_to_html(SAMPLE)
        self.assertIn("<title>产品说明</title>", out)
        self.assertIn('<h2 id="安装">安装</h2>', out)
        self.assertIn("<strong>77工作室</strong>", out)
        self.assertIn("<code>python tool.py</code>", out)
        self.assertIn("<table>", out)
        self.assertIn("<td>to-html</td>", out)
        self.assertIn("<blockquote>", out)
        self.assertIn("# 这不是标题", out)
        self.assertNotIn('<h1 id="这不是标题">', out)

    def test_escapes_html_in_code(self):
        out = mt.md_to_html("# T\n\n```\n<script>alert(1)</script>\n```\n")
        self.assertIn("&lt;script&gt;", out)
        self.assertNotIn("<script>alert", out)

    def test_ordered_list_and_hr(self):
        out = mt.md_to_html("1. 一\n2. 二\n\n---\n\n结尾\n")
        self.assertIn("<ol><li>一</li><li>二</li></ol>", out)
        self.assertIn("<hr>", out)


class TestCheckLinks(unittest.TestCase):
    def test_good_and_broken_links(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "sample_doc.md").write_text("# 示例\n\n## 小节\n", encoding="utf-8")
            text = ("# 主\n\n[好](#主) [文件](sample_doc.md) [锚点](sample_doc.md#小节) "
                    "[坏文件](nope.md) [坏锚点](#不存在) [外链](https://example.com)\n")
            checked, problems = mt.check_links(text, base)
            self.assertEqual(checked, 5)
            self.assertEqual(len(problems), 2)
            reasons = [p["reason"] for p in problems]
            self.assertIn("本地文件不存在", reasons)
            self.assertIn("本文件内没有这个锚点标题", reasons)

    def test_links_in_code_fence_ignored(self):
        text = "# T\n\n```\n[示例](nope.md)\n```\n"
        checked, problems = mt.check_links(text, Path("."))
        self.assertEqual(checked, 0)
        self.assertEqual(problems, [])


class TestCount(unittest.TestCase):
    def test_stats(self):
        s = mt.count_stats(SAMPLE)
        self.assertEqual(s["headings"], 4)
        self.assertEqual(s["code_blocks"], 1)
        self.assertGreaterEqual(s["links"], 3)
        self.assertGreater(s["chinese_chars"], 0)
        self.assertGreater(s["english_words"], 0)

    def test_cli_count_exit_zero(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            p.write_text(SAMPLE, encoding="utf-8")
            self.assertEqual(mt.main(["count", str(p)]), 0)

    def test_cli_check_links_exit_one_on_broken(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.md"
            p.write_text("# T\n\n[坏](missing.md)\n", encoding="utf-8")
            self.assertEqual(mt.main(["check-links", str(p)]), 1)


if __name__ == "__main__":
    unittest.main()
