import unittest
from price_tools import unit_price_per_500g, price_per_piece, discount_rate, effective_price, rank_offers, compare_csv

class TestPriceTools(unittest.TestCase):
    def test_per_500g_box(self):  # 250g box at 35.9 -> 71.8 per 500g
        self.assertEqual(unit_price_per_500g(35.9, 250, "g"), 71.8)
    def test_per_500g_kg(self):
        self.assertEqual(unit_price_per_500g(102.5, 1, "斤"), 102.5)
        self.assertEqual(unit_price_per_500g(205.0, 1, "kg"), 102.5)
    def test_bad_unit(self):
        with self.assertRaises(ValueError):
            unit_price_per_500g(10, 1, "parsec")
    def test_bad_qty(self):
        with self.assertRaises(ValueError):
            unit_price_per_500g(10, 0, "g")
    def test_per_piece(self):
        self.assertEqual(price_per_piece(198, 4), 49.5)
    def test_discount_rate(self):  # 222.5 -> 102.5 is about 53.9% off
        self.assertAlmostEqual(discount_rate(222.5, 102.5), 0.5393, places=3)
    def test_effective_price_coupon(self):
        self.assertEqual(effective_price(300, 299, 50), 250.0)
        self.assertEqual(effective_price(200, 299, 50), 200.0)
    def test_rank_offers(self):
        ranked = rank_offers([
            {"name": "A", "price": 35.9, "qty": 250, "unit": "g"},
            {"name": "B", "price": 68, "qty": 1, "unit": "斤"},
        ])
        self.assertEqual(ranked[0]["name"], "B")
        self.assertEqual(ranked[0]["rank"], 1)
    def test_compare_csv(self):
        md = compare_csv("name,price,qty,unit\nA,35.9,250,g\nB,68,1,斤\n")
        self.assertIn("Best unit price: **B**", md)

if __name__ == "__main__":
    unittest.main()
