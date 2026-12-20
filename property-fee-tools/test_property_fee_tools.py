import unittest

from property_fee_tools import (
    annual_property_fee, compare_communities, fee_per_day, late_fee,
    monthly_property_fee, prepay_saving, rate_increase_impact,
    total_home_fees, vacancy_fee,
)


class TestPropertyFeeTools(unittest.TestCase):
    def test_monthly(self):
        self.assertEqual(monthly_property_fee(100, 2.5), 250.0)

    def test_annual(self):
        self.assertEqual(annual_property_fee(100, 2.5), 3000.0)

    def test_annual_discount(self):
        self.assertEqual(annual_property_fee(100, 2.5, 12, 0.05), 2850.0)

    def test_annual_partial_year(self):
        self.assertEqual(annual_property_fee(90, 2.0, 6), 1080.0)

    def test_total_with_parking(self):
        r = total_home_fees(100, 2.5, parking_monthly=300)
        self.assertEqual(r["property_fee"], 3000.0)
        self.assertEqual(r["parking"], 3600.0)
        self.assertEqual(r["total"], 6600.0)

    def test_total_with_other(self):
        r = total_home_fees(80, 2.0, months=6, other_monthly=50)
        self.assertEqual(r["total"], 1260.0)

    def test_vacancy(self):
        r = vacancy_fee(100, 2.5, 6, 0.7)
        self.assertEqual(r["full_fee"], 1500.0)
        self.assertEqual(r["due"], 1050.0)
        self.assertEqual(r["saved"], 450.0)

    def test_vacancy_full_ratio(self):
        self.assertEqual(vacancy_fee(100, 2.5, 12, 1.0)["saved"], 0.0)

    def test_late_fee(self):
        r = late_fee(3000, 0.0005, 30)
        self.assertEqual(r["late_fee"], 45.0)
        self.assertEqual(r["total_due"], 3045.0)

    def test_late_fee_cap(self):
        self.assertEqual(late_fee(3000, 0.001, 365, cap=100)["late_fee"], 100.0)

    def test_late_fee_zero_days(self):
        self.assertEqual(late_fee(3000, 0.001, 0)["late_fee"], 0.0)

    def test_rate_increase(self):
        r = rate_increase_impact(100, 2.5, 3.0)
        self.assertEqual(r["extra"], 600.0)
        self.assertEqual(r["extra_per_month"], 50.0)

    def test_rate_decrease(self):
        self.assertEqual(rate_increase_impact(100, 3.0, 2.5)["extra"], -600.0)

    def test_compare_sorted(self):
        rows = compare_communities(100, {"A": 3.0, "B": 1.8, "C": 2.5})
        self.assertEqual([r["name"] for r in rows], ["B", "C", "A"])
        self.assertEqual(rows[0]["total"], 2160.0)

    def test_fee_per_day(self):
        self.assertEqual(fee_per_day(100, 2.5), 8.33)

    def test_prepay_saving(self):
        r = prepay_saving(100, 2.5, 12, 0.05)
        self.assertEqual(r["saved"], 150.0)
        self.assertEqual(r["prepaid_total"], 2850.0)

    def test_invalid_area(self):
        with self.assertRaises(ValueError):
            monthly_property_fee(0, 2.5)

    def test_invalid_discount(self):
        with self.assertRaises(ValueError):
            annual_property_fee(100, 2.5, 12, 1.0)

    def test_invalid_pay_ratio(self):
        with self.assertRaises(ValueError):
            vacancy_fee(100, 2.5, 6, 1.2)


if __name__ == "__main__":
    unittest.main()
