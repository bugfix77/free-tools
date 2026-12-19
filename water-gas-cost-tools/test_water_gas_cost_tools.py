import unittest

from water_gas_cost_tools import (
    tiered_bill,
    water_bill,
    gas_bill,
    leak_cost,
    heating_cost,
    heating_per_day,
    boiler_gas_cost,
    shower_cost,
    compare_tiers,
)

WATER = [(20, 2.8), (30, 4.2), (None, 5.6)]
GAS = [(100, 2.6), (None, 3.1)]


class TestTieredBill(unittest.TestCase):
    def test_first_tier_only(self):
        self.assertEqual(tiered_bill(10, WATER)["total"], 28.0)

    def test_spans_two_tiers(self):
        # 20*2.8 + 5*4.2 = 56 + 21 = 77
        self.assertEqual(tiered_bill(25, WATER)["total"], 77.0)

    def test_spans_all_tiers(self):
        # 20*2.8 + 10*4.2 + 5*5.6 = 56 + 42 + 28 = 126
        self.assertEqual(tiered_bill(35, WATER)["total"], 126.0)

    def test_breakdown_quantities_sum_to_amount(self):
        r = tiered_bill(35, WATER)
        self.assertEqual(sum(q for _, q, _, _ in r["breakdown"]), 35)

    def test_zero_amount(self):
        self.assertEqual(tiered_bill(0, WATER)["total"], 0.0)

    def test_negative_amount_rejected(self):
        with self.assertRaises(ValueError):
            tiered_bill(-1, WATER)

    def test_closed_last_tier_rejected(self):
        with self.assertRaises(ValueError):
            tiered_bill(5, [(10, 1.0)])

    def test_non_increasing_limits_rejected(self):
        with self.assertRaises(ValueError):
            tiered_bill(5, [(10, 1.0), (10, 2.0), (None, 3.0)])


class TestWaterBill(unittest.TestCase):
    def test_includes_sewage(self):
        r = water_bill(25, WATER, sewage_per_ton=1.2)
        self.assertEqual(r["water"], 77.0)
        self.assertEqual(r["sewage"], 30.0)
        self.assertEqual(r["total"], 107.0)

    def test_includes_resource_fee(self):
        r = water_bill(10, WATER, resource_per_ton=0.5)
        self.assertEqual(r["total"], 33.0)


class TestGasBill(unittest.TestCase):
    def test_ladder(self):
        # 100*2.6 + 20*3.1 = 260 + 62 = 322
        self.assertEqual(gas_bill(120, GAS)["total"], 322.0)


class TestLeakCost(unittest.TestCase):
    def test_one_drip_per_second(self):
        # 60/min * 0.25ml * 43200 min = 648,000 ml = 0.648 t
        r = leak_cost(60, 4.0)
        self.assertEqual(r["tons"], 0.648)
        self.assertEqual(r["cost"], 2.59)

    def test_no_leak_no_cost(self):
        self.assertEqual(leak_cost(0, 4.0)["cost"], 0.0)


class TestHeating(unittest.TestCase):
    def test_season_cost(self):
        self.assertEqual(heating_cost(100, 5.5, 4), 2200.0)

    def test_per_day(self):
        self.assertEqual(heating_per_day(100, 5.5, 30), 18.33)

    def test_invalid_area(self):
        with self.assertRaises(ValueError):
            heating_cost(0, 5.5, 4)


class TestBoiler(unittest.TestCase):
    def test_estimate(self):
        # 100m2*60W*12h*30d = 2160 kWh; gas=2160/(10*0.9)=240 m3; *2.8=672
        r = boiler_gas_cost(100, 60, 12, 30, 2.8)
        self.assertEqual(r["kwh_thermal"], 2160.0)
        self.assertEqual(r["gas_m3"], 240.0)
        self.assertEqual(r["cost"], 672.0)


class TestShower(unittest.TestCase):
    def test_shower(self):
        r = shower_cost(60, 10, 40, 4.0, 2.8)
        # water 0.06t*4=0.24; kwh=60*30*0.001163=2.0934; m3=2.0934/8.5=0.2463
        self.assertEqual(r["water_cost"], 0.24)
        self.assertAlmostEqual(r["gas_m3"], 0.2463, places=3)
        self.assertAlmostEqual(r["total"], 0.93, places=2)

    def test_hot_not_above_cold_rejected(self):
        with self.assertRaises(ValueError):
            shower_cost(60, 40, 40, 4.0, 2.8)


class TestCompare(unittest.TestCase):
    def test_saving(self):
        r = compare_tiers(120, GAS, [(None, 2.6)])
        self.assertEqual(r["a"], 322.0)
        self.assertEqual(r["b"], 312.0)
        self.assertEqual(r["saving_b_vs_a"], 10.0)


if __name__ == "__main__":
    unittest.main()
