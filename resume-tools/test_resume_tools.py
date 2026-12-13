import unittest

from resume_tools import (
    check_resume, extract_jd_keywords, to_markdown,
    tracker_add, tracker_stats, load_tracker, save_tracker,
)
import tempfile
from pathlib import Path

RESUME = """张三
邮箱：zhangsan@example.com 手机：13800138000
教育背景
XX大学 本科 计算机专业
工作经历
负责数据清洗工作，处理 2000+ 行订单数据，效率提升 30%
参与团队日常协作，负责报表整理
技能
Python、Excel、SQL
"""


class TestCheck(unittest.TestCase):
    def test_coverage(self):
        r = check_resume(RESUME, ["Python", "Excel", "Java"])
        self.assertEqual(r["found"], ["Python", "Excel"])
        self.assertEqual(r["missing"], ["Java"])
        self.assertAlmostEqual(r["coverage_pct"], 66.7)

    def test_quantified_and_contact(self):
        r = check_resume(RESUME, [])
        self.assertGreaterEqual(r["quantified_lines"], 1)
        self.assertTrue(r["contact"]["邮箱"])
        self.assertTrue(r["contact"]["手机号"])
        self.assertTrue(r["sections"]["教育背景"])
        self.assertTrue(r["sections"]["技能"])

    def test_missing_contact_suggestion(self):
        r = check_resume("李四\n做过一些工作", [])
        self.assertFalse(r["contact"]["邮箱"])
        self.assertTrue(any("邮箱" in s for s in r["suggestions"]))

    def test_jd_keywords(self):
        kws = extract_jd_keywords("熟悉 Python 与 SQL，有数据分析经验，Excel 熟练")
        self.assertIn("python", [k.lower() for k in kws])
        self.assertIn("数据分析", kws)


class TestMarkdown(unittest.TestCase):
    def test_to_markdown(self):
        md = to_markdown(RESUME)
        self.assertTrue(md.startswith("# 张三"))
        self.assertIn("## 教育背景", md)
        self.assertIn("## 工作经历", md)


class TestTracker(unittest.TestCase):
    def test_add_and_stats(self):
        data = {"records": []}
        tracker_add(data, "甲公司", "数据分析", "2026-12-01", "面试")
        tracker_add(data, "乙公司", "运营", "2026-12-02", "已投递")
        tracker_add(data, "丙公司", "运营", "2026-12-03", "offer")
        s = tracker_stats(data)
        self.assertEqual(s["total"], 3)
        self.assertAlmostEqual(s["response_rate_pct"], 66.7)

    def test_bad_status(self):
        with self.assertRaises(ValueError):
            tracker_add({"records": []}, "甲", "乙", status="乱写")

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "t.json"
            data = {"records": []}
            tracker_add(data, "甲公司", "分析", "2026-12-01")
            save_tracker(p, data)
            self.assertEqual(load_tracker(p)["records"][0]["company"], "甲公司")


if __name__ == "__main__":
    unittest.main()
