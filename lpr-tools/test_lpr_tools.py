import unittest
from lpr_tools import monthly_payment, lpr_change_impact, remaining_principal, repricing_saving


class TestLprTools(unittest.TestCase):
    def test_payment_100w_35_30y(self):
        r = monthly_payment(1000000, 0.035, 30)
        self.assertEqual(r["months"], 360)
        self.assertAlmostEqual(r["monthly_payment"], 4490.45, delta=1.0)
        self.assertGreater(r["total_interest"], 600000)

    def test_payment_zero_rate(self):
        r = monthly_payment(120000, 0.0, 10)
        self.assertEqual(r["monthly_payment"], 1000.0)
        self.assertEqual(r["total_interest"], 0.0)

    def test_payment_zero_principal(self):
        r = monthly_payment(0, 0.035, 30)
        self.assertEqual(r["monthly_payment"], 0.0)

    def test_lpr_down_5bp(self):
        r = lpr_change_impact(1000000, 0.035, -5, 30)
        self.assertAlmostEqual(r["new_rate"], 0.0345, places=6)
        self.assertLess(r["monthly_diff"], 0)
        self.assertLess(r["total_interest_diff"], 0)
        # 5bp on 1M/30y saves roughly 27 yuan/month
        self.assertAlmostEqual(abs(r["monthly_diff"]), 27.0, delta=3.0)

    def test_lpr_up_10bp(self):
        r = lpr_change_impact(1000000, 0.035, 10, 30)
        self.assertGreater(r["monthly_diff"], 0)

    def test_lpr_no_change(self):
        r = lpr_change_impact(500000, 0.03, 0, 20)
        self.assertEqual(r["monthly_diff"], 0.0)

    def test_remaining_after_5y(self):
        r = remaining_principal(1000000, 0.035, 30, 5)
        self.assertEqual(r["paid_months"], 60)
        self.assertEqual(r["remaining_months"], 300)
        self.assertLess(r["remaining_principal"], 1000000)
        self.assertGreater(r["remaining_principal"], 800000)
        self.assertAlmostEqual(r["remaining_principal"] + r["principal_repaid"], 1000000, delta=0.01)

    def test_remaining_full_term(self):
        r = remaining_principal(1000000, 0.035, 30, 30)
        self.assertAlmostEqual(r["remaining_principal"], 0.0, delta=1.0)

    def test_remaining_zero_paid(self):
        r = remaining_principal(1000000, 0.035, 30, 0)
        self.assertEqual(r["remaining_principal"], 1000000.0)

    def test_repricing_down(self):
        r = repricing_saving(900000, 0.035, 0.0345, 25)
        self.assertGreater(r["monthly_saved"], 0)
        self.assertGreater(r["interest_saved"], 0)

    def test_repricing_same_rate(self):
        r = repricing_saving(900000, 0.035, 0.035, 25)
        self.assertEqual(r["monthly_saved"], 0.0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            monthly_payment(-1, 0.035, 30)
        with self.assertRaises(ValueError):
            monthly_payment(1000, 1.5, 30)
        with self.assertRaises(ValueError):
            lpr_change_impact(1000, 0.0001, -5, 30)

    def test_total_consistency(self):
        r = monthly_payment(800000, 0.031, 25)
        self.assertAlmostEqual(r["monthly_payment"] * r["months"], r["total_paid"], delta=2.0)


if __name__ == "__main__":
    unittest.main()
