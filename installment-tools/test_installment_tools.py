"""Tests for installment_tools — run: python3 test_installment_tools.py"""
from installment_tools import (
    installment_true_apr, loan_true_apr, compare_installments,
    minimum_payment_trap, early_settlement,
)

passed = 0


def check(name, cond):
    global passed
    assert cond, f"FAILED: {name}"
    passed += 1
    print(f"ok {passed}: {name}")


# 10000元 / 12期 / 每期手续费0.6%：每期还893.33，总手续费720
r = installment_true_apr(10000, 12, 0.006)
check("payment per period", r["payment_per_period"] == 893.33)
check("total fee", r["total_fee"] == 720.0)
check("advertised rate 7.2%", r["advertised_annual_rate"] == 0.072)
# 真实年化远高于7.2%：名义约13%，有效约13.9%
check("nominal apr ~13%", 0.125 < r["nominal_apr"] < 0.135)
check("effective > nominal", r["effective_annual_rate"] > r["nominal_apr"])
check("true rate near double advertised",
      r["effective_annual_rate"] > r["advertised_annual_rate"] * 1.8)

# 零手续费 -> 年化为0
r0 = installment_true_apr(12000, 12, 0.0)
check("zero fee zero apr", r0["nominal_apr"] == 0 and r0["total_fee"] == 0)

# 期数越长、每期费率相同 -> 总手续费越多
r24 = installment_true_apr(10000, 24, 0.006)
check("longer term more total fee", r24["total_fee"] == 1440.0)

# 前置费用抬高真实年化：到手9800、还10720
loan = loan_true_apr(10000, 12, 720, upfront_fee=200)
check("received net of upfront", loan["received"] == 9800.0)
check("upfront raises apr", loan["effective_annual_rate"] > r["effective_annual_rate"])

# 方案排序：0.4%/期比0.6%/期便宜
ranked = compare_installments(10000, [
    {"name": "A 0.6%", "periods": 12, "fee_rate_per_period": 0.006},
    {"name": "B 0.4%", "periods": 12, "fee_rate_per_period": 0.004},
])
check("cheapest first", ranked[0]["name"].startswith("B"))

# 最低还款陷阱：1万欠款、年化18%、只还最低10%
trap = minimum_payment_trap(10000, 0.18)
check("trap cleared eventually", trap["cleared"])
check("trap takes years", trap["months"] > 36)
check("trap interest substantial", trap["total_interest"] > 1500)
# 提高最低还款比例 -> 更快还清、利息更少
trap2 = minimum_payment_trap(10000, 0.18, min_pct=0.20)
check("higher min pct less interest",
      trap2["total_interest"] < trap["total_interest"]
      and trap2["months"] < trap["months"])

# 提前结清：还了6期，剩本金5000、剩手续费360
es = early_settlement(10000, 12, 0.006, 6)
check("remaining principal", es["remaining_principal"] == 5000.0)
check("no refund settlement", es["settlement_amount"] == 5360.0)
es2 = early_settlement(10000, 12, 0.006, 6, remaining_fee_refund_ratio=1.0)
check("full refund settlement", es2["settlement_amount"] == 5000.0
      and es2["fee_saved_vs_schedule"] == 360.0)

# 参数校验
for bad in (lambda: installment_true_apr(0, 12, 0.006),
            lambda: loan_true_apr(1000, 12, 0, upfront_fee=1000),
            lambda: minimum_payment_trap(1000, 0.18, min_pct=0),
            lambda: early_settlement(10000, 12, 0.006, 12)):
    try:
        bad()
        check("invalid raises", False)
    except ValueError:
        check("invalid raises", True)

print(f"\nAll {passed} tests passed.")
