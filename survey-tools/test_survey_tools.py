import unittest

from survey_tools import (build_report, choice_distribution, classify_columns,
                          score_stats, word_frequency)

COLS = ["满意度", "渠道", "建议"]
ROWS = [
    {"满意度": "5", "渠道": "朋友推荐", "建议": "希望配送更快一点，包装很好"},
    {"满意度": "4", "渠道": "朋友推荐;广告", "建议": "配送速度还可以，客服态度很好"},
    {"满意度": "5", "渠道": "广告", "建议": "价格偏贵，希望有优惠活动"},
    {"满意度": "3", "渠道": "搜索", "建议": "配送太慢了，等了很久"},
    {"满意度": "", "渠道": "朋友推荐", "建议": ""},
]


class TestSurveyTools(unittest.TestCase):
    def test_classify(self):
        kinds = classify_columns(COLS, ROWS)
        self.assertEqual(kinds["满意度"], "score")
        self.assertEqual(kinds["渠道"], "choice")
        self.assertEqual(kinds["建议"], "open")  # 一人一答的长文本判开放题

    def test_classify_override(self):
        kinds = classify_columns(COLS, ROWS, open_cols=["渠道"])
        self.assertEqual(kinds["渠道"], "open")

    def test_classify_unknown_col(self):
        with self.assertRaises(ValueError):
            classify_columns(COLS, ROWS, score_cols=["不存在"])

    def test_score_stats(self):
        st = score_stats([r["满意度"] for r in ROWS])
        self.assertEqual(st["count"], 4)
        self.assertEqual(st["mean"], 4.25)
        self.assertEqual(st["median"], 4.5)
        self.assertEqual(st["skipped"], 1)

    def test_choice_multi(self):
        dist, answered = choice_distribution([r["渠道"] for r in ROWS])
        self.assertEqual(answered, 5)
        d = dict((o, n) for o, n, _ in dist)
        self.assertEqual(d["朋友推荐"], 3)
        self.assertEqual(d["广告"], 2)
        self.assertEqual(d["搜索"], 1)

    def test_word_frequency(self):
        freq = dict(word_frequency([r["建议"] for r in ROWS], top=20))
        self.assertGreaterEqual(freq.get("配送", 0), 3)
        self.assertNotIn("希望", freq)  # 停用词过滤

    def test_report(self):
        kinds = classify_columns(COLS, ROWS, open_cols=["建议"])
        report = build_report(COLS, ROWS, kinds)
        self.assertIn("答卷数：5", report)
        self.assertIn("均值 **4.25**", report)
        self.assertIn("朋友推荐", report)
        self.assertIn("示例原话", report)


if __name__ == "__main__":
    unittest.main()
