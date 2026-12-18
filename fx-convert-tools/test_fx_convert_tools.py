import unittest

from fx_convert_tools import (
    convert,
    convert_100_unit,
    effective_rate,
    reverse_convert,
    split_batches,
    spread_cost,
    swing,
)


class TestFxConvertTools(unittest.TestCase):
    def test_convert_parity(self):
        self.assertEqual(convert(10000, 6.7060), 67060.00)

    def test_convert_bank_sell(self):
        self.assertEqual(convert(10000, 6.7256), 67256.00)

    def test_spread_cost(self):
        self.assertEqual(spread_cost(10000, 6.7060, 6.7256), 196.00)

    def test_swing_one_pct(self):
        self.assertEqual(swing(10000, 6.7060), 670.60)

    def test_swing_custom_pct(self):
        self.assertEqual(swing(10000, 6.7060, 0.5), 335.30)

    def test_convert_100_unit_jpy(self):
        self.assertEqual(convert_100_unit(100000, 4.1495), 4149.50)

    def test_convert_100_unit_small(self):
        self.assertEqual(convert_100_unit(10000, 4.1495), 414.95)

    def test_split_batches_even(self):
        self.assertEqual(split_batches(9000, 3), [3000.00, 3000.00, 3000.00])

    def test_split_batches_remainder(self):
        parts = split_batches(10000, 3)
        self.assertEqual(round(sum(parts), 2), 10000.00)
        self.assertEqual(parts[-1], 3333.34)

    def test_reverse_convert(self):
        self.assertEqual(reverse_convert(67060, 6.7060), 10000.00)

    def test_effective_rate(self):
        self.assertEqual(effective_rate(67256, 10000), 6.7256)

    def test_convert_rejects_bad_rate(self):
        with self.assertRaises(ValueError):
            convert(100, 0)

    def test_split_rejects_zero_batches(self):
        with self.assertRaises(ValueError):
            split_batches(100, 0)


if __name__ == "__main__":
    unittest.main()
