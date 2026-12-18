"""Loan calculators: equal-installment vs equal-principal, prepayment savings.

Stdlib only. Every function is pure and covered by tests in
test_loan_tools.py. All rates are user-supplied inputs; nothing here
fetches live market data or gives financial advice.
"""
from __future__ import annotations


def _check(principal: float, annual_rate_pct: float, months: int) -> None:
    if principal <= 0:
        raise ValueError("principal must be > 0")
    if annual_rate_pct < 0:
        raise ValueError("annual_rate_pct must be >= 0")
    if months <= 0:
        raise ValueError("months must be > 0")


def monthly_rate(annual_rate_pct: float) -> float:
    """Convert an annual rate in percent (e.g. 3.6) to a monthly rate (0.003)."""
    if annual_rate_pct < 0:
        raise ValueError("annual_rate_pct must be >= 0")
    return annual_rate_pct / 100.0 / 12.0


def equal_installment_payment(principal: float, annual_rate_pct: float, months: int) -> float:
    """Fixed monthly payment under equal-installment (annuity) repayment."""
    _check(principal, annual_rate_pct, months)
    r = monthly_rate(annual_rate_pct)
    if r == 0:
        return round(principal / months, 2)
    return round(principal * r * (1 + r) ** months / ((1 + r) ** months - 1), 2)


def equal_installment_summary(principal: float, annual_rate_pct: float, months: int) -> dict:
    """Monthly payment, total paid and total interest for equal-installment."""
    payment = equal_installment_payment(principal, annual_rate_pct, months)
    total = round(payment * months, 2)
    return {"monthly_payment": payment,
            "total_paid": total,
            "total_interest": round(total - principal, 2)}


def equal_principal_schedule(principal: float, annual_rate_pct: float, months: int) -> list[dict]:
    """Per-month schedule under equal-principal repayment.

    Principal repaid is constant; interest shrinks as the balance falls,
    so the monthly payment declines over time.
    """
    _check(principal, annual_rate_pct, months)
    r = monthly_rate(annual_rate_pct)
    principal_part = principal / months
    balance = principal
    rows = []
    for month in range(1, months + 1):
        interest = balance * r
        payment = principal_part + interest
        balance -= principal_part
        rows.append({"month": month,
                     "payment": round(payment, 2),
                     "principal_part": round(principal_part, 2),
                     "interest_part": round(interest, 2),
                     "balance_after": round(max(balance, 0.0), 2)})
    return rows


def equal_principal_summary(principal: float, annual_rate_pct: float, months: int) -> dict:
    """First/last payment, total paid and total interest for equal-principal."""
    rows = equal_principal_schedule(principal, annual_rate_pct, months)
    total = round(sum(row["payment"] for row in rows), 2)
    return {"first_payment": rows[0]["payment"],
            "last_payment": rows[-1]["payment"],
            "total_paid": total,
            "total_interest": round(total - principal, 2)}


def compare_repayment(principal: float, annual_rate_pct: float, months: int) -> dict:
    """Compare the two repayment styles: interest saved vs early-payment pressure."""
    ei = equal_installment_summary(principal, annual_rate_pct, months)
    ep = equal_principal_summary(principal, annual_rate_pct, months)
    return {"equal_installment": ei,
            "equal_principal": ep,
            "interest_saved_by_equal_principal": round(
                ei["total_interest"] - ep["total_interest"], 2),
            "first_month_extra_for_equal_principal": round(
                ep["first_payment"] - ei["monthly_payment"], 2)}


def remaining_balance_equal_installment(principal: float, annual_rate_pct: float,
                                        months: int, paid_months: int) -> float:
    """Outstanding balance after `paid_months` equal-installment payments."""
    _check(principal, annual_rate_pct, months)
    if paid_months < 0 or paid_months > months:
        raise ValueError("paid_months must be between 0 and months")
    r = monthly_rate(annual_rate_pct)
    payment = equal_installment_payment(principal, annual_rate_pct, months)
    balance = principal
    for _ in range(paid_months):
        balance = balance * (1 + r) - payment
    return round(max(balance, 0.0), 2)


def prepayment_savings(principal: float, annual_rate_pct: float, months: int,
                       paid_months: int, prepay_amount: float,
                       mode: str = "shorten_term") -> dict:
    """Interest saved by a one-off prepayment under equal-installment.

    mode="shorten_term": monthly payment stays the same, term shortens.
    mode="reduce_payment": term stays the same, monthly payment drops.
    """
    _check(principal, annual_rate_pct, months)
    if prepay_amount <= 0:
        raise ValueError("prepay_amount must be > 0")
    if mode not in ("shorten_term", "reduce_payment"):
        raise ValueError("mode must be shorten_term or reduce_payment")
    balance = remaining_balance_equal_installment(principal, annual_rate_pct,
                                                  months, paid_months)
    if prepay_amount >= balance:
        raise ValueError("prepay_amount must be less than remaining balance")
    r = monthly_rate(annual_rate_pct)
    payment = equal_installment_payment(principal, annual_rate_pct, months)
    remaining = months - paid_months
    interest_without = payment * remaining - balance
    new_balance = balance - prepay_amount
    if mode == "reduce_payment":
        new_payment = equal_installment_payment(new_balance, annual_rate_pct, remaining)
        interest_with = new_payment * remaining - new_balance
        return {"remaining_balance_before": balance,
                "new_monthly_payment": new_payment,
                "months_saved": 0,
                "interest_saved": round(interest_without - interest_with, 2)}
    # shorten_term: keep paying `payment` until the new balance is cleared
    bal = new_balance
    months_needed = 0
    interest_with = 0.0
    while bal > 0 and months_needed < remaining:
        interest = bal * r
        interest_with += interest
        bal = bal + interest - payment
        months_needed += 1
    return {"remaining_balance_before": balance,
            "new_monthly_payment": payment,
            "months_saved": remaining - months_needed,
            "interest_saved": round(interest_without - interest_with, 2)}


def rate_cut_saving(principal: float, old_rate_pct: float, new_rate_pct: float,
                    months: int) -> dict:
    """Monthly and total saving if the rate drops (e.g. LPR repricing)."""
    old = equal_installment_summary(principal, old_rate_pct, months)
    new = equal_installment_summary(principal, new_rate_pct, months)
    return {"old_monthly_payment": old["monthly_payment"],
            "new_monthly_payment": new["monthly_payment"],
            "monthly_saving": round(old["monthly_payment"] - new["monthly_payment"], 2),
            "total_interest_saving": round(old["total_interest"] - new["total_interest"], 2)}
