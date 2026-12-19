"""medical-cost-tools 单元测试（标准库 unittest，离线可跑）。"""
import unittest

from medical_cost_tools import (
    commercial_claim,
    cross_region_compare,
    inpatient_reimburse,
    outpatient_reimburse,
)


class TestInpatient(unittest.TestCase):
    def test_basic(self):
        # 总费用20000，自费2000，起付线800，比例80% → 基数17200，支付13760
        r = inpatient_reimburse(20000, self_pay_items=2000)
        self.assertEqual(r["reimbursable_base"], 17200.0)
        self.assertEqual(r["insurance_paid"], 13760.0)
        self.assertEqual(r["out_of_pocket"], 6240.0)
        self.assertEqual(r["effective_rate"], 0.69)

    def test_below_deductible(self):
        r = inpatient_reimburse(500)
        self.assertEqual(r["insurance_paid"], 0.0)
        self.assertEqual(r["out_of_pocket"], 500.0)

    def test_cap(self):
        r = inpatient_reimburse(1000000, deductible=0, rate=0.9, cap=300000)
        self.assertEqual(r["insurance_paid"], 300000.0)

    def test_self_pay_over_total_rejected(self):
        with self.assertRaises(ValueError):
            inpatient_reimburse(1000, self_pay_items=2000)

    def test_bad_rate_rejected(self):
        with self.assertRaises(ValueError):
            inpatient_reimburse(1000, rate=1.2)


class TestOutpatient(unittest.TestCase):
    def test_basic(self):
        # 600元门诊，起付100，比例60% → 报300
        r = outpatient_reimburse(600)
        self.assertEqual(r["insurance_paid"], 300.0)
        self.assertEqual(r["out_of_pocket"], 300.0)
        self.assertEqual(r["remaining_limit_after"], 2700.0)

    def test_limit_exhausted(self):
        r = outpatient_reimburse(600, already_used=2900)
        self.assertEqual(r["insurance_paid"], 100.0)
        self.assertEqual(r["remaining_limit_after"], 0.0)

    def test_below_deductible(self):
        r = outpatient_reimburse(80)
        self.assertEqual(r["insurance_paid"], 0.0)


class TestCrossRegion(unittest.TestCase):
    def test_compare(self):
        # 20000住院无自费：本地80%报15360，自付4640；异地60%报11520，自付8480
        r = cross_region_compare(20000)
        self.assertEqual(r["local_insurance_paid"], 15360.0)
        self.assertEqual(r["cross_insurance_paid"], 11520.0)
        self.assertEqual(r["extra_cost_cross"], 3840.0)

    def test_same_rate_no_extra(self):
        r = cross_region_compare(20000, cross_rate=0.80)
        self.assertEqual(r["extra_cost_cross"], 0.0)


class TestCommercial(unittest.TestCase):
    def test_basic(self):
        # 医保后自付30000，免赔10000，100%赔 → 赔20000，最终自付10000
        r = commercial_claim(30000)
        self.assertEqual(r["claim"], 20000.0)
        self.assertEqual(r["final_out_of_pocket"], 10000.0)

    def test_below_deductible_no_claim(self):
        r = commercial_claim(8000)
        self.assertEqual(r["claim"], 0.0)
        self.assertEqual(r["final_out_of_pocket"], 8000.0)

    def test_partial_rate_and_non_covered(self):
        # 自付50000，不赔5000，免赔10000，比例90% → 基数35000，赔31500
        r = commercial_claim(50000, rate=0.9, non_covered=5000)
        self.assertEqual(r["claim_base"], 35000.0)
        self.assertEqual(r["claim"], 31500.0)

    def test_limit_cap(self):
        r = commercial_claim(2000000, limit=1000000)
        self.assertEqual(r["claim"], 1000000.0)


if __name__ == "__main__":
    unittest.main()
