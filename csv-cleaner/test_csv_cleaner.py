#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""csv_cleaner.py 的测试。用 unittest，运行：python -m unittest test_csv_cleaner -v"""

import csv
import tempfile
import unittest
from pathlib import Path

import csv_cleaner as cc


class TestParseDate(unittest.TestCase):
    def test_various_formats(self):
        cases = {
            "2026-01-05": "2026-01-05",
            "2026/1/5": "2026-01-05",
            "2026.01.05": "2026-01-05",
            "2026年1月5日": "2026-01-05",
            "2026-01-05 13:20:00": "2026-01-05",
            "01/05/2026": "2026-01-05",
            "20260105": "2026-01-05",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                d = cc.parse_date(raw)
                self.assertIsNotNone(d)
                self.assertEqual(d.isoformat(), expected)

    def test_invalid(self):
        self.assertIsNone(cc.parse_date("不是日期"))
        self.assertIsNone(cc.parse_date(""))
        self.assertIsNone(cc.parse_date(None))


class TestCleanAmount(unittest.TestCase):
    def test_symbols(self):
        self.assertEqual(cc.clean_amount("¥1,234.50"), ("1234.50", True))
        self.assertEqual(cc.clean_amount("$99"), ("99", True))
        self.assertEqual(cc.clean_amount("1 234 元"), ("1234", True))
        self.assertEqual(cc.clean_amount("(1,234.00)"), ("-1234", True))

    def test_unchanged(self):
        self.assertEqual(cc.clean_amount("1234.50"), ("1234.50", False))
        self.assertEqual(cc.clean_amount("abc"), ("abc", False))


class TestCleanRows(unittest.TestCase):
    def setUp(self):
        self.header = ["订单号", "下单日期", "金额", "备注"]
        self.rows = [
            ["A001", "2026/1/5", "¥1,234.50", " 正常 "],
            ["A002", "2026年1月6日", "$99", ""],
            ["A001", "2026/1/5", "¥1,234.50", " 正常 "],  # 与第1行重复（去空格后相同）
            ["", "", "", ""],  # 空行
            ["A003", "2026-01-07", "88.00", "无"],
            ["   ", "  ", "", ""],  # 空行（只有空格）
        ]

    def test_full_clean(self):
        cleaned, stats = cc.clean_rows(
            self.header, [list(r) for r in self.rows],
            date_cols=["下单日期"], amount_cols=["金额"],
        )
        self.assertEqual(stats.rows_in, 6)
        self.assertEqual(stats.empty_rows_removed, 2)
        self.assertEqual(stats.duplicate_rows_removed, 1)
        self.assertEqual(stats.rows_out, 3)
        # 日期统一
        self.assertEqual(cleaned[0][1], "2026-01-05")
        self.assertEqual(cleaned[1][1], "2026-01-06")
        self.assertEqual(cleaned[2][1], "2026-01-07")
        # 金额清洗
        self.assertEqual(cleaned[0][2], "1234.50")
        self.assertEqual(cleaned[1][2], "99")
        # 去空格
        self.assertEqual(cleaned[0][3], "正常")
        self.assertGreaterEqual(stats.cells_trimmed, 1)
        self.assertEqual(stats.dates_unified, 2)
        self.assertEqual(stats.amounts_cleaned, 2)

    def test_auto_detect(self):
        cleaned, stats = cc.clean_rows(self.header, [list(r) for r in self.rows])
        self.assertEqual(cleaned[0][1], "2026-01-05")
        self.assertEqual(cleaned[0][2], "1234.50")

    def test_no_dedupe(self):
        cleaned, stats = cc.clean_rows(
            self.header, [list(r) for r in self.rows],
            date_cols=["下单日期"], amount_cols=["金额"], dedupe=False,
        )
        self.assertEqual(stats.duplicate_rows_removed, 0)
        self.assertEqual(stats.rows_out, 4)


class TestCleanFile(unittest.TestCase):
    def test_csv_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            src = td / "in.csv"
            with open(src, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["日期", "金额"])
                w.writerow(["2026/2/1", "¥10.00"])
                w.writerow(["2026/2/1", "¥10.00"])
                w.writerow(["", ""])
            out = td / "out.csv"
            stats = cc.clean_file(src, out)
            self.assertEqual(stats.rows_out, 1)
            with open(out, encoding="utf-8-sig") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[1], ["2026-02-01", "10"])


if __name__ == "__main__":
    unittest.main()
