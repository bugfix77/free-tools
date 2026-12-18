import unittest

from fuel_cost_tools import (
    adjustment_per_litre,
    adjustment_saving,
    detour_break_even,
    monthly_fuel_cost,
    tank_cost,
    wait_or_fill_now,
)


class TestAdjustmentPerLitre(unittest.TestCase):
    def test_gasoline_cut_330(self):
        # 330 yuan/tonne cut / 1355 L per tonne = 0.244 yuan/L
        self.assertEqual(adjustment_per_litre(-330), -0.244)

    def test_diesel(self):
        self.assertEqual(adjustment_per_litre(119, "diesel"), 0.1)

    def test_bad_fuel(self):
        with self.assertRaises(ValueError):
            adjustment_per_litre(100, "kerosene")


class TestTankCost(unittest.TestCase):
    def test_fill(self):
        self.assertEqual(tank_cost(50, 7.50), 375.0)

    def test_negative(self):
        with self.assertRaises(ValueError):
            tank_cost(-1, 7.5)


class TestAdjustmentSaving(unittest.TestCase):
    def test_cut_saves(self):
        r = adjustment_saving(50, -330)
        self.assertEqual(r["per_litre_change"], -0.244)
        self.assertEqual(r["saving"], 12.18)

    def test_hike_costs(self):
        r = adjustment_saving(50, 135.5)
        self.assertEqual(r["saving"], -5.0)


class TestMonthlyFuelCost(unittest.TestCase):
    def test_month(self):
        r = monthly_fuel_cost(1200, 8.0, 7.5)
        self.assertEqual(r["litres"], 96.0)
        self.assertEqual(r["cost"], 720.0)


class TestDetourBreakEven(unittest.TestCase):
    def test_detour(self):
        # save 50L * 0.30 = 15 yuan; burn cost 8/100*7.2 = 0.576/km -> 26.0 km
        r = detour_break_even(50, 0.30, 8.0, 7.2)
        self.assertEqual(r["saving_yuan"], 15.0)
        self.assertEqual(r["max_detour_km"], 26.0)

    def test_bad_consumption(self):
        with self.assertRaises(ValueError):
            detour_break_even(50, 0.3, 0, 7.2)


class TestWaitOrFillNow(unittest.TestCase):
    def test_wait_for_cut(self):
        r = wait_or_fill_now(50, 7.50, -330)
        self.assertEqual(r["price_after"], 7.256)
        self.assertEqual(r["cost_now"], 375.0)
        self.assertEqual(r["saving_by_waiting"], 12.2)


if __name__ == "__main__":
    unittest.main()
