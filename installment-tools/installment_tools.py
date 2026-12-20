"""installment-tools — 分期与消费贷真实年化测算.

银行/平台常报「每期手续费率 0.6%」，听着像年化 7.2%，但本金逐月在还、
手续费却按原始金额收，真实年化接近翻倍。本工具用现金流内部收益率
（IRR）把手续费口径换算成可比的真实年化，并测算最低还款的利息陷阱。

纯标准库，零依赖。所有结果为测算，不构成借贷建议；实际费率以合同为准。
"""
from __future__ import annotations


def _irr_monthly(received: float, payments: list[float]) -> float:
    """Solve received = sum(p / (1+r)^t) for monthly rate r (bisection)."""
    if received <= 0 or not payments or any(p < 0 for p in payments):
        raise ValueError("received must be > 0 and payments non-negative")
    total = sum(payments)
    if total <= received:
        return 0.0

    def pv(r: float) -> float:
        return sum(p / (1 + r) ** (t + 1) for t, p in enumerate(payments))

    lo, hi = 0.0, 1.0
    while pv(hi) > received:  # extremely expensive credit
        hi *= 2
        if hi > 1024:
            raise ValueError("rate out of solvable range")
    for _ in range(200):
        mid = (lo + hi) / 2
        if pv(mid) > received:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def installment_true_apr(principal: float, periods: int,
                         fee_rate_per_period: float) -> dict:
    """Equal-principal installments, fee charged on the ORIGINAL principal.

    Example: 10000 yuan, 12 periods, 0.6% fee per period.
    Advertised-looking rate: 0.6% x 12 = 7.2%. True APR is far higher
    because the principal shrinks while the fee does not.
    """
    if principal <= 0 or periods <= 0 or fee_rate_per_period < 0:
        raise ValueError("principal/periods must be positive, fee >= 0")
    principal_part = principal / periods
    fee_part = principal * fee_rate_per_period
    payment = principal_part + fee_part
    r = _irr_monthly(principal, [payment] * periods)
    return {
        "payment_per_period": round(payment, 2),
        "total_fee": round(fee_part * periods, 2),
        "total_paid": round(payment * periods, 2),
        "advertised_annual_rate": round(fee_rate_per_period * 12, 4),
        "monthly_irr": round(r, 6),
        "nominal_apr": round(r * 12, 4),
        "effective_annual_rate": round((1 + r) ** 12 - 1, 4),
    }


def loan_true_apr(principal: float, periods: int, total_fee: float,
                  upfront_fee: float = 0.0) -> dict:
    """Any equal-payment loan: total fee spread over periods, plus an
    optional upfront fee deducted from the amount actually received."""
    if principal <= 0 or periods <= 0 or total_fee < 0 or upfront_fee < 0:
        raise ValueError("principal/periods must be positive, fees >= 0")
    if upfront_fee >= principal:
        raise ValueError("upfront fee must be smaller than principal")
    payment = (principal + total_fee) / periods
    received = principal - upfront_fee
    r = _irr_monthly(received, [payment] * periods)
    return {
        "received": round(received, 2),
        "payment_per_period": round(payment, 2),
        "total_cost": round(total_fee + upfront_fee, 2),
        "monthly_irr": round(r, 6),
        "nominal_apr": round(r * 12, 4),
        "effective_annual_rate": round((1 + r) ** 12 - 1, 4),
    }


def compare_installments(principal: float, options: list[dict]) -> list[dict]:
    """Rank installment offers by true effective annual rate, cheapest first.

    Each option: {"name": str, "periods": int, "fee_rate_per_period": float}
    """
    ranked = []
    for opt in options:
        res = installment_true_apr(principal, opt["periods"],
                                   opt["fee_rate_per_period"])
        ranked.append({"name": opt["name"], **res})
    return sorted(ranked, key=lambda x: x["effective_annual_rate"])


def minimum_payment_trap(balance: float, apr: float,
                         min_pct: float = 0.10, min_floor: float = 10.0,
                         max_months: int = 1200) -> dict:
    """Paying only the credit-card minimum (pct of balance, with a floor).

    Interest accrues monthly at apr/12 on the outstanding balance.
    Returns months to clear and total interest paid.
    """
    if balance <= 0 or apr < 0 or not (0 < min_pct <= 1) or min_floor < 0:
        raise ValueError("invalid balance/apr/min_pct/min_floor")
    monthly_rate = apr / 12
    bal, months, interest_total = balance, 0, 0.0
    while bal > 0.005 and months < max_months:
        interest = bal * monthly_rate
        interest_total += interest
        bal += interest
        pay = min(bal, max(bal * min_pct, min_floor))
        bal -= pay
        months += 1
    return {
        "months": months,
        "years": round(months / 12, 1),
        "total_interest": round(interest_total, 2),
        "total_paid": round(balance + interest_total, 2),
        "cleared": bal <= 0.005,
    }


def early_settlement(principal: float, periods: int,
                     fee_rate_per_period: float, paid_periods: int,
                     remaining_fee_refund_ratio: float = 0.0) -> dict:
    """Cost of settling an installment plan early.

    Remaining principal is due in full; remaining fees are due unless the
    contract refunds them (refund_ratio 1.0 = all remaining fees waived).
    """
    if not (0 <= paid_periods < periods):
        raise ValueError("paid_periods must be in [0, periods)")
    if not (0.0 <= remaining_fee_refund_ratio <= 1.0):
        raise ValueError("refund ratio must be in [0, 1]")
    principal_part = principal / periods
    fee_part = principal * fee_rate_per_period
    remaining = periods - paid_periods
    remaining_principal = principal_part * remaining
    remaining_fee_due = fee_part * remaining * (1 - remaining_fee_refund_ratio)
    return {
        "remaining_periods": remaining,
        "remaining_principal": round(remaining_principal, 2),
        "remaining_fee_due": round(remaining_fee_due, 2),
        "settlement_amount": round(remaining_principal + remaining_fee_due, 2),
        "fee_saved_vs_schedule": round(
            fee_part * remaining * remaining_fee_refund_ratio, 2),
    }


if __name__ == "__main__":
    print(installment_true_apr(10000, 12, 0.006))
    print(loan_true_apr(10000, 12, 720, upfront_fee=200))
    print(minimum_payment_trap(10000, 0.18))
    print(early_settlement(10000, 12, 0.006, 6))
