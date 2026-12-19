"""lpr-tools LPR房贷算账

LPR公布前后最常算的四笔账（情景测算口径，不预测LPR涨跌）：
- 等额本息月供：贷款本金、年利率、年限 → 每月还多少、总利息多少
- LPR变动影响：利率动 N 个基点（1bp=0.01%），月供和总利息差多少
- 剩余本金：已还若干年后还欠银行多少（等额本息）
- 重定价节省：剩余本金按新利率重算月供，每月少还多少、剩余总利息少多少

所有金额精确到分。纯标准库，无第三方依赖。
实际月供以贷款合同与银行重定价规则为准（重定价日、加点不变、LPR取值日）。
"""
from __future__ import annotations


def _round2(x: float) -> float:
    return round(x + 1e-9, 2)


def _check(principal: float, annual_rate: float, years: float) -> None:
    if principal < 0:
        raise ValueError("principal 不能为负数")
    if not 0 <= annual_rate <= 1:
        raise ValueError("annual_rate 必须在 0 到 1 之间")
    if years <= 0:
        raise ValueError("years 必须为正数")


def _payment(principal: float, annual_rate: float, months: int) -> float:
    if principal <= 0 or months <= 0:
        return 0.0
    r = annual_rate / 12
    if r == 0:
        return principal / months
    return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)


def monthly_payment(principal: float, annual_rate: float, years: float) -> dict:
    """等额本息月供与总利息。"""
    _check(principal, annual_rate, years)
    months = int(round(years * 12))
    pay = _payment(principal, annual_rate, months)
    total = pay * months
    return {
        "monthly_payment": _round2(pay),
        "months": months,
        "total_paid": _round2(total),
        "total_interest": _round2(total - principal),
    }


def lpr_change_impact(principal: float, current_rate: float, change_bp: float, years: float) -> dict:
    """LPR变动情景：change_bp为正表示利率上调，负表示下调（单位：基点，1bp=0.01%）。

    按新利率对全部本金重算（新贷款口径）。已放款贷款请用 repricing_saving
    对剩余本金重算。
    """
    _check(principal, current_rate, years)
    new_rate = current_rate + change_bp / 10000
    if new_rate < 0:
        raise ValueError("变动后利率不能为负数")
    before = monthly_payment(principal, current_rate, years)
    after = monthly_payment(principal, new_rate, years)
    return {
        "new_rate": round(new_rate, 6),
        "monthly_before": before["monthly_payment"],
        "monthly_after": after["monthly_payment"],
        "monthly_diff": _round2(after["monthly_payment"] - before["monthly_payment"]),
        "total_interest_before": before["total_interest"],
        "total_interest_after": after["total_interest"],
        "total_interest_diff": _round2(after["total_interest"] - before["total_interest"]),
    }


def remaining_principal(principal: float, annual_rate: float, years: float, paid_years: float) -> dict:
    """等额本息已还 paid_years 年后的剩余本金。"""
    _check(principal, annual_rate, years)
    if paid_years < 0:
        raise ValueError("paid_years 不能为负数")
    months = int(round(years * 12))
    paid_months = min(int(round(paid_years * 12)), months)
    pay = _payment(principal, annual_rate, months)
    r = annual_rate / 12
    balance = principal
    for _ in range(paid_months):
        balance = balance * (1 + r) - pay
    balance = max(balance, 0.0)
    return {
        "paid_months": paid_months,
        "remaining_months": months - paid_months,
        "monthly_payment": _round2(pay),
        "remaining_principal": _round2(balance),
        "principal_repaid": _round2(principal - balance),
    }


def repricing_saving(remaining: float, old_rate: float, new_rate: float, remaining_years: float) -> dict:
    """重定价测算：剩余本金按新利率、剩余年限重算月供（等额本息）。

    返回新旧月供差与剩余总利息差。负值表示新利率下少还。
    """
    _check(remaining, old_rate, remaining_years)
    if not 0 <= new_rate <= 1:
        raise ValueError("new_rate 必须在 0 到 1 之间")
    before = monthly_payment(remaining, old_rate, remaining_years)
    after = monthly_payment(remaining, new_rate, remaining_years)
    return {
        "monthly_before": before["monthly_payment"],
        "monthly_after": after["monthly_payment"],
        "monthly_saved": _round2(before["monthly_payment"] - after["monthly_payment"]),
        "remaining_interest_before": before["total_interest"],
        "remaining_interest_after": after["total_interest"],
        "interest_saved": _round2(before["total_interest"] - after["total_interest"]),
    }
