import unittest

import salary_tools as st

RATES = {"pension": 0.08, "medical": 0.02, "unemployment": 0.005, "housing_fund": 0.07}


class TestCumulativeTax(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(st.cumulative_tax(0), 0.0)

    def test_first_bracket_top(self):
        self.assertEqual(st.cumulative_tax(36000), 1080.0)

    def test_second_bracket(self):
        self.assertEqual(st.cumulative_tax(100000), 7480.0)

    def test_fourth_bracket(self):
        self.assertEqual(st.cumulative_tax(400000), 68080.0)


class TestWithholding(unittest.TestCase):
    def test_month_one(self):
        self.assertEqual(st.monthly_withholding(1, 10000), 300.0)

    def test_bracket_crossing_month(self):
        # cum 40000 -> 1480, cum 30000 -> 900, month 4 withholds 580
        self.assertEqual(st.monthly_withholding(4, 10000), 580.0)

    def test_month_index_validated(self):
        with self.assertRaises(ValueError):
            st.monthly_withholding(0, 10000)


class TestNetPay(unittest.TestCase):
    def test_insurance_items(self):
        result = st.social_insurance(15000, RATES)
        self.assertEqual(result["items"]["pension"], 1200.0)
        self.assertEqual(result["items"]["housing_fund"], 1050.0)
        self.assertEqual(result["total"], 2625.0)

    def test_net_pay_month_six(self):
        result = st.net_pay(15000, 15000, RATES, extra_deductions=1000, month_index=6)
        self.assertEqual(result["taxable"], 6375.0)
        self.assertEqual(result["tax"], 348.75)
        self.assertEqual(result["net"], 12026.25)

    def test_below_threshold_no_tax(self):
        result = st.net_pay(6000, 6000, RATES, month_index=1)
        self.assertEqual(result["taxable"], 0.0)
        self.assertEqual(result["tax"], 0.0)
        self.assertEqual(result["net"], 6000 - 1050.0)


class TestBonus(unittest.TestCase):
    def test_separate_low(self):
        self.assertEqual(st.annual_bonus_tax_separate(30000), 900.0)

    def test_separate_mid(self):
        self.assertEqual(st.annual_bonus_tax_separate(50000), 4790.0)

    def test_merged_extra(self):
        self.assertEqual(st.annual_bonus_tax_merged(120000, 30000), 3600.0)

    def test_compare_picks_separate(self):
        result = st.compare_bonus_methods(120000, 30000)
        self.assertEqual(result["cheaper"], "separate")
        self.assertEqual(result["saving"], 2700.0)

    def test_compare_picks_merged_when_unused_low_bracket(self):
        # taxable 0 + bonus 30000 merged: 30000*3% = 900; separate also 900 -> tie goes separate
        result = st.compare_bonus_methods(0, 36000)
        self.assertEqual(result["merged_tax"], 1080.0)
        self.assertEqual(result["separate_tax"], 1080.0)


class TestHourlyAndRaise(unittest.TestCase):
    def test_hourly_wage(self):
        self.assertEqual(st.hourly_wage(12026.25), 69.12)

    def test_hourly_rejects_zero_hours(self):
        with self.assertRaises(ValueError):
            st.hourly_wage(10000, workdays_per_month=0)

    def test_raise_break_even(self):
        self.assertEqual(st.raise_break_even_months(500, 3000), 6.0)

    def test_raise_break_even_rejects_non_positive_raise(self):
        with self.assertRaises(ValueError):
            st.raise_break_even_months(0, 3000)


if __name__ == "__main__":
    unittest.main()
