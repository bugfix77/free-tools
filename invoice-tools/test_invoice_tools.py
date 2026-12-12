#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""invoice_tools 测试：日期/金额识别、台账、汇总、重命名计划与执行。"""

import csv
import os
import tempfile
import unittest
from datetime import date

import invoice_tools as it


class TestParseDate(unittest.TestCase):
    def test_dash(self):
        self.assertEqual(it.parse_date_from_name("发票_2026-12-01_88.pdf"),
                         date(2026, 12, 1))

    def test_compact(self):
        self.assertEqual(it.parse_date_from_name("20261105_打车.pdf"),
                         date(2026, 11, 5))

    def test_chinese(self):
        self.assertEqual(it.parse_date_from_name("2026年10月3日餐饮.jpg"),
                         date(2026, 10, 3))

    def test_slash(self):
        self.assertEqual(it.parse_date_from_name("2026/09/15_酒店.pdf"),
                         date(2026, 9, 15))

    def test_none(self):
        self.assertIsNone(it.parse_date_from_name("发票扫描件.pdf"))

    def test_invalid_month(self):
        self.assertIsNone(it.parse_date_from_name("2026-13-01.pdf"))


class TestParseAmount(unittest.TestCase):
    def test_yen(self):
        self.assertEqual(it.parse_amount_from_name("2026-12-01_¥123.45.pdf"), 123.45)

    def test_yuan(self):
        self.assertEqual(it.parse_amount_from_name("餐饮88.50元.jpg"), 88.50)

    def test_thousands(self):
        self.assertEqual(it.parse_amount_from_name("酒店_1,234.56.pdf"), 1234.56)

    def test_integer(self):
        self.assertEqual(it.parse_amount_from_name("打车_66_发票.pdf"), 66.0)

    def test_date_not_amount(self):
        # 日期数字不应被误读成金额
        self.assertIsNone(it.parse_amount_from_name("2026-12-01_发票.pdf"))

    def test_none(self):
        self.assertIsNone(it.parse_amount_from_name("发票扫描件.pdf"))


class TestCollectAndLedger(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = self.tmp.name
        for name in ["2026-12-01_¥88.50_打车.pdf",
                     "2026-12-20_酒店_1,200.00.pdf",
                     "2026-11-05_餐饮_66元.jpg",
                     "发票扫描件.pdf",
                     "说明.txt"]:
            with open(os.path.join(self.folder, name), "wb") as f:
                f.write(b"%PDF-1.4 dummy")
        # 扫描件无日期：固定修改时间为 2026-10-15，保证汇总断言确定
        ts = __import__("datetime").datetime(2026, 10, 15).timestamp()
        os.utime(os.path.join(self.folder, "发票扫描件.pdf"), (ts, ts))

    def tearDown(self):
        self.tmp.cleanup()

    def test_collect_skips_txt_and_sorts(self):
        records = it.collect_invoices(self.folder)
        self.assertEqual(len(records), 4)
        self.assertEqual(records[0]["date"], date(2026, 10, 15))  # 扫描件按修改时间
        self.assertEqual(records[1]["date"], date(2026, 11, 5))

    def test_unknown_amount_noted(self):
        records = it.collect_invoices(self.folder)
        scan = [r for r in records if r["name"] == "发票扫描件.pdf"][0]
        self.assertIsNone(scan["amount"])
        self.assertIn("未识别金额", scan["notes"])
        self.assertIn("修改时间", scan["notes"])

    def test_monthly_summary(self):
        records = it.collect_invoices(self.folder)
        rows = {r[0]: r for r in it.monthly_summary(records)}
        self.assertEqual(rows["2026-12"][1], 2)
        self.assertAlmostEqual(rows["2026-12"][2], 1288.50)
        self.assertEqual(rows["2026-11"][2], 66.0)

    def test_ledger_roundtrip(self):
        records = it.collect_invoices(self.folder)
        out = os.path.join(self.folder, "台账.csv")
        it.write_ledger(records, out)
        back = it.read_ledger(out)
        self.assertEqual(len(back), 4)
        amounts = sorted(r["amount"] for r in back if r["amount"] is not None)
        self.assertEqual(amounts, [66.0, 88.50, 1200.00])

    def test_ledger_header(self):
        records = it.collect_invoices(self.folder)
        out = os.path.join(self.folder, "台账.csv")
        it.write_ledger(records, out)
        with open(out, encoding="utf-8-sig") as f:
            header = next(csv.reader(f))
        self.assertEqual(header, ["文件名", "日期", "金额", "备注"])


class TestRename(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = self.tmp.name
        for name in ["2026-12-01_¥88.50_打车.pdf",
                     "2026-12-01_¥88.50_打车2.pdf",
                     "2026-12-20_酒店_1200.00.pdf"]:
            with open(os.path.join(self.folder, name), "wb") as f:
                f.write(b"x")

    def tearDown(self):
        self.tmp.cleanup()

    def test_plan_format_and_sequence(self):
        records = it.collect_invoices(self.folder)
        plan = it.plan_renames(records)
        names = sorted(os.path.basename(d) for _s, d in plan)
        self.assertEqual(names, ["2026-12-01_88.50_01.pdf",
                                 "2026-12-01_88.50_02.pdf",
                                 "2026-12-20_1200.00_01.pdf"])

    def test_apply_no_overwrite(self):
        records = it.collect_invoices(self.folder)
        plan = it.plan_renames(records)
        done = it.apply_renames(plan)
        self.assertEqual(done, 3)
        files = sorted(os.listdir(self.folder))
        self.assertIn("2026-12-20_1200.00_01.pdf", files)
        # 再次规划：已规范命名的文件不应被改动成覆盖
        records2 = it.collect_invoices(self.folder)
        plan2 = it.plan_renames(records2)
        self.assertTrue(all(s == d for s, d in plan2))


class TestCLI(unittest.TestCase):
    def test_scan_and_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "2026-12-01_¥88.50.pdf"), "wb") as f:
                f.write(b"x")
            ledger = os.path.join(folder, "台账.csv")
            rc = it.main(["scan", folder, "-o", ledger])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.exists(ledger))
            self.assertEqual(it.main(["summary", ledger]), 0)

    def test_missing_folder(self):
        self.assertEqual(it.main(["scan", "/nonexistent-dir-xyz"]), 2)


if __name__ == "__main__":
    unittest.main()
