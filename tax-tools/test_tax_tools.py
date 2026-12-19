import unittest
from tax_tools import (salary_tax, bonus_tax_compare, special_deductions_monthly,
                       pension_saving, BRACKETS)

class TestSalaryTax(unittest.TestCase):
    def test_bracket_10(self):
        # 应纳税所得 240000-60000-30000-36000=114000 → 10%档: 114000*10%-2520=8880
        r = salary_tax(240000, 30000, 36000)
        self.assertEqual(r["taxable_income"], 114000.0)
        self.assertEqual(r["rate"], 0.10)
        self.assertEqual(r["tax"], 8880.0)
    def test_bracket_3(self):
        r = salary_tax(90000)  # 30000 → 3% → 900
        self.assertEqual(r["tax"], 900.0)
    def test_zero_tax(self):
        r = salary_tax(50000)
        self.assertEqual(r["taxable_income"], 0.0)
        self.assertEqual(r["tax"], 0.0)
    def test_bracket_20(self):
        r = salary_tax(360000)  # 300000 → 20%: 60000-16920=43080
        self.assertEqual(r["rate"], 0.20)
        self.assertEqual(r["tax"], 43080.0)
    def test_negative(self):
        with self.assertRaises(ValueError):
            salary_tax(-1)

class TestBonus(unittest.TestCase):
    def test_separate_better(self):
        # 奖金50000/12=4166.67→10%档速算210: 5000-210=4790; 并入后应纳税164000→20%档:32800-16920=15880
        r = bonus_tax_compare(240000, 50000, 30000, 36000)
        self.assertEqual(r["separate_bonus_tax"], 4790.0)
        self.assertEqual(r["separate_total_tax"], 13670.0)  # 8880+4790
        self.assertEqual(r["merged_total_tax"], 15880.0)
        self.assertEqual(r["better"], "separate")
        self.assertEqual(r["saving"], 2210.0)
    def test_small_bonus(self):
        r = bonus_tax_compare(100000, 12000)  # 12000/12=1000→3%: 360
        self.assertEqual(r["separate_bonus_tax"], 360.0)

class TestSpecial(unittest.TestCase):
    def test_combo(self):
        r = special_deductions_monthly(children=1, elderly_parents=True, mortgage=True)
        self.assertEqual(r["monthly_total"], 6000.0)  # 2000+3000+1000
        self.assertEqual(r["annual_total"], 72000.0)
    def test_split_and_rent(self):
        r = special_deductions_monthly(children=2, children_split_half=True,
                                       elderly_parents=True, only_child=False, rent_tier=1)
        self.assertEqual(r["items"]["children_education"], 2000.0)
        self.assertEqual(r["items"]["elderly_support"], 1500.0)
        self.assertEqual(r["items"]["rent"], 1500.0)
        self.assertEqual(r["monthly_total"], 5000.0)
    def test_illness_cap(self):
        r = special_deductions_monthly(serious_illness_annual=120000)
        self.assertEqual(r["items"]["serious_illness_monthly_avg"], round(80000/12, 2))
    def test_bad_tier(self):
        with self.assertRaises(ValueError):
            special_deductions_monthly(rent_tier=9)

class TestPensionSaving(unittest.TestCase):
    def test_20pct(self):
        r = pension_saving(12000, 0.20)
        self.assertEqual(r["saved_now"], 2400.0)
        self.assertEqual(r["tax_on_withdrawal"], 360.0)
        self.assertEqual(r["net_saving"], 2040.0)
    def test_over_cap(self):
        r = pension_saving(20000, 0.10)
        self.assertEqual(r["deductible"], 12000.0)
        self.assertEqual(r["saved_now"], 1200.0)
        self.assertEqual(r["tax_on_withdrawal"], 600.0)
    def test_35pct(self):
        r = pension_saving(12000, 0.35)
        self.assertEqual(r["net_saving"], 3840.0)

if __name__ == "__main__":
    unittest.main()
