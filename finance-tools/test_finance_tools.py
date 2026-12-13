import os
import sys
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finance_tools as ft

HERE = os.path.dirname(os.path.abspath(__file__))


class TestParse(unittest.TestCase):
    def test_amount_formats(self):
        self.assertEqual(ft.parse_amount("¥1,200.50"), Decimal("1200.50"))
        self.assertEqual(ft.parse_amount("(300)"), Decimal("-300"))
        self.assertEqual(ft.parse_amount("-45.5"), Decimal("-45.5"))
        self.assertEqual(ft.parse_amount("12.5元"), Decimal("12.5"))
        self.assertIsNone(ft.parse_amount("abc"))

    def test_dates(self):
        self.assertEqual(str(ft.parse_date("2026-12-13")), "2026-12-13")
        self.assertEqual(str(ft.parse_date("2026/12/3")), "2026-12-03")
        self.assertIsNone(ft.parse_date("昨天"))


class TestLedger(unittest.TestCase):
    def setUp(self):
        self.records, self.problems = ft.load_ledger(
            os.path.join(HERE, "sample_ledger.csv"))

    def test_load(self):
        self.assertEqual(len(self.records), 12)
        self.assertEqual(self.problems, [])

    def test_summary(self):
        by_month, by_cat = ft.summarize(self.records)
        self.assertEqual(by_month["2026-12"]["income"], Decimal("13300"))
        # 12月餐饮：58+86+210=354
        self.assertEqual(by_cat["餐饮"]["expense"], Decimal("66.50") + 128 + 58 + 86 + 210)

    def test_expense_type_sign(self):
        rec = [r for r in self.records if r["category"] == "交通"]
        self.assertTrue(all(r["amount"] < 0 for r in rec))


class TestBudget(unittest.TestCase):
    def test_over_budget_exit_1(self):
        rc = ft.main(["budget", os.path.join(HERE, "sample_ledger.csv"),
                      os.path.join(HERE, "sample_budget.csv"), "--month", "2026-12"])
        self.assertEqual(rc, 1)  # 餐饮354>300、办公499>400 超支


class TestAmountCn(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(ft.amount_to_cn("1234.56"), "壹仟贰佰叁拾肆元伍角陆分")
        self.assertEqual(ft.amount_to_cn("100"), "壹佰元整")
        self.assertEqual(ft.amount_to_cn("0.05"), "零元伍分")
        self.assertEqual(ft.amount_to_cn("10.10"), "壹拾元壹角")
        self.assertEqual(ft.amount_to_cn("10001"), "壹万零壹元整")
        self.assertEqual(ft.amount_to_cn("100000000"), "壹亿元整")
        self.assertEqual(ft.amount_to_cn("1010000"), "壹佰零壹万元整")

    def test_roundtrip(self):
        for v in ["0", "0.01", "9.99", "123456.78", "1000000", "20261213.13"]:
            cn = ft.amount_to_cn(v)
            self.assertEqual(ft.cn_to_amount(cn), Decimal(v), cn)

    def test_check_cli(self):
        self.assertEqual(ft.main(["amount-check", "1234.56",
                                  "壹仟贰佰叁拾肆元伍角陆分"]), 0)
        self.assertEqual(ft.main(["amount-check", "1234.56",
                                  "壹仟贰佰叁拾肆元伍角柒分"]), 1)


if __name__ == "__main__":
    unittest.main()
