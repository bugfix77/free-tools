#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import tempfile
import unittest
import zipfile
from pathlib import Path

import csv_tools as ct


class CsvToolsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, text):
        p = self.dir / name
        p.write_text(text, encoding="utf-8")
        return str(p)

    def test_merge_aligns_columns(self):
        a = self._write("a.csv", "城市,金额\n上海,100\n北京,200\n")
        b = self._write("b.csv", "金额,城市,备注\n300,广州,加急\n")
        headers, rows, removed = ct.merge_files([a, b])
        self.assertEqual(headers, ["城市", "金额", "备注"])
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2]["城市"], "广州")
        self.assertEqual(rows[0]["备注"], "")

    def test_merge_dedupe_and_source(self):
        a = self._write("a.csv", "城市,金额\n上海,100\n上海,100\n")
        headers, rows, removed = ct.merge_files([a], dedupe=True, source=True)
        self.assertEqual(len(rows), 1)
        self.assertEqual(removed, 1)
        self.assertEqual(rows[0]["来源文件"], "a.csv")

    def test_filter_numeric_and_text(self):
        a = self._write("a.csv", "城市,金额\n上海,100\n上海,50\n北京,300\n")
        headers, rows = ct.read_csv(a)
        out = ct.filter_rows(headers, rows, ["城市=上海", "金额>80"])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["金额"], "100")

    def test_filter_contains_and_missing_column(self):
        headers, rows = ["备注"], [{"备注": "加急处理"}, {"备注": "普通"}]
        out = ct.filter_rows(headers, rows, ["备注 contains 加急"])
        self.assertEqual(len(out), 1)
        with self.assertRaises(ValueError):
            ct.filter_rows(headers, rows, ["不存在=1"])

    def test_sort_numeric_desc(self):
        headers, rows = ["金额"], [{"金额": "9"}, {"金额": "100"}, {"金额": "20"}]
        out = ct.sort_rows(headers, rows, "金额", numeric=True, desc=True)
        self.assertEqual([r["金额"] for r in out], ["100", "20", "9"])

    def test_dedupe_by_key(self):
        headers = ["手机号", "姓名"]
        rows = [{"手机号": "138", "姓名": "张三"}, {"手机号": "138", "姓名": "张三丰"}, {"手机号": "139", "姓名": "李四"}]
        out, removed = ct.dedupe_rows(headers, rows, keys=["手机号"])
        self.assertEqual(len(out), 2)
        self.assertEqual(removed, 1)
        self.assertEqual(out[0]["姓名"], "张三")

    def test_to_excel_writes_valid_zip(self):
        out = self.dir / "out.xlsx"
        ct.write_xlsx(str(out), ["编号", "金额"], [{"编号": "00123", "金额": "12.5"}])
        with zipfile.ZipFile(out) as z:
            names = z.namelist()
            self.assertIn("xl/worksheets/sheet1.xml", names)
            sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
            self.assertIn("00123", sheet)  # 前导零编号保持文本
            self.assertIn("<v>12.5</v>", sheet)

    def test_info_report(self):
        headers, rows = ["金额"], [{"金额": "10"}, {"金额": ""}, {"金额": "30"}]
        rep = ct.info_report(headers, rows)
        self.assertIn("空值 1", rep)
        self.assertIn("合计 40", rep)

    def test_cli_merge_roundtrip(self):
        a = self._write("a.csv", "城市,金额\n上海,100\n")
        out = str(self.dir / "m.csv")
        self.assertEqual(ct.main(["merge", a, "-o", out]), 0)
        headers, rows = ct.read_csv(out)
        self.assertEqual(rows[0]["城市"], "上海")


if __name__ == "__main__":
    unittest.main()
