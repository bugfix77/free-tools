#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""markdown_table 单元测试：python -m unittest test_markdown_table -v"""
import tempfile
import unittest
from pathlib import Path

import markdown_table as mt


class TestToMarkdown(unittest.TestCase):
    def test_basic(self):
        md = mt.rows_to_markdown(["姓名", "金额"], [["张三", "100"], ["李四", "200"]])
        lines = md.strip().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("姓名", lines[0])
        self.assertIn("张三", lines[2])

    def test_chinese_width_alignment(self):
        # 中文按双宽：表头「姓名」(宽4) 与数据「张三丰」(宽6) 对齐后行宽一致
        md = mt.rows_to_markdown(["姓名", "分"], [["张三丰", "9"], ["李", "10"]])
        lines = md.strip().splitlines()
        widths = [mt.display_width(l) for l in lines]
        self.assertEqual(len(set(widths)), 1)

    def test_escape_pipe_and_newline(self):
        md = mt.rows_to_markdown(["备注"], [["a|b"], ["第一行\n第二行"]])
        self.assertIn("a\\|b", md)
        self.assertIn("<br>", md)

    def test_center_align_separator(self):
        md = mt.rows_to_markdown(["A"], [["1"]], align="center")
        self.assertIn(":", md.splitlines()[1])

    def test_missing_cells_filled(self):
        md = mt.rows_to_markdown(["A", "B"], [["1"]])
        self.assertIn("1", md.splitlines()[2])


class TestParseMarkdown(unittest.TestCase):
    SAMPLE = """# 报告

一些说明文字。

| 商品 | 销量 |
|---|---|
| 耳机 | 120 |
| 手机壳 | 85 |

中间段落。

| 城市 | 金额 |
|---|---|
| 上海 | 300 |
"""

    def test_parse_two_tables(self):
        tables = mt.parse_markdown_tables(self.SAMPLE)
        self.assertEqual(len(tables), 2)
        self.assertEqual(tables[0][0], ["商品", "销量"])
        self.assertEqual(tables[0][1][0], ["耳机", "120"])
        self.assertEqual(tables[1][1][0], ["上海", "300"])

    def test_parse_escaped_pipe(self):
        text = "| 备注 |\n|---|\n| a\\|b |\n"
        tables = mt.parse_markdown_tables(text)
        self.assertEqual(tables[0][1][0][0], "a|b")

    def test_roundtrip(self):
        headers = ["商品", "金额"]
        rows = [["无线耳机", "299"], ["充电宝", "129"]]
        md = mt.rows_to_markdown(headers, rows)
        tables = mt.parse_markdown_tables(md)
        self.assertEqual(tables[0][0], headers)
        self.assertEqual(tables[0][1], rows)


class TestCLI(unittest.TestCase):
    def test_csv_to_md_to_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src = d / "in.csv"
            src.write_text("姓名,金额\n张三,100\n李四,200\n", encoding="utf-8")
            md_out = d / "out.md"
            self.assertEqual(mt.main(["to-md", str(src), "-o", str(md_out)]), 0)
            self.assertIn("张三", md_out.read_text(encoding="utf-8"))
            csv_out = d / "back.csv"
            self.assertEqual(mt.main(["to-csv", str(md_out), "-o", str(csv_out)]), 0)
            text = csv_out.read_text(encoding="utf-8-sig")
            self.assertIn("张三,100", text)
            self.assertIn("李四,200", text)

    def test_table_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            src = d / "doc.md"
            src.write_text("| A |\n|---|\n| 1 |\n\n| B |\n|---|\n| 2 |\n",
                           encoding="utf-8")
            out = d / "second.csv"
            self.assertEqual(mt.main(["to-csv", str(src), "--table", "2",
                                      "-o", str(out)]), 0)
            self.assertIn("2", out.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
