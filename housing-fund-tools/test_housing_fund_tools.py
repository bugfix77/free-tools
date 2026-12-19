"""housing-fund-tools 单元测试（标准库 unittest，离线可跑）。"""
import unittest

from housing_fund_tools import (
    accumulate,
    combined_loan_saving,
    loan_limit,
    monthly_contribution,
)


class TestMonthlyContribution(unittest.TestCase):
    def test_basic(self):
        # 工资10000，各12% → 个人1200、单位1200、月进账2400、年28800
        r = monthly_contribution(10000)
        self.assertEqual(r["contribution_base"], 10000.0)
        self.assertEqual(r["employee_monthly"], 1200.0)
        self.assertEqual(r["employer_monthly"], 1200.0)
        self.assertEqual(r["monthly_total"], 2400.0)
        self.assertEqual(r["annual_total"], 28800.0)

    def test_base_cap(self):
        # 工资30000，基数上限20000 → 按20000缴
        r = monthly_contribution(30000, base_cap=20000)
        self.assertEqual(r["contribution_base"], 20000.0)
        self.assertEqual(r["monthly_total"], 4800.0)

    def test_base_floor(self):
        # 工资2000，基数下限3000 → 按3000缴
        r = monthly_contribution(2000, base_floor=3000)
        self.assertEqual(r["contribution_base"], 3000.0)
        self.assertEqual(r["monthly_total"], 720.0)

    def test_bad_rate_rejected(self):
        with self.assertRaises(ValueError):
            monthly_contribution(10000, employee_rate=1.5)


class TestAccumulate(unittest.TestCase):
    def test_no_interest(self):
        # 月缴2400、12个月、无利息 → 28800
        r = accumulate(2400, 12, annual_rate=0.0)
        self.assertEqual(r["final_balance"], 28800.0)
        self.assertEqual(r["total_interest"], 0.0)

    def test_with_interest_and_balance(self):
        # 现有余额10000，月缴1000，12个月，年利率1.5% → 余额>22000且利息>0
        r = accumulate(1000, 12, current_balance=10000)
        self.assertEqual(r["total_contributed"], 12000.0)
        self.assertGreater(r["final_balance"], 22000.0)
        self.assertGreater(r["total_interest"], 0.0)
        # 期末 = 本金10000 + 缴存12000 + 利息
        self.assertAlmostEqual(
            r["final_balance"], 10000 + 12000 + r["total_interest"], places=2
        )

    def test_zero_months(self):
        r = accumulate(2400, 0, current_balance=5000)
        self.assertEqual(r["final_balance"], 5000.0)


class TestLoanLimit(unittest.TestCase):
    def test_by_balance(self):
        # 余额20000×15=300000，未超上限60万
        r = loan_limit(20000)
        self.assertEqual(r["limit_by_balance"], 300000.0)
        self.assertIsNone(r["limit_by_income"])
        self.assertEqual(r["loan_limit"], 300000.0)

    def test_cap(self):
        # 余额100000×15=150万 → 封顶60万
        r = loan_limit(100000)
        self.assertEqual(r["loan_limit"], 600000.0)

    def test_income_limits_lower(self):
        # 余额够大但月入4000、月供上限50%=2000，30年2.85%反推本金约48万<60万
        r = loan_limit(100000, monthly_income=4000)
        self.assertIsNotNone(r["limit_by_income"])
        self.assertLess(r["limit_by_income"], 600000.0)
        self.assertEqual(r["loan_limit"], r["limit_by_income"])

    def test_bad_years_rejected(self):
        with self.assertRaises(ValueError):
            loan_limit(20000, years=0)


class TestCombinedLoanSaving(unittest.TestCase):
    def test_saving_positive(self):
        # 总贷100万，公积金60万@2.85%+商贷40万@3.1%，30年 → 省息为正
        r = combined_loan_saving(1000000, 600000)
        self.assertGreater(r["interest_saved"], 0.0)
        self.assertGreater(r["monthly_saved"], 0.0)
        self.assertLess(r["combined_interest"], r["pure_commercial_interest"])

    def test_all_fund(self):
        # 全部公积金贷：组合利息=公积金利息，省息=纯商贷利息−公积金利息
        r = combined_loan_saving(600000, 600000)
        self.assertGreater(r["interest_saved"], 0.0)

    def test_no_fund_no_saving(self):
        r = combined_loan_saving(1000000, 0)
        self.assertEqual(r["interest_saved"], 0.0)
        self.assertEqual(r["monthly_saved"], 0.0)

    def test_fund_over_total_rejected(self):
        with self.assertRaises(ValueError):
            combined_loan_saving(500000, 600000)


if __name__ == "__main__":
    unittest.main()
