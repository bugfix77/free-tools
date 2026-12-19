"""pension-tools 测试：13 个用例。"""
import unittest

from pension_tools import (
    basic_pension,
    personal_account_pension,
    replacement_rate,
    total_pension,
    years_gap,
)


class TestPersonal(unittest.TestCase):
    def test_60(self):
        r = personal_account_pension(139000, 60)
        self.assertEqual(r["monthly"], 1000.0)
        self.assertEqual(r["payout_months"], 139)

    def test_50(self):
        r = personal_account_pension(195000, 50)
        self.assertEqual(r["monthly"], 1000.0)
        self.assertEqual(r["payout_months"], 195)

    def test_bad_age(self):
        with self.assertRaises(ValueError):
            personal_account_pension(100000, 58)

    def test_negative(self):
        with self.assertRaises(ValueError):
            personal_account_pension(-1, 60)


class TestBasic(unittest.TestCase):
    def test_index1_30y(self):
        r = basic_pension(8000, 1.0, 30)
        self.assertEqual(r["monthly"], 2400.0)

    def test_index06(self):
        r = basic_pension(8000, 0.6, 15)
        self.assertEqual(r["indexed_wage"], 4800.0)
        self.assertEqual(r["monthly"], 960.0)

    def test_index_out(self):
        with self.assertRaises(ValueError):
            basic_pension(8000, 3.5, 30)


class TestTotal(unittest.TestCase):
    def test_total(self):
        r = total_pension(8000, 1.0, 30, 139000, 60)
        self.assertEqual(r["total_monthly"], 3400.0)
        self.assertEqual(r["yearly"], 40800.0)


class TestGap(unittest.TestCase):
    def test_gap(self):
        r = years_gap(11.5, 15, 5000)
        self.assertEqual(r["gap_years"], 3.5)
        self.assertEqual(r["gap_months"], 42)
        self.assertEqual(r["back_pay_estimate"], 42000.0)
        self.assertFalse(r["meets_minimum"])

    def test_met(self):
        r = years_gap(20, 15, 5000)
        self.assertTrue(r["meets_minimum"])
        self.assertEqual(r["gap_years"], 0.0)
        self.assertEqual(r["back_pay_estimate"], 0.0)

    def test_20y_rule(self):
        r = years_gap(15, 20, 6000)
        self.assertEqual(r["gap_years"], 5.0)
        self.assertEqual(r["back_pay_estimate"], 72000.0)


class TestReplacement(unittest.TestCase):
    def test_rate(self):
        r = replacement_rate(3400, 8000)
        self.assertEqual(r["rate_percent"], 42.5)

    def test_zero_wage(self):
        with self.assertRaises(ValueError):
            replacement_rate(3400, 0)


if __name__ == "__main__":
    unittest.main()
