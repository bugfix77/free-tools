import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from stock_tools import (append_movement, build_report, compute_stock,
                         load_initial, load_ledger, low_stock)

LEDGER = """日期,SKU,名称,类型,数量,单价,备注
2026-12-01,A001,打印纸,入库,100,25.5,采购
2026-12-02,A001,打印纸,出库,30,,销售
2026-12-03,A001,打印纸,出库,80,,超卖演示
2026-12-01,B002,墨盒,入库,20,120,
2026-12-04,B002,墨盒,盘点,18,,实盘少2
2026-12-05,C003,坏行,乱填,5,,
"""

INITIAL = """SKU,名称,期初库存,安全库存,单价
A001,打印纸,10,15,25.5
B002,墨盒,0,5,120
"""


class TestStockTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = Path(self.tmp.name) / "ledger.csv"
        self.ledger.write_text(LEDGER, encoding="utf-8")
        self.initial = Path(self.tmp.name) / "initial.csv"
        self.initial.write_text(INITIAL, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_load_errors(self):
        moves, errors = load_ledger(self.ledger)
        self.assertEqual(len(moves), 5)
        self.assertEqual(len(errors), 1)
        self.assertIn("第7行", errors[0])

    def test_balance_with_initial_and_count(self):
        moves, _ = load_ledger(self.ledger)
        stock = compute_stock(moves, load_initial(self.initial))
        # A001: 10+100-30-80=0；B002: 20 -> 盘点18
        self.assertEqual(stock["A001"]["balance"], Decimal(0))
        self.assertEqual(stock["B002"]["balance"], Decimal(18))
        self.assertEqual(stock["B002"]["out_total"], Decimal(2))  # 盘点差额计出库
        self.assertEqual(stock["A001"]["value"], Decimal(0))

    def test_negative_flag(self):
        moves, _ = load_ledger(self.ledger)
        stock = compute_stock(moves)  # 无期初：A001 100-30-80=-10
        self.assertEqual(stock["A001"]["balance"], Decimal(-10))
        self.assertTrue(stock["A001"]["negative"])

    def test_low_stock(self):
        moves, _ = load_ledger(self.ledger)
        stock = compute_stock(moves, load_initial(self.initial))
        lows = low_stock(stock)
        skus = [e["sku"] for e, _ in lows]
        self.assertIn("A001", skus)       # 0 <= 安全库存15
        self.assertNotIn("B002", skus)    # 18 > 5

    def test_report(self):
        moves, errors = load_ledger(self.ledger)
        stock = compute_stock(moves, load_initial(self.initial))
        report = build_report(stock, moves, errors)
        self.assertIn("库存报表", report)
        self.assertIn("低库存预警", report)
        self.assertIn("台账问题行", report)

    def test_append_creates_file(self):
        p = Path(self.tmp.name) / "new.csv"
        append_movement(p, "2026-12-13", "X001", "胶带", "入库", "12", "3.5")
        moves, errors = load_ledger(p)
        self.assertEqual(errors, [])
        self.assertEqual(moves[0]["qty"], Decimal(12))


if __name__ == "__main__":
    unittest.main()
