import unittest

from phone_plan_tools import (
    monthly_cost, annual_cost, unused_data_waste, compare_plans,
    family_plan_split, bundle_saving, switch_saving,
)


class TestMonthlyCost(unittest.TestCase):
    def test_within_allowance(self):
        r = monthly_cost(99, 30, 25, 5)
        self.assertEqual(r["total"], 99)
        self.assertEqual(r["over_gb"], 0)

    def test_overage(self):
        r = monthly_cost(99, 30, 38, 5)
        self.assertEqual(r["over_gb"], 8)
        self.assertEqual(r["overage_fee"], 40)
        self.assertEqual(r["total"], 139)

    def test_exact_allowance(self):
        self.assertEqual(monthly_cost(59, 20, 20, 3)["total"], 59)

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            monthly_cost(-1, 30, 10)


class TestAnnualAndWaste(unittest.TestCase):
    def test_annual(self):
        self.assertEqual(annual_cost(139), 1668)

    def test_annual_months(self):
        self.assertEqual(annual_cost(100, 6), 600)

    def test_waste(self):
        r = unused_data_waste(99, 30, 15)
        self.assertEqual(r["unused_gb"], 15)
        self.assertEqual(r["wasted_value"], 49.5)
        self.assertEqual(r["usage_pct"], 50.0)

    def test_no_waste_when_over(self):
        r = unused_data_waste(99, 30, 40)
        self.assertEqual(r["unused_gb"], 0)
        self.assertEqual(r["usage_pct"], 100.0)


class TestCompare(unittest.TestCase):
    def test_ranking_at_usage(self):
        r = compare_plans({"A套餐": (99, 30, 5), "B套餐": (59, 20, 3),
                           "C套餐": (129, 60, 5)}, used_gb=38)
        self.assertEqual(r["cheapest"], "B套餐")  # 59+18*3=113
        self.assertEqual(r["ranked"][0]["monthly_total"], 113)
        self.assertEqual(r["monthly_gap"], 26)  # 139-113
        self.assertEqual(r["annual_gap"], 312)

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            compare_plans({}, 10)


class TestFamilyBundleSwitch(unittest.TestCase):
    def test_family_split(self):
        r = family_plan_split(199, 4)
        self.assertEqual(r["per_person_monthly"], 49.75)
        self.assertEqual(r["per_person_annual"], 597.0)

    def test_bundle_saving(self):
        r = bundle_saving(99, 80, 149)
        self.assertEqual(r["separate_total"], 179)
        self.assertEqual(r["monthly_saving"], 30)
        self.assertEqual(r["annual_saving"], 360)

    def test_switch_saving_break_even(self):
        r = switch_saving(139, 99, switch_cost=200)
        self.assertEqual(r["monthly_saving"], 40)
        self.assertEqual(r["annual_saving"], 480)
        self.assertEqual(r["break_even_months"], 5.0)

    def test_switch_no_saving(self):
        r = switch_saving(99, 129, switch_cost=100)
        self.assertEqual(r["monthly_saving"], -30)
        self.assertIsNone(r["break_even_months"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
