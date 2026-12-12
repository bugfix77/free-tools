#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_validator 测试。运行：python -m unittest test_data_validator -v"""
import csv
import os
import unittest

import data_validator as dv

HEADER = ["订单号", "客户", "邮箱", "金额", "下单日期", "数量"]


def load_sample():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_orders.csv")
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return list(reader), reader.fieldnames


class TestClassify(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(dv.classify_value("42"), "int")
        self.assertEqual(dv.classify_value("3.14"), "float")
        self.assertEqual(dv.classify_value("2026-12-01"), "date")
        self.assertEqual(dv.classify_value(""), "empty")
        self.assertEqual(dv.classify_value("张三"), "text")

    def test_infer_type(self):
        t, _ = dv.infer_column_type(["1", "2", "3"])
        self.assertEqual(t, "int")
        t, _ = dv.infer_column_type(["1.5", "2", "3.0"])
        self.assertEqual(t, "float")
        t, _ = dv.infer_column_type(["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "坏日期"])
        self.assertEqual(t, "date")


class TestAnalyzeSample(unittest.TestCase):
    def setUp(self):
        self.rows, self.header = load_sample()
        self.result = dv.analyze(self.rows, self.header, key="订单号",
                                 required=["客户"], ranges={"金额": (0, 10000)})
        self.messages = " ".join(m for _lv, m in self.result["issues"])

    def test_dup_rows(self):
        self.assertEqual(self.result["dup_rows"], 1)

    def test_dup_key(self):
        self.assertIn("主键列「订单号」", self.messages)
        self.assertIn("A005", self.messages)

    def test_required_empty(self):
        self.assertIn("必填列「客户」", self.messages)

    def test_bad_email(self):
        self.assertIn("邮箱列「邮箱」", self.messages)

    def test_bad_amount_format(self):
        self.assertIn("列「金额」", self.messages)
        self.assertIn("abc", self.messages)

    def test_range_violation(self):
        self.assertIn("超出范围", self.messages)
        self.assertIn("99999", self.messages)

    def test_bad_date(self):
        self.assertIn("下单日期", self.messages)

    def test_score_below_100(self):
        self.assertLess(self.result["score"], 100)
        self.assertGreaterEqual(self.result["score"], 0)

    def test_report(self):
        report = dv.build_report(self.result, "sample_orders.csv")
        self.assertIn("质量分", report)
        self.assertIn("问题清单", report)
        self.assertIn("金额", report)


class TestCleanData(unittest.TestCase):
    def test_clean_scores_high(self):
        rows = [{"id": "1", "name": "a", "amt": "10"},
                {"id": "2", "name": "b", "amt": "20"},
                {"id": "3", "name": "c", "amt": "30"}]
        result = dv.analyze(rows, ["id", "name", "amt"], key="id")
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["score"], 100)


if __name__ == "__main__":
    unittest.main()
