import unittest
from deposit_compare_tools import term_deposit_interest, compare_rates, hourly_wage, workstyle_change

class TestDeposit(unittest.TestCase):
    def test_interest(self):
        self.assertEqual(term_deposit_interest(100000, 1.75, 3), 5250.0)
        self.assertEqual(term_deposit_interest(100000, 1.60, 3), 4800.0)
    def test_compare_spread(self):
        r = compare_rates(100000, 3, {"A": 1.75, "B": 1.60})
        self.assertEqual(r["spread_yuan"], 450.0)
        self.assertEqual(r["best_bank"], "A")
    def test_hourly(self):
        self.assertEqual(hourly_wage(6000, 40), 34.62)
        self.assertEqual(hourly_wage(6500, 36), 41.67)
    def test_workstyle(self):
        r = workstyle_change(6000, 40, 6500, 36)
        self.assertAlmostEqual(r["hourly_change_pct"], 20.37, places=1)
        self.assertEqual(r["extra_half_days_per_year"], 52.0)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            term_deposit_interest(-1, 1.0, 1)
        with self.assertRaises(ValueError):
            compare_rates(1000, 1, {})

if __name__ == "__main__":
    unittest.main()
