"""budget-tools 家庭预算算账

四个问题一次算清：
- 50/30/20 法则：月收入该怎么分（必需/想要/储蓄）
- 应急金：攒几个月生活费、每月存多少、多久攒够
- 订阅审计：每月订阅总共花多少、年化多少、砍掉哪几项省多少
- 储蓄目标：目标金额+期限 -> 每月存多少（含简单复利估算）

所有金额精确到分。纯标准库，无第三方依赖。
"""
from __future__ import annotations
import math

def _round2(x: float) -> float:
    return round(x + 1e-9, 2)

def split_50_30_20(monthly_income: float) -> dict:
    """50/30/20 分配：必需50%、想要30%、储蓄20%。总和恒等于收入。"""
    if monthly_income < 0:
        raise ValueError("monthly_income must be >= 0")
    needs = _round2(monthly_income * 0.50)
    wants = _round2(monthly_income * 0.30)
    savings = _round2(monthly_income - needs - wants)
    return {"needs": needs, "wants": wants, "savings": savings, "total": _round2(monthly_income)}

def emergency_fund(monthly_expense: float, months: float = 6, current: float = 0.0, monthly_save: float | None = None) -> dict:
    """应急金目标与进度。monthly_save 给定则算还需几个月；不给则按12个月攒够算月存。"""
    if monthly_expense < 0 or months < 0 or current < 0:
        raise ValueError("inputs must be >= 0")
    target = _round2(monthly_expense * months)
    remaining = _round2(max(0.0, target - current))
    if monthly_save is not None:
        if monthly_save <= 0:
            raise ValueError("monthly_save must be > 0")
        months_needed = 0 if remaining == 0 else math.ceil(remaining / monthly_save)
        return {"target": target, "current": _round2(current), "remaining": remaining,
                "monthly_save": _round2(monthly_save), "months_needed": months_needed}
    # default: 12 months
    need_monthly = _round2(remaining / 12) if remaining else 0.0
    return {"target": target, "current": _round2(current), "remaining": remaining,
            "monthly_save": need_monthly, "months_needed": 12 if remaining else 0}

def subscription_audit(subs: list[dict]) -> dict:
    """subs: [{"name":..., "monthly": 金额}, ...] 或含 "yearly" 年费（自动折月）。
    返回月总计、年总计、按金额降序明细、砍掉最贵一项年省多少。"""
    rows = []
    for s in subs:
        name = str(s.get("name", "")).strip() or "unnamed"
        if "monthly" in s and s["monthly"] is not None:
            m = float(s["monthly"])
        elif "yearly" in s and s["yearly"] is not None:
            m = float(s["yearly"]) / 12.0
        else:
            raise ValueError(f"subscription {name} needs monthly or yearly")
        if m < 0:
            raise ValueError("amount must be >= 0")
        rows.append({"name": name, "monthly": _round2(m), "yearly": _round2(m * 12)})
    rows.sort(key=lambda r: r["monthly"], reverse=True)
    total_m = _round2(sum(r["monthly"] for r in rows))
    total_y = _round2(total_m * 12)
    top = rows[0] if rows else None
    return {"items": rows, "total_monthly": total_m, "total_yearly": total_y,
            "count": len(rows), "cut_top_yearly_saving": top["yearly"] if top else 0.0}

def savings_goal(target: float, months: int, current: float = 0.0, annual_rate: float = 0.0) -> dict:
    """储蓄目标：目标金额、期限月数、现有本金、年利率（小数，如0.02）。
    无利率：每月=(目标-现有)/月数；有利率：按月复利年金公式反解月存。"""
    if target < 0 or current < 0 or months <= 0:
        raise ValueError("target/current >=0 and months > 0 required")
    remaining = target - current * ((1 + annual_rate / 12) ** months if annual_rate else 1)
    if remaining <= 0:
        return {"target": _round2(target), "current": _round2(current), "months": months,
                "monthly_needed": 0.0, "total_deposit": 0.0, "interest_earned": _round2(-remaining)}
    if annual_rate == 0:
        monthly = remaining / months
        interest = 0.0
    else:
        r = annual_rate / 12.0
        monthly = remaining * r / (((1 + r) ** months) - 1)
        interest = target - current - monthly * months
    return {"target": _round2(target), "current": _round2(current), "months": months,
            "monthly_needed": _round2(monthly), "total_deposit": _round2(monthly * months),
            "interest_earned": _round2(max(0.0, interest))}

def budget_check(monthly_income: float, needs: float, wants: float, savings: float) -> dict:
    """对照50/30/20检查实际支出，超标项标出差额。"""
    plan = split_50_30_20(monthly_income)
    def diff(actual, planned):
        return _round2(actual - planned)
    return {
        "plan": plan,
        "actual": {"needs": _round2(needs), "wants": _round2(wants), "savings": _round2(savings)},
        "diff": {"needs": diff(needs, plan["needs"]), "wants": diff(wants, plan["wants"]),
                 "savings": diff(savings, plan["savings"])},
        "total_actual": _round2(needs + wants + savings),
        "unallocated": _round2(monthly_income - needs - wants - savings),
    }

def _demo():
    print(split_50_30_20(12000))
    print(emergency_fund(6000, months=6, current=10000, monthly_save=2000))
    print(subscription_audit([{"name": "视频会员", "monthly": 25}, {"name": "云存储", "yearly": 240}, {"name": "音乐", "monthly": 15}]))
    print(savings_goal(100000, 24, current=10000, annual_rate=0.02))
    print(budget_check(12000, 6500, 3200, 2300))

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "demo":
        _demo()
    else:
        print("budget-tools: run with 'demo' or import functions. Tests: python -m unittest test_budget_tools")
