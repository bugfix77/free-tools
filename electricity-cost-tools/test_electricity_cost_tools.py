import unittest

from electricity_cost_tools import (
    appliance_hourly_cost,
    appliance_monthly_cost,
    ev_charge_cost,
    ev_vs_fuel_per_100km,
    monthly_saving_from_efficiency,
    payback_months,
    peak_valley_saving,
    tiered_bill,
)

# Example ladder: first 240 kWh at 0.55, next to 400 at 0.60, above at 0.85
TIERS = [(240, 0.55), (400, 0.60), (None, 0.85)]


class TieredBillTest(unittest.TestCase):
    def test_within_first_tier(self):
        total, breakdown = tiered_bill(200, TIERS)
        self.assertAlmostEqual(total, 110.0)
        self.assertEqual(len(breakdown), 1)

    def test_across_all_tiers(self):
        total, breakdown = tiered_bill(500, TIERS)
        # 240*0.55 + 160*0.60 + 100*0.85 = 132 + 96 + 85
        self.assertAlmostEqual(total, 313.0)
        self.assertEqual([b[0] for b in breakdown], [240, 160, 100])

    def test_exact_tier_boundary(self):
        total, breakdown = tiered_bill(240, TIERS)
        self.assertAlmostEqual(total, 132.0)
        self.assertEqual(len(breakdown), 1)

    def test_zero_usage(self):
        total, breakdown = tiered_bill(0, TIERS)
        self.assertEqual(total, 0.0)
        self.assertEqual(breakdown, [])

    def test_uncovered_usage_raises(self):
        with self.assertRaises(ValueError):
            tiered_bill(500, [(240, 0.55)])

    def test_negative_usage_raises(self):
        with self.assertRaises(ValueError):
            tiered_bill(-1, TIERS)


class ApplianceTest(unittest.TestCase):
    def test_monthly_cost(self):
        kwh, cost = appliance_monthly_cost(1000, 2, 30, 0.6)
        self.assertAlmostEqual(kwh, 60.0)
        self.assertAlmostEqual(cost, 36.0)

    def test_hourly_cost(self):
        self.assertAlmostEqual(appliance_hourly_cost(1500, 0.6), 0.9)

    def test_efficiency_saving_and_payback(self):
        saving = monthly_saving_from_efficiency(100, 15, 5, 30, 0.6)
        # (100-15)/1000 * 5 * 30 * 0.6 = 7.65
        self.assertAlmostEqual(saving, 7.65)
        self.assertAlmostEqual(payback_months(76.5, saving), 10.0)

    def test_payback_never(self):
        self.assertIsNone(payback_months(100, 0))


class PeakValleyAndEvTest(unittest.TestCase):
    def test_peak_valley_saving(self):
        self.assertAlmostEqual(peak_valley_saving(100, 0.9, 0.3), 60.0)

    def test_ev_charge_cost(self):
        drawn, cost = ev_charge_cost(45, 0.5, 0.9)
        self.assertAlmostEqual(drawn, 50.0)
        self.assertAlmostEqual(cost, 25.0)

    def test_ev_vs_fuel(self):
        result = ev_vs_fuel_per_100km(15, 0.5, 8, 7.5, 0.9)
        self.assertAlmostEqual(result["ev_cost"], 15 / 0.9 * 0.5)
        self.assertAlmostEqual(result["fuel_cost"], 60.0)
        self.assertGreater(result["saving_per_100km"], 0)

    def test_bad_efficiency_raises(self):
        with self.assertRaises(ValueError):
            ev_charge_cost(10, 0.5, 0)


if __name__ == "__main__":
    unittest.main()
