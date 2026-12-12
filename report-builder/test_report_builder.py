"""report_builder 测试：python -m unittest test_report_builder -v"""
import os
import tempfile
import unittest

import report_builder as rb

SAMPLE = """日期,商品,数量,金额
2026-12-01,蓝牙耳机,3,897.00
2026-12-01,手机壳,10,290.00
2026-12-02,蓝牙耳机,5,1495.00
2026-12-03,充电宝,4,516.00
2026-12-08,蓝牙耳机,2,598.00
"""


class TestReportBuilder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.csv = os.path.join(self.tmp.name, "sales.csv")
        with open(self.csv, "w", encoding="utf-8") as f:
            f.write(SAMPLE)
        self.fields, self.rows = rb.read_csv(self.csv)

    def tearDown(self):
        self.tmp.cleanup()

    def test_to_number(self):
        self.assertEqual(rb.to_number("¥1,200.50"), 1200.50)
        self.assertEqual(rb.to_number("12%"), 0.12)
        self.assertIsNone(rb.to_number("abc"))

    def test_parse_date(self):
        self.assertEqual(rb.parse_date("2026-12-01").day, 1)
        self.assertEqual(rb.parse_date("2026年12月3日").day, 3)
        self.assertIsNone(rb.parse_date("不是日期"))

    def test_detect_columns(self):
        numeric, date_col, group = rb.detect_columns(self.fields, self.rows)
        self.assertIn("金额", numeric)
        self.assertEqual(date_col, "日期")
        self.assertEqual(group, "商品")

    def test_summarize(self):
        s = rb.summarize(self.rows, ["金额"])
        self.assertAlmostEqual(s["金额"]["合计"], 3796.00)
        self.assertEqual(s["金额"]["个数"], 5)

    def test_top_ranking(self):
        ranking = rb.top_ranking(self.rows, "商品", "金额", top_n=2)
        self.assertEqual(ranking[0][0], "蓝牙耳机")
        self.assertAlmostEqual(ranking[0][1], 2990.00)
        self.assertEqual(len(ranking), 2)

    def test_trend_day_and_week(self):
        day = rb.trend_series(self.rows, "日期", "金额", "day")
        self.assertEqual(day[0][0], "2026-12-01")
        self.assertAlmostEqual(day[0][1], 1187.00)
        self.assertIsNone(day[0][2])
        self.assertIsNotNone(day[1][2])
        week = rb.trend_series(self.rows, "日期", "金额", "week")
        self.assertTrue(all("-W" in label for label, _, _ in week))

    def test_build_markdown(self):
        content = rb.build_report(self.csv, title="测试报告")
        self.assertIn("# 测试报告", content)
        self.assertIn("Top 排行", content)
        self.assertIn("蓝牙耳机", content)
        self.assertIn("趋势", content)

    def test_build_html(self):
        content = rb.build_report(self.csv, fmt="html")
        self.assertIn("<table", content)
        self.assertIn("<h1>", content)

    def test_template(self):
        tpl = os.path.join(self.tmp.name, "tpl.md")
        with open(tpl, "w", encoding="utf-8") as f:
            f.write("标题：{title}\n{summary}\n生成于 {generated_at}")
        content = rb.build_report(self.csv, title="周报", template=tpl)
        self.assertTrue(content.startswith("标题：周报"))
        self.assertIn("数据行数：5 行", content)

    def test_bad_column_raises(self):
        with self.assertRaises(ValueError):
            rb.build_report(self.csv, group="不存在的列")

    def test_main_writes_file(self):
        out = os.path.join(self.tmp.name, "out.md")
        rc = rb.main([self.csv, "-o", out, "--by", "week", "--top", "3"])
        self.assertEqual(rc, 0)
        with open(out, encoding="utf-8") as f:
            self.assertIn("按周汇总", f.read())


if __name__ == "__main__":
    unittest.main()
