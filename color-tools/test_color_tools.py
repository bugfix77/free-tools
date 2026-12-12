import unittest

from color_tools import (
    contrast_ratio,
    hex_to_rgb,
    hsl_to_rgb,
    palette,
    parse_color,
    rgb_to_hex,
    rgb_to_hsl,
    wcag_levels,
)


class TestColorTools(unittest.TestCase):
    def test_hex_to_rgb(self):
        self.assertEqual(hex_to_rgb("#2A7FFF"), (42, 127, 255))
        self.assertEqual(hex_to_rgb("fff"), (255, 255, 255))

    def test_rgb_to_hex(self):
        self.assertEqual(rgb_to_hex((42, 127, 255)), "#2A7FFF")

    def test_rgb_hsl_roundtrip(self):
        for rgb in [(255, 0, 0), (42, 127, 255), (18, 52, 86), (200, 180, 20)]:
            back = hsl_to_rgb(rgb_to_hsl(rgb))
            for a, b in zip(rgb, back):
                self.assertLessEqual(abs(a - b), 3, f"{rgb} -> {back}")

    def test_pure_red_hsl(self):
        self.assertEqual(rgb_to_hsl((255, 0, 0)), (0, 100, 50))

    def test_parse_color_forms(self):
        self.assertEqual(parse_color("rgb(42, 127, 255)"), (42, 127, 255))
        self.assertEqual(parse_color("hsl(0, 100%, 50%)"), (255, 0, 0))
        self.assertEqual(parse_color("#FF0000"), (255, 0, 0))

    def test_parse_invalid(self):
        with self.assertRaises(ValueError):
            parse_color("#12")
        with self.assertRaises(ValueError):
            parse_color("not-a-color")

    def test_palette_complementary(self):
        colors = palette((255, 0, 0), "complementary")
        self.assertEqual(len(colors), 2)
        # 红的互补是青
        self.assertEqual(colors[1][1], (0, 255, 255))

    def test_palette_triadic(self):
        colors = palette((255, 0, 0), "triadic")
        hexes = [rgb_to_hex(c) for _, c in colors]
        self.assertEqual(hexes, ["#FF0000", "#00FF00", "#0000FF"])

    def test_palette_analogous(self):
        colors = palette(parse_color("#2A7FFF"), "analogous")
        self.assertEqual(len(colors), 3)
        self.assertEqual(colors[1][1], (42, 127, 255))

    def test_contrast_black_white(self):
        ratio = contrast_ratio((0, 0, 0), (255, 255, 255))
        self.assertAlmostEqual(ratio, 21.0, places=1)

    def test_contrast_same_color(self):
        self.assertAlmostEqual(contrast_ratio((10, 20, 30), (10, 20, 30)), 1.0, places=5)

    def test_wcag_levels(self):
        levels = wcag_levels(21.0)
        self.assertTrue(all(levels.values()))
        low = wcag_levels(2.0)
        self.assertFalse(any(low.values()))


if __name__ == "__main__":
    unittest.main()
