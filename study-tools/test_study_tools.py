import unittest
from datetime import date

from study_tools import build_flashcards, build_plan, study_stats, load_cards
import tempfile
from pathlib import Path


class TestCards(unittest.TestCase):
    def test_build(self):
        text = build_flashcards([{"front": "1+1=?", "back": "2"}])
        self.assertIn("卡 1：1+1=?", text)
        self.assertIn("<details>", text)

    def test_shuffle_seed_stable(self):
        cards = [{"front": f"Q{i}", "back": f"A{i}"} for i in range(5)]
        self.assertEqual(build_flashcards(cards, True, 7), build_flashcards(cards, True, 7))

    def test_load_csv(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "qa.csv"
            p.write_text("问题,答案\n首都是哪,北京\n,空题跳过\n", encoding="utf-8")
            cards, skipped = load_cards(p)
            self.assertEqual(len(cards), 1)
            self.assertEqual(skipped, 1)


class TestPlan(unittest.TestCase):
    def test_intervals(self):
        text = build_plan(["数学"], date(2026, 12, 13))
        self.assertIn("2026-12-14", text)  # +1 天
        self.assertIn("2027-01-12", text)  # +30 天

    def test_same_day_merge(self):
        text = build_plan(["数学", "英语"], date(2026, 12, 13), [1])
        self.assertIn("数学、英语", text)


class TestStats(unittest.TestCase):
    def test_stats(self):
        rows = [
            {"date": "2026-12-11", "minutes": "60", "subject": "数学"},
            {"date": "2026-12-12", "minutes": "30", "subject": "英语"},
            {"date": "2026-12-13", "minutes": "90", "subject": "数学"},
            {"date": "坏日期", "minutes": "10", "subject": "数学"},
        ]
        s = study_stats(rows)
        self.assertEqual(s["total_minutes"], 180)
        self.assertEqual(s["study_days"], 3)
        self.assertEqual(s["by_subject"]["数学"], 150)
        self.assertEqual(s["current_streak"], 3)
        self.assertEqual(s["bad_rows"], 1)


if __name__ == "__main__":
    unittest.main()
