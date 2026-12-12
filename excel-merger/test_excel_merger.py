#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""excel_merger 单元测试：python -m unittest test_excel_merger -v"""
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

import excel_merger


def make_xlsx(path, sheets):
    """sheets: {工作表名: [[行...], ...]}，第一行是表头。"""
    wb = Workbook()
    first = True
    for name, rows in sheets.items():
        ws = wb.active if first else wb.create_sheet()
        first = False
        ws.title = name
        for r in rows:
            ws.append(r)
    wb.save(path)


class TestExcelMerger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_merge_two_files_align_columns(self):
        a = self.dir / "a.xlsx"
        b = self.dir / "b.xlsx"
        make_xlsx(a, {"Sheet1": [["姓名", "金额"], ["张三", 100], ["李四", 200]]})
        # b 列顺序不同且多一列「备注」
        make_xlsx(b, {"Sheet1": [["金额", "姓名", "备注"], [300, "王五", "新客"]]})
        headers, rows, report = excel_merger.merge_tables([str(a), str(b)])
        self.assertEqual(headers, ["姓名", "金额", "备注"])
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2]["姓名"], "王五")
        self.assertEqual(rows[2]["备注"], "新客")
        self.assertEqual(rows[0]["备注"], "")  # 缺列补空
        self.assertEqual(report["total_out"], 3)

    def test_merge_multiple_sheets(self):
        a = self.dir / "a.xlsx"
        make_xlsx(a, {
            "华东": [["城市", "销量"], ["上海", 10]],
            "华南": [["城市", "销量"], ["深圳", 20], ["广州", 30]],
        })
        headers, rows, report = excel_merger.merge_tables([str(a)])
        self.assertEqual(len(rows), 3)
        self.assertEqual(report["files"][0]["sheets"], ["华东", "华南"])

    def test_sheets_filter(self):
        a = self.dir / "a.xlsx"
        make_xlsx(a, {
            "华东": [["城市", "销量"], ["上海", 10]],
            "华南": [["城市", "销量"], ["深圳", 20]],
        })
        headers, rows, _ = excel_merger.merge_tables([str(a)], sheets=["华南"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["城市"], "深圳")

    def test_skip_empty_rows(self):
        a = self.dir / "a.xlsx"
        make_xlsx(a, {"Sheet1": [["姓名", "金额"], ["张三", 100], [None, None],
                                  ["李四", 200]]})
        _, rows, report = excel_merger.merge_tables([str(a)])
        self.assertEqual(len(rows), 2)
        self.assertEqual(report["skipped_empty"], 1)

    def test_dedupe(self):
        a = self.dir / "a.xlsx"
        b = self.dir / "b.xlsx"
        make_xlsx(a, {"Sheet1": [["姓名", "金额"], ["张三", 100], ["李四", 200]]})
        make_xlsx(b, {"Sheet1": [["姓名", "金额"], ["张三", 100], ["王五", 300]]})
        _, rows, report = excel_merger.merge_tables([str(a), str(b)], dedupe=True)
        self.assertEqual(len(rows), 3)
        self.assertEqual(report["deduped"], 1)

    def test_source_column(self):
        a = self.dir / "a.xlsx"
        make_xlsx(a, {"华东": [["城市"], ["上海"]]})
        headers, rows, _ = excel_merger.merge_tables([str(a)], source_column=True)
        self.assertIn("来源文件", headers)
        self.assertEqual(rows[0]["来源文件"], "a.xlsx")
        self.assertEqual(rows[0]["来源工作表"], "华东")

    def test_csv_input_and_output(self):
        csv_in = self.dir / "in.csv"
        csv_in.write_text("姓名,金额\n张三,100\n李四,200\n", encoding="utf-8")
        out = self.dir / "out.csv"
        code = excel_merger.main([str(csv_in), "-o", str(out)])
        self.assertEqual(code, 0)
        text = out.read_text(encoding="utf-8-sig")
        self.assertIn("张三,100", text)
        self.assertIn("李四,200", text)

    def test_report_content(self):
        a = self.dir / "a.xlsx"
        make_xlsx(a, {"Sheet1": [["姓名"], ["张三"]]})
        _, _, report = excel_merger.merge_tables([str(a)])
        text = excel_merger.build_report(report)
        self.assertIn("输出总行数：1", text)
        self.assertIn("a.xlsx", text)


if __name__ == "__main__":
    unittest.main()
