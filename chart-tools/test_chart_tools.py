#!/usr/bin/env python3
"""chart_tools 测试。运行：python -m unittest test_chart_tools -v"""

import os
import tempfile
import unittest

import chart_tools as ct

SALES = '月份,销售额,退款额\n1月,"¥12,000",300\n2月,15000,12.5%\n3月,9800,\n'
CAT = "品类,销量\n食品,120\n日用品,80\n食品,30\n电子,50\n"


class ParseTest(unittest.TestCase):
    def test_parse_number(self):
        self.assertEqual(ct.parse_number("¥1,200"), 1200.0)
        self.assertEqual(ct.parse_number("12.5%"), 0.125)
        self.assertEqual(ct.parse_number("(300)"), -300.0)
        self.assertEqual(ct.parse_number("1.2万"), 12000.0)
        self.assertIsNone(ct.parse_number(""))
        self.assertIsNone(ct.parse_number("abc"))

    def test_nice_ticks(self):
        ticks = ct.nice_ticks(0, 97)
        self.assertEqual(ticks[0], 0)
        self.assertGreaterEqual(ticks[-1], 97)
        self.assertTrue(all(b > a for a, b in zip(ticks, ticks[1:])))


class LoadTest(unittest.TestCase):
    def _write(self, d, name, text):
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def test_load_series(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, "s.csv", SALES)
            xs, series = ct.load_series(p, "月份", ["销售额", "退款额"])
            self.assertEqual(xs, ["1月", "2月", "3月"])
            self.assertEqual(series["销售额"], [12000.0, 15000.0, 9800.0])
            self.assertEqual(series["退款额"][1], 0.125)
            self.assertIsNone(series["退款额"][2])

    def test_load_series_missing_column(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, "s.csv", SALES)
            with self.assertRaises(ValueError):
                ct.load_series(p, "月份", ["利润"])

    def test_load_pie_aggregates(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, "c.csv", CAT)
            items = ct.load_pie(p, "品类", "销量")
            self.assertEqual(items[0], ("食品", 150.0))
            self.assertEqual(dict(items)["电子"], 50.0)

    def test_load_pie_negative(self):
        with tempfile.TemporaryDirectory() as d:
            p = self._write(d, "c.csv", "品类,销量\n食品,-5\n")
            with self.assertRaises(ValueError):
                ct.load_pie(p, "品类", "销量")


class SvgTest(unittest.TestCase):
    def test_svg_line(self):
        svg = ct.svg_line(["1月", "2月", "3月"],
                          {"销售额": [100.0, 150.0, 120.0]},
                          title="销售趋势", xlabel="月份", ylabel="元")
        self.assertIn("<polyline", svg)
        self.assertIn("销售趋势", svg)
        self.assertEqual(svg.count("<circle"), 3)

    def test_svg_bar(self):
        svg = ct.svg_bar(["A", "B"], {"值": [10.0, 20.0]})
        self.assertIn("<rect", svg)
        self.assertIn(">20<", svg)

    def test_svg_pie(self):
        svg = ct.svg_pie([("食品", 150.0), ("电子", 50.0)], title="占比")
        self.assertIn("<path", svg)
        self.assertIn("75.0%", svg)
        self.assertIn("占比", svg)

    def test_svg_escapes(self):
        svg = ct.svg_line(["<x>"], {"a&b": [1.0]})
        self.assertIn("&lt;x&gt;", svg)
        self.assertNotIn("<x>", svg)


@unittest.skipUnless(ct.has_matplotlib(), "未安装 matplotlib")
class MatplotlibTest(unittest.TestCase):
    def test_png_and_svg_output(self):
        with tempfile.TemporaryDirectory() as d:
            png = os.path.join(d, "c.png")
            ct.mpl_chart("bar", ["A", "B"], {"值": [3.0, 5.0]}, png,
                         title="测试")
            self.assertTrue(os.path.getsize(png) > 1000)
            svg = os.path.join(d, "c.svg")
            ct.mpl_chart("pie", None, [("甲", 3.0), ("乙", 1.0)], svg)
            self.assertTrue(os.path.getsize(svg) > 500)

    def test_cli_svg_engine(self):
        with tempfile.TemporaryDirectory() as d:
            csvp = os.path.join(d, "s.csv")
            with open(csvp, "w", encoding="utf-8") as f:
                f.write(SALES)
            out = os.path.join(d, "line.svg")
            rc = ct.main(["line", csvp, "--x", "月份", "--y", "销售额",
                          "--engine", "svg", "-o", out])
            self.assertEqual(rc, 0)
            with open(out, encoding="utf-8") as f:
                self.assertIn("<polyline", f.read())


if __name__ == "__main__":
    unittest.main()
