import unittest
from car_cost_tools import (
    fuel_cost_per_100km,
    ev_cost_per_100km,
    annual_running_cost,
    total_cost_per_km,
    depreciation,
    compare_fuel_vs_ev,
    maintenance_schedule,
    breakeven_km,
)


class TestCarCostTools(unittest.TestCase):
    def test_fuel(self):
        self.assertEqual(fuel_cost_per_100km(8, 7.5), 60.0)

    def test_ev(self):
        self.assertEqual(ev_cost_per_100km(15, 0.6), 9.0)

    def test_annual(self):
        self.assertEqual(annual_running_cost(15000, 60), 9000)

    def test_per_km(self):
        result = total_cost_per_km(15000, 9000, 4000, 1500, 2000)
        self.assertEqual(result["total_annual"], 16500)
        self.assertEqual(result["per_km"], 1.1)

    def test_depr(self):
        result = depreciation(150000, 5, 0.45)
        self.assertEqual(result["residual_value"], 67500)
        self.assertEqual(result["per_year"], 16500)

    def test_compare(self):
        result = compare_fuel_vs_ev(15000, 8, 7.5, 15, 0.6)
        self.assertEqual(result["fuel_annual"], 9000)
        self.assertEqual(result["ev_annual"], 1350)
        self.assertEqual(result["saving_ev"], 7650)

    def test_maint(self):
        result = maintenance_schedule(40000)
        self.assertEqual(result["minor_count"], 4)
        self.assertEqual(result["major_count"], 1)

    def test_breakeven(self):
        self.assertEqual(breakeven_km(20000, 0.5), 40000)

    def test_breakeven_none(self):
        self.assertIsNone(breakeven_km(20000, 0))

    def test_zero_km(self):
        result = total_cost_per_km(0, 0, 4000, 1500)
        self.assertIsNone(result["per_km"])

    def test_fuel_decimal(self):
        self.assertEqual(fuel_cost_per_100km(6.5, 7.8), 50.7)

    def test_ev_public_charge(self):
        self.assertEqual(ev_cost_per_100km(15, 1.5), 22.5)

    def test_annual_ev(self):
        self.assertEqual(annual_running_cost(20000, 9), 1800)


if __name__ == "__main__":
    unittest.main()
