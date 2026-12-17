import unittest
from money_calc_tools import (
    london_gold_to_cny_per_gram, gold_premium, gold_cost, recycle_discount,
    fx_cost, fx_spread_cost, fx_move_impact, pension_tax_saving, hourly_wage,
)

class TestGold(unittest.TestCase):
    def test_london_conversion(self):  # 3680.15 USD/oz at 6.7087 -> 793.77 CNY/g
        self.assertEqual(london_gold_to_cny_per_gram(3680.15, 6.7087), 793.77)
    def test_london_bad_rate(self):
        with self.assertRaises(ValueError):
            london_gold_to_cny_per_gram(3680.15, 0)
    def test_premium(self):  # brand 1108.18 vs raw 796.05
        r = gold_premium(1108.18, 796.05)
        self.assertEqual(r["premium_per_gram"], 312.13)
        self.assertEqual(r["premium_pct"], 39.21)
    def test_gold_cost(self):
        self.assertEqual(gold_cost(10, 796.05), 7960.5)
        self.assertEqual(gold_cost(100, 796.05), 79605.0)
    def test_recycle_discount(self):  # raw 796.05 vs recycle 762
        r = recycle_discount(796.05, 762)
        self.assertEqual(r["discount_per_gram"], 34.05)

class TestFx(unittest.TestCase):
    def test_fx_cost(self):
        self.assertEqual(fx_cost(10000, 6.7296), 67296.0)
    def test_spread(self):  # parity 6.7087 vs bank 6.7296 on 10k USD
        r = fx_spread_cost(10000, 6.7087, 6.7296)
        self.assertEqual(r["extra_vs_parity"], 209.0)
        self.assertEqual(r["parity_cost"], 67087.0)
    def test_move_impact(self):  # 1% move on 10k USD at 6.7087
        self.assertEqual(fx_move_impact(10000, 6.7087, 1), 670.87)
    def test_bad_rate(self):
        with self.assertRaises(ValueError):
            fx_cost(100, 0)

class TestPensionAndWage(unittest.TestCase):
    def test_pension_10pct(self):
        r = pension_tax_saving(12000, 10)
        self.assertEqual(r["saved_now"], 1200.0)
        self.assertEqual(r["net_saving"], 840.0)
    def test_pension_45pct(self):
        self.assertEqual(pension_tax_saving(12000, 45)["net_saving"], 5040.0)
    def test_pension_3pct_breakeven(self):
        self.assertEqual(pension_tax_saving(12000, 3)["net_saving"], 0.0)
    def test_hourly_wage(self):  # 6000 at 40h/wk -> 34.62; 6500 at 36h -> 41.67
        self.assertEqual(hourly_wage(6000, 40), 34.62)
        self.assertEqual(hourly_wage(6500, 36), 41.67)

if __name__ == "__main__":
    unittest.main()
