import unittest

from unit_converter import (
    RATES_TO_CNY,
    convert,
    convert_lines,
    format_number,
    normalize_unit,
    parse_quantity,
)


class TestUnitConverter(unittest.TestCase):
    def test_length(self):
        self.assertEqual(convert(5, "km", "m"), 5000)
        self.assertAlmostEqual(convert(1, "mile", "km"), 1.609344)
        self.assertEqual(convert(2, "公里", "米"), 2000)
        self.assertAlmostEqual(convert(1, "里", "m"), 500)

    def test_weight_chinese_units(self):
        self.assertEqual(convert(1, "kg", "斤"), 2)
        self.assertEqual(convert(3, "斤", "kg"), 1.5)
        self.assertEqual(convert(1, "斤", "两"), 10)
        self.assertAlmostEqual(convert(1, "lb", "g"), 453.59237)

    def test_temperature(self):
        self.assertEqual(convert(100, "C", "F"), 212)
        self.assertEqual(convert(32, "F", "C"), 0)
        self.assertEqual(convert(0, "C", "K"), 273.15)
        self.assertAlmostEqual(convert(72, "华氏度", "摄氏度"), 22.2222, places=3)

    def test_area_mu(self):
        self.assertAlmostEqual(convert(1, "亩", "m2"), 666.6667, places=3)
        self.assertAlmostEqual(convert(1, "hectare", "亩"), 15)

    def test_data_decimal_vs_binary(self):
        self.assertEqual(convert(1, "GB", "MB"), 1000)
        self.assertEqual(convert(1, "GiB", "MiB"), 1024)
        self.assertAlmostEqual(convert(1, "GB", "MiB"), 953.674, places=2)

    def test_currency_static_rates(self):
        self.assertAlmostEqual(convert(100, "USD", "CNY"), 100 * RATES_TO_CNY["USD"])
        self.assertAlmostEqual(convert(100, "美元", "人民币"), 100 * RATES_TO_CNY["USD"])
        # 往返换算应回到原值
        self.assertAlmostEqual(convert(convert(50, "EUR", "JPY"), "JPY", "EUR"), 50)

    def test_cross_category_rejected(self):
        with self.assertRaises(ValueError):
            convert(1, "m", "kg")
        with self.assertRaises(ValueError):
            convert(1, "C", "m")

    def test_unknown_unit(self):
        with self.assertRaises(ValueError):
            normalize_unit("光年x")
        with self.assertRaises(ValueError):
            convert(1, "m", "不存在")

    def test_parse_quantity(self):
        self.assertEqual(parse_quantity("5km"), (5.0, "km"))
        self.assertEqual(parse_quantity("3.5 公斤"), (3.5, "kg"))
        self.assertEqual(parse_quantity("100美元"), (100.0, "usd"))
        with self.assertRaises(ValueError):
            parse_quantity("没有数字")

    def test_convert_lines_batch(self):
        lines = ["5 km m", "3斤 kg", "# 注释行", "1 m kg", "坏行"]
        results, errors = convert_lines(lines)
        self.assertEqual(results, ["5 km = 5000 m", "3 jin = 1.5 kg"])
        self.assertEqual(len(errors), 2)
        self.assertEqual(errors[0][0], 4)

    def test_convert_line_arrow(self):
        results, errors = convert_lines(["2.5km -> 米"])
        self.assertEqual(errors, [])
        self.assertEqual(results, ["2.5 km = 2500 m"])

    def test_format_number(self):
        self.assertEqual(format_number(5000.0), "5000")
        self.assertEqual(format_number(1.5), "1.5")
        self.assertEqual(format_number(0), "0")
        self.assertEqual(format_number(22.2222222), "22.222222")


if __name__ == "__main__":
    unittest.main()
