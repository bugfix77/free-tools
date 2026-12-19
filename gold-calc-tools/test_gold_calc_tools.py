import unittest

from gold_calc_tools import (
    breakeven_rise_pct,
    buy_sell_spread_cost,
    cny_gram_to_usd_oz,
    gold_value,
    gram_to_ounce,
    holding_gain,
    jewelry_premium_pct,
    monthly_gold_plan,
    ounce_to_gram,
    price_change_pct,
    pure_gold_equivalent,
    recycle_value,
    usd_oz_to_cny_gram,
)


class TestGoldCalcTools(unittest.TestCase):
    def test_ounce_gram_roundtrip(self):
        self.assertAlmostEqual(ounce_to_gram(1), 31.1035, places=3)
        self.assertAlmostEqual(gram_to_ounce(31.1034768), 1.0, places=5)

    def test_usd_oz_to_cny_gram(self):
        # 2600 USD/oz at 7.20 CNY/USD -> 601.86 CNY/g
        self.assertEqual(usd_oz_to_cny_gram(2600, 7.20), 601.86)

    def test_cny_gram_back_to_usd_oz(self):
        self.assertAlmostEqual(cny_gram_to_usd_oz(601.86, 7.20), 2600, delta=1)

    def test_gold_value(self):
        self.assertEqual(gold_value(10, 600), 6000.0)

    def test_buy_sell_spread_cost(self):
        spread, total = buy_sell_spread_cost(20, 615, 590)
        self.assertEqual(spread, 25.0)
        self.assertEqual(total, 500.0)

    def test_breakeven_rise_pct(self):
        # 5% recycling discount needs a 5.2632% spot rise to break even
        self.assertEqual(breakeven_rise_pct(600, 5), 5.2632)

    def test_jewelry_premium_pct(self):
        self.assertEqual(jewelry_premium_pct(750, 600), 25.0)

    def test_pure_gold_equivalent_18k(self):
        self.assertEqual(pure_gold_equivalent(24, 18), 18.0)

    def test_recycle_value(self):
        # 10g 18K -> 7.5g pure, spot 600, 3% discount -> 4365
        self.assertEqual(recycle_value(10, 18, 600, 3), 4365.0)

    def test_monthly_gold_plan(self):
        grams, avg_cost, spent = monthly_gold_plan(1000, [500, 1000])
        self.assertEqual(grams, 3.0)
        self.assertEqual(spent, 2000.0)
        self.assertAlmostEqual(avg_cost, 666.67, places=2)

    def test_price_change_pct(self):
        self.assertEqual(price_change_pct(600, 630), 5.0)
        self.assertEqual(price_change_pct(600, 570), -5.0)

    def test_holding_gain(self):
        gain, pct = holding_gain(10, 600, 660)
        self.assertEqual(gain, 600.0)
        self.assertEqual(pct, 10.0)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            usd_oz_to_cny_gram(0, 7.2)
        with self.assertRaises(ValueError):
            pure_gold_equivalent(10, 25)
        with self.assertRaises(ValueError):
            monthly_gold_plan(1000, [])
        with self.assertRaises(ValueError):
            breakeven_rise_pct(600, 100)


if __name__ == "__main__":
    unittest.main()
