#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""weekly_report.py 的测试。运行：python -m unittest test_weekly_report -v"""

import csv
import tempfile
import unittest
from datetime import date
from pathlib import Path

import weekly_report as wr


def make_records():
    # 本周：2026-01-06 ~ 2026-01-12；上周：2025-12-30 ~ 2026-01-05
    return [
        # 上周
        {"date": date(2026, 1, 1), "product": "保温杯", "amount": 100.0, "refund": 0.0, "quantity": 1},
        {"date": date(2026, 1, 3), "product": "保温杯", "amount": 100.0, "refund": 0.0, "quantity": 1},
        {"date": date(2026, 1, 4), "product": "雨伞", "amount": 50.0, "refund": 0.0, "quantity": 1},
        # 本周
        {"date": date(2026, 1, 7), "product": "保温杯", "amount": 100.0, "refund": 0.0, "quantity": 1},
        {"date": date(2026, 1, 8), "product": "保温杯", "amount": 200.0, "refund": 0.0, "quantity": 2},
        {"date": date(2026, 1, 9), "product": "雨伞", "amount": 50.0, "refund": 50.0, "quantity": 1},
        {"date": date(2026, 1, 10), "product": "充电宝", "amount": 150.0, "refund": 0.0, "quantity": 1},
        {"date": date(2026, 1, 12), "product": "充电宝", "amount": 150.0, "refund": 0.0, "quantity": 1},
    ]


class TestMetrics(unittest.TestCase):
    def test_current_week(self):
        cur = wr.compute_metrics(make_records(), date(2026, 1, 6), date(2026, 1, 12))
        self.assertEqual(cur["orders"], 5)
        self.assertEqual(cur["gross"], 650.0)
        self.assertEqual(cur["refund_total"], 50.0)
        self.assertEqual(cur["revenue"], 600.0)
        self.assertEqual(cur["refund_orders"], 1)
        self.assertAlmostEqual(cur["refund_order_rate"], 0.2)
        self.assertAlmostEqual(cur["refund_amount_rate"], 50 / 650)
        self.assertAlmostEqual(cur["avg_order"], 120.0)
        # Top1 应为充电宝（300）或保温杯（300）——并列时任一，但前两位营收均为300
        top_revenues = [s["revenue"] for _, s in cur["top5"][:2]]
        self.assertEqual(top_revenues, [300.0, 300.0])

    def test_previous_week(self):
        prev = wr.compute_metrics(make_records(), date(2025, 12, 30), date(2026, 1, 5))
        self.assertEqual(prev["orders"], 3)
        self.assertEqual(prev["revenue"], 250.0)

    def test_pct_change(self):
        self.assertAlmostEqual(wr.pct_change(600, 250), 1.4)
        self.assertIsNone(wr.pct_change(100, 0))


class TestReport(unittest.TestCase):
    def test_markdown_content(self):
        md, cur, prev = wr.build_report(make_records())
        self.assertIn("电商周报", md)
        self.assertIn("¥600.00", md)
        self.assertIn("20.0%", md)  # 退款订单率
        self.assertIn("Top5 商品", md)
        self.assertIn("充电宝", md)
        self.assertIn("▲ 140.0%", md)  # 营收环比


class TestLoadSales(unittest.TestCase):
    def test_chinese_headers_and_status_refund(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sales.csv"
            with open(p, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["下单日期", "商品名称", "实付金额", "订单状态", "数量"])
                w.writerow(["2026/1/7", "保温杯", "¥100.00", "已完成", "1"])
                w.writerow(["2026-01-08", "雨伞", "50", "已退款", "1"])
            records = wr.load_sales(p)
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0]["amount"], 100.0)
            self.assertEqual(records[1]["refund"], 50.0)  # 状态退款 → 全额退款

    def test_explicit_columns(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sales.csv"
            with open(p, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["d", "p", "a", "r"])
                w.writerow(["2026-01-07", "杯子", "80", "20"])
            records = wr.load_sales(p, date_col="d", product_col="p", amount_col="a", refund_col="r")
            self.assertEqual(records[0]["refund"], 20.0)


if __name__ == "__main__":
    unittest.main()
