import unittest
from budget_tools import split_50_30_20, emergency_fund, subscription_audit, savings_goal, budget_check

class TestSplit(unittest.TestCase):
    def test_basic(self):
        r = split_50_30_20(12000)
        self.assertEqual(r, {"needs": 6000.0, "wants": 3600.0, "savings": 2400.0, "total": 12000.0})
    def test_sum_preserved_odd(self):
        r = split_50_30_20(10001)
        self.assertAlmostEqual(r["needs"] + r["wants"] + r["savings"], 10001, places=2)
    def test_zero(self):
        self.assertEqual(split_50_30_20(0)["savings"], 0.0)
    def test_negative_raises(self):
        with self.assertRaises(ValueError): split_50_30_20(-1)

class TestEmergency(unittest.TestCase):
    def test_target(self):
        r = emergency_fund(6000, months=6, current=10000, monthly_save=2000)
        self.assertEqual(r["target"], 36000.0); self.assertEqual(r["remaining"], 26000.0); self.assertEqual(r["months_needed"], 13)
    def test_done(self):
        r = emergency_fund(6000, months=3, current=20000, monthly_save=1000)
        self.assertEqual(r["remaining"], 0.0); self.assertEqual(r["months_needed"], 0)
    def test_default_12(self):
        r = emergency_fund(5000, months=6)
        self.assertEqual(r["monthly_save"], 2500.0)

class TestSubs(unittest.TestCase):
    def test_yearly_convert(self):
        r = subscription_audit([{"name": "云存储", "yearly": 240}, {"name": "视频", "monthly": 25}])
        self.assertEqual(r["total_monthly"], 45.0); self.assertEqual(r["total_yearly"], 540.0)
        self.assertEqual(r["items"][0]["name"], "视频"); self.assertEqual(r["cut_top_yearly_saving"], 300.0)
    def test_empty(self):
        r = subscription_audit([]); self.assertEqual(r["total_monthly"], 0.0); self.assertEqual(r["count"], 0)

class TestGoal(unittest.TestCase):
    def test_no_rate(self):
        r = savings_goal(12000, 12); self.assertEqual(r["monthly_needed"], 1000.0); self.assertEqual(r["interest_earned"], 0.0)
    def test_with_rate_less_monthly(self):
        r0 = savings_goal(100000, 24, current=10000, annual_rate=0)
        r1 = savings_goal(100000, 24, current=10000, annual_rate=0.02)
        self.assertLess(r1["monthly_needed"], r0["monthly_needed"]); self.assertGreater(r1["interest_earned"], 0)
    def test_already_reached(self):
        r = savings_goal(10000, 12, current=10000); self.assertEqual(r["monthly_needed"], 0.0)

class TestCheck(unittest.TestCase):
    def test_over_needs(self):
        r = budget_check(12000, 6500, 3200, 2300)
        self.assertEqual(r["diff"]["needs"], 500.0); self.assertEqual(r["unallocated"], 0.0)
    def test_unallocated(self):
        r = budget_check(12000, 5000, 3000, 2000); self.assertEqual(r["unallocated"], 2000.0)

if __name__ == "__main__":
    unittest.main()
