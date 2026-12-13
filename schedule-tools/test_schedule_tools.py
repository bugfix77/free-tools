import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from schedule_tools import build_schedule, render


class TestSchedule(unittest.TestCase):
    def test_fair_rotation(self):
        rows, warnings, counts = build_schedule(["甲", "乙", "丙"], date(2026, 12, 14), 9)
        self.assertEqual(counts, {"甲": 3, "乙": 3, "丙": 3})
        self.assertEqual(warnings, [])

    def test_rest_weekend(self):
        # 2026-12-14 是周一；休息周六(5)周日(6)
        rows, _, _ = build_schedule(["甲", "乙"], date(2026, 12, 14), 7, rest_weekdays=[5, 6])
        self.assertEqual(rows[5][1], [])
        self.assertEqual(rows[6][1], [])

    def test_max_consecutive(self):
        rows, _, counts = build_schedule(["甲", "乙"], date(2026, 12, 14), 8, max_consecutive=3)
        streak = 0
        for _, chosen in rows:
            streak = streak + 1 if "甲" in chosen else 0
            self.assertLessEqual(streak, 3)

    def test_unavailable(self):
        rows, _, _ = build_schedule(["甲", "乙"], date(2026, 12, 14), 3,
                                    unavailable={"甲": {date(2026, 12, 14)}})
        self.assertNotIn("甲", rows[0][1])

    def test_per_day_two(self):
        rows, _, counts = build_schedule(["甲", "乙", "丙", "丁"], date(2026, 12, 14), 4, shifts_per_day=2)
        self.assertTrue(all(len(c) == 2 for _, c in rows))
        self.assertEqual(sum(counts.values()), 8)

    def test_render(self):
        rows, _, counts = build_schedule(["甲"], date(2026, 12, 14), 2)
        out = render(rows, counts)
        self.assertIn("排班表", out)
        self.assertIn("甲：2 班", out)


if __name__ == "__main__":
    unittest.main()
