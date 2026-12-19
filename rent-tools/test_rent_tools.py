import unittest

from rent_tools import (
    monthly_summary,
    settle_up,
    split_by_days,
    split_evenly,
    split_rent_by_area,
)


class SplitRentByAreaTest(unittest.TestCase):
    def test_proportional(self):
        shares = split_rent_by_area(3900, {"A": 20, "B": 10, "C": 9})
        self.assertAlmostEqual(shares["A"], 2000.0)
        self.assertAlmostEqual(shares["B"], 1000.0)
        self.assertAlmostEqual(shares["C"], 900.0)

    def test_shares_sum_to_total_with_rounding(self):
        shares = split_rent_by_area(1000, {"A": 1, "B": 1, "C": 1})
        self.assertAlmostEqual(sum(shares.values()), 1000.0)

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            split_rent_by_area(-1, {"A": 1})
        with self.assertRaises(ValueError):
            split_rent_by_area(100, {})
        with self.assertRaises(ValueError):
            split_rent_by_area(100, {"A": 0})


class SplitByDaysTest(unittest.TestCase):
    def test_partial_month(self):
        shares = split_by_days(300, {"A": 30, "B": 15})
        self.assertAlmostEqual(shares["A"], 200.0)
        self.assertAlmostEqual(shares["B"], 100.0)

    def test_zero_days_pays_nothing(self):
        shares = split_by_days(90, {"A": 30, "B": 0})
        self.assertAlmostEqual(shares["B"], 0.0)
        self.assertAlmostEqual(shares["A"], 90.0)

    def test_all_zero_rejected(self):
        with self.assertRaises(ValueError):
            split_by_days(90, {"A": 0, "B": 0})


class SplitEvenlyTest(unittest.TestCase):
    def test_cent_exact(self):
        shares = split_evenly(100, ["A", "B", "C"])
        self.assertAlmostEqual(sum(shares.values()), 100.0)
        self.assertEqual(sorted(shares.values()), [33.33, 33.33, 33.34])


class SettleUpTest(unittest.TestCase):
    def test_one_payer(self):
        transfers = settle_up(
            {"A": 300, "B": 0, "C": 0}, {"A": 100, "B": 100, "C": 100}
        )
        self.assertEqual(len(transfers), 2)
        total_to_a = sum(t[2] for t in transfers if t[1] == "A")
        self.assertAlmostEqual(total_to_a, 200.0)

    def test_already_settled(self):
        self.assertEqual(settle_up({"A": 50}, {"A": 50}), [])

    def test_mismatched_totals_rejected(self):
        with self.assertRaises(ValueError):
            settle_up({"A": 100}, {"A": 90})


class MonthlySummaryTest(unittest.TestCase):
    def test_totals_match(self):
        summary = monthly_summary(4500, {"主卧": 18, "次卧": 12, "小卧": 9},
                                  {"水电": 360, "网费": 100})
        self.assertAlmostEqual(sum(r["total"] for r in summary.values()), 4960.0)
        self.assertGreater(summary["主卧"]["rent"], summary["小卧"]["rent"])


if __name__ == "__main__":
    unittest.main()
