import unittest
from datetime import date

from travel_tools import build_itinerary, estimate_budget, build_packing


class TestItinerary(unittest.TestCase):
    def test_days_and_dates(self):
        text = build_itinerary("大理", 3, date(2026, 12, 20), "休闲")
        self.assertIn("第 1 天（2026-12-20 周日）", text)
        self.assertIn("第 3 天", text)
        self.assertIn("返程", text)
        self.assertIn("出发前必办", text)

    def test_bad_days(self):
        with self.assertRaises(ValueError):
            build_itinerary("大理", 0)


class TestBudget(unittest.TestCase):
    def test_math(self):
        b = estimate_budget(days=3, people=2, tier="经济", transport_total=1000)
        # 住宿 2晚×1间×200=400；餐饮 3×2×100=600；门票 3×2×50=300；市内 3×2×30=180
        self.assertEqual(b["hotel"], 400)
        self.assertEqual(b["food"], 600)
        self.assertEqual(b["tickets"], 300)
        self.assertEqual(b["local_transport"], 180)
        subtotal = 1000 + 400 + 600 + 300 + 180
        self.assertEqual(b["misc"], round(subtotal * 0.1))
        self.assertEqual(b["total"], subtotal + b["misc"])
        self.assertEqual(b["per_person"], round(b["total"] / 2))

    def test_rooms_ceil(self):
        b = estimate_budget(days=2, people=3, tier="舒适")
        self.assertEqual(b["rooms"], 2)
        self.assertEqual(b["nights"], 1)

    def test_one_day_no_hotel(self):
        b = estimate_budget(days=1, people=1, tier="经济")
        self.assertEqual(b["hotel"], 0)

    def test_bad_tier(self):
        with self.assertRaises(ValueError):
            estimate_budget(2, 1, "豪华")


class TestPacking(unittest.TestCase):
    def test_season_and_type(self):
        text = build_packing("冬", 5, "山地")
        self.assertIn("羽绒服", text)
        self.assertIn("登山鞋", text)
        self.assertIn("内衣裤×5", text)

    def test_bad_season(self):
        with self.assertRaises(ValueError):
            build_packing("雨季")


if __name__ == "__main__":
    unittest.main()
