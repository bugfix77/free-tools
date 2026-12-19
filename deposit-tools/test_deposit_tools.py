import unittest

from deposit_tools import lump_sum, ladder_saving, real_return, early_withdrawal_loss


class TestLumpSum(unittest.TestCase):
    def test_three_year(self):
        r = lump_sum(100000, 0.0175, 3)
        self.assertEqual(r["interest"], 5250.0)
        self.assertEqual(r["total"], 105250.0)

    def test_zero_years(self):
        self.assertEqual(lump_sum(100000, 0.0175, 0)["interest"], 0.0)

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            lump_sum(-1, 0.01, 1)


class TestLadder(unittest.TestCase):
    def test_three_parts(self):
        r = ladder_saving(90000, {1: 0.014, 2: 0.0155, 3: 0.0175})
        # 30000*0.014*1=420; 30000*0.0155*2=930; 30000*0.0175*3=1575
        self.assertEqual(r["total_interest"], 2925.0)
        self.assertEqual(len(r["rows"]), 3)

    def test_weighted_rate(self):
        r = ladder_saving(90000, {1: 0.014, 2: 0.0155, 3: 0.0175})
        # (420+930+1575)/(30000*1+30000*2+30000*3)=2925/180000=0.01625
        self.assertEqual(r["weighted_annual_rate"], 0.01625)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            ladder_saving(1000, {})


class TestRealReturn(unittest.TestCase):
    def test_inflation_erodes(self):
        r = real_return(100000, 0.0175, 3, 0.02)
        self.assertEqual(r["nominal_total"], 105250.0)
        self.assertLess(r["real_value_today"], 100000)
        self.assertLess(r["real_gain"], 0)

    def test_zero_inflation(self):
        r = real_return(100000, 0.0175, 3, 0.0)
        self.assertEqual(r["real_value_today"], 105250.0)


class TestEarlyWithdrawal(unittest.TestCase):
    def test_one_year_early(self):
        r = early_withdrawal_loss(100000, 0.0175, 3, 1)
        self.assertEqual(r["maturity_interest"], 5250.0)
        self.assertEqual(r["early_interest"], 250.0)
        self.assertEqual(r["loss"], 5000.0)

    def test_half_year(self):
        r = early_withdrawal_loss(100000, 0.0175, 3, 0.5)
        self.assertEqual(r["early_interest"], 125.0)

    def test_held_beyond_term_rejected(self):
        with self.assertRaises(ValueError):
            early_withdrawal_loss(100000, 0.0175, 3, 4)

    def test_custom_demand_rate(self):
        r = early_withdrawal_loss(100000, 0.0175, 3, 1, demand_rate=0.005)
        self.assertEqual(r["early_interest"], 500.0)

    def test_zero_principal(self):
        r = early_withdrawal_loss(0, 0.0175, 3, 1)
        self.assertEqual(r["loss"], 0.0)


if __name__ == "__main__":
    unittest.main()
