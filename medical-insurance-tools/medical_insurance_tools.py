"""medical-insurance-tools — 医保报销测算（参数自填，不冒充官方口径）。

医保报销不是「花多少报百分之多少」：先扣自费项目，再扣起付线，
剩下的按比例报，报到封顶线为止；大病保险再对自付部分二次报销。
各地起付线、比例、封顶线不同，本工具全部参数自填，只做算账，
不构成就医或参保建议，具体以参保地医保部门公布为准。纯标准库。
"""
from __future__ import annotations

def _check(*vals):
    if any(v < 0 for v in vals):
        raise ValueError("amounts must be non-negative")

def reimbursement(total_bill, self_pay_items=0.0, deductible=0.0,
                  ratio=0.8, cap=None):
    """单次住院/门诊报销：总费用-自费-起付线，再按比例报，封顶可选。"""
    _check(total_bill, self_pay_items, deductible)
    if not 0 <= ratio <= 1:
        raise ValueError("ratio must be in [0,1]")
    if self_pay_items > total_bill:
        raise ValueError("self_pay_items cannot exceed total_bill")
    eligible = max(0.0, total_bill - self_pay_items - deductible)
    paid = eligible * ratio
    if cap is not None:
        _check(cap); paid = min(paid, cap)
    return {"total_bill": round(total_bill,2), "eligible": round(eligible,2),
            "reimbursed": round(paid,2),
            "out_of_pocket": round(total_bill-paid,2),
            "effective_ratio": round(paid/total_bill,4) if total_bill else 0.0}

def tiered_reimbursement(total_bill, tiers, self_pay_items=0.0, deductible=0.0):
    """分段比例报销。tiers=[(段上限或None, 比例), ...]，按可报金额分段。"""
    _check(total_bill, self_pay_items, deductible)
    eligible = max(0.0, total_bill - self_pay_items - deductible)
    paid, prev = 0.0, 0.0
    for limit, ratio in tiers:
        if not 0 <= ratio <= 1:
            raise ValueError("ratio must be in [0,1]")
        seg = eligible-prev if limit is None else max(0.0, min(eligible, limit)-prev)
        paid += seg*ratio
        if limit is not None: prev = limit
        if eligible <= prev: break
    return {"eligible": round(eligible,2), "reimbursed": round(paid,2),
            "out_of_pocket": round(total_bill-paid,2),
            "effective_ratio": round(paid/total_bill,4) if total_bill else 0.0}

def critical_illness_secondary(out_of_pocket, threshold=10000.0, ratio=0.6, cap=None):
    """大病保险二次报销：自付超过起付标准的部分按比例再报。"""
    _check(out_of_pocket, threshold)
    if not 0 <= ratio <= 1:
        raise ValueError("ratio must be in [0,1]")
    paid = max(0.0, out_of_pocket-threshold)*ratio
    if cap is not None:
        _check(cap); paid = min(paid, cap)
    return {"secondary_paid": round(paid,2),
            "final_out_of_pocket": round(out_of_pocket-paid,2)}

def full_bill(total_bill, self_pay_items=0.0, deductible=0.0, ratio=0.8,
              cap=None, critical_threshold=None, critical_ratio=0.6):
    """基本医保+大病保险全链路一笔账。"""
    base = reimbursement(total_bill, self_pay_items, deductible, ratio, cap)
    if critical_threshold is None:
        return {**base, "secondary_paid": 0.0,
                "final_out_of_pocket": base["out_of_pocket"]}
    sec = critical_illness_secondary(base["out_of_pocket"],
                                     critical_threshold, critical_ratio)
    total_paid = base["reimbursed"]+sec["secondary_paid"]
    return {**base, **sec, "total_reimbursed": round(total_paid,2),
            "effective_ratio": round(total_paid/total_bill,4) if total_bill else 0.0}

def compare_plans(total_bill, plans, self_pay_items=0.0):
    """同一张账单在不同参数方案下自付多少。plans={名称:(起付线,比例,封顶)}"""
    out = {}
    for name, (ded, ratio, cap) in plans.items():
        out[name] = reimbursement(total_bill, self_pay_items, ded, ratio, cap)
    return out

def annual_premium_value(premium, bills):
    """一年保费 vs 实际报销总额：bills为各次reimbursed金额列表。"""
    _check(premium, *bills)
    got = sum(bills)
    return {"premium": round(premium,2), "reimbursed_total": round(got,2),
            "net": round(got-premium,2)}

if __name__ == "__main__":
    # 示例参数仅演示算法，非任何地区官方标准
    print(full_bill(50000, self_pay_items=5000, deductible=1000, ratio=0.85,
                    critical_threshold=10000, critical_ratio=0.6))
    print(reimbursement(3000, self_pay_items=300, deductible=500, ratio=0.7))
    print(compare_plans(20000, {"方案A示例": (800,0.85,None),
                                "方案B示例": (1500,0.65,None)}, self_pay_items=2000))
