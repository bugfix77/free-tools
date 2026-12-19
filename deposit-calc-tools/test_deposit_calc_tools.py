import unittest

from deposit_calc_tools import (
    annualized_return,
    compare_terms,
    daily_yield_interest,
    early_withdrawal_loss,
    insurance_overage,
    maturity_total,
    rate_cut_cost,
    simple_interest,
    split_across_banks,
    threshold_gap,
)


class TestDepositCalcTools(unittest.TestCase):
    def test_simple_interest_3y(self):
        self.assertEqual(simple_interest(100000, 1.75, 3), 5250.00)

    def test_simple_interest_lower_rate(self):
        self.assertEqual(simple_interest(100000, 1.60, 3), 4800.00)

    def test_rate_cut_cost_450(self):
        self.assertEqual(rate_cut_cost(100000, 1.75, 1.60, 3), 450.00)

    def test_maturity_total(self):
        self.assertEqual(maturity_total(100000, 1.60, 3), 104800.00)

    def test_compare_terms_ranks_best_first(self):
        ranked = compare_terms(
            100000,
            [("3y 1.663%", 1.663, 3), ("5y 1.548%", 1.548, 5), ("1y 1.267%", 1.267, 1)],
        )
        self.assertEqual(ranked[0][0], "5y 1.548%")
        self.assertEqual(ranked[0][1], 7740.00)
        self.assertEqual(ranked[-1][0], "1y 1.267%")

    def test_annualized_return(self):
        self.assertEqual(annualized_return(100000, 4800, 3), 1.6)

    def test_threshold_gap_below(self):
        self.assertEqual(threshold_gap(120000, 200000), 80000.00)

    def test_threshold_gap_met(self):
        self.assertEqual(threshold_gap(100000, 100000), 0.00)

    def test_early_withdrawal_loss(self):
        self.assertEqual(early_withdrawal_loss(100000, 1.60, 0.10, 1), 1500.00)

    def test_daily_yield_interest(self):
        self.assertEqual(daily_yield_interest(10000, 0.2466, 365), 90.01)

    def test_insurance_overage(self):
        self.assertEqual(insurance_overage(620000), 120000.00)
        self.assertEqual(insurance_overage(480000), 0.00)

    def test_split_across_banks(self):
        self.assertEqual(split_across_banks(620000), [500000.00, 120000.00])
        self.assertEqual(split_across_banks(300000), [300000.00])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            simple_interest(1000, 1.0, 0)
        with self.assertRaises(ValueError):
            threshold_gap(1000, 0)


if __name__ == "__main__":
    unittest.main()
