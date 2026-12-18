"""Salary net-pay tools (China payroll arithmetic).

All rates are inputs you supply — social-insurance and housing-fund
rates, contribution bases and local caps vary by city and employer,
so nothing here assumes a live local rule. The individual income
tax brackets below are the standard 7-tier resident wage table used
for cumulative withholding; pass your own table if yours differs.

Pure Python stdlib, no network. Not tax advice: check your payslip
and local rules.
"""

from decimal import Decimal, ROUND_HALF_UP

# (upper bound of cumulative taxable income, rate, quick deduction)
TAX_BRACKETS = [
    (36000, Decimal("0.03"), Decimal("0")),
    (144000, Decimal("0.10"), Decimal("2520")),
    (300000, Decimal("0.20"), Decimal("16920")),
    (420000, Decimal("0.25"), Decimal("31920")),
    (660000, Decimal("0.30"), Decimal("52920")),
    (960000, Decimal("0.35"), Decimal("85920")),
    (None, Decimal("0.45"), Decimal("181920")),
]

# Annual-bonus separate-taxation monthly-converted table
BONUS_BRACKETS = [
    (3000, Decimal("0.03"), Decimal("0")),
    (12000, Decimal("0.10"), Decimal("210")),
    (25000, Decimal("0.20"), Decimal("1410")),
    (35000, Decimal("0.25"), Decimal("2660")),
    (55000, Decimal("0.30"), Decimal("4410")),
    (80000, Decimal("0.35"), Decimal("7160")),
    (None, Decimal("0.45"), Decimal("15160")),
]

BASIC_DEDUCTION_MONTHLY = Decimal("5000")


def _d(value):
    return Decimal(str(value))


def _money(value):
    return float(_d(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _tax_on(taxable, brackets):
    taxable = _d(taxable)
    if taxable <= 0:
        return Decimal("0")
    for upper, rate, quick in brackets:
        if upper is None or taxable <= _d(upper):
            return taxable * rate - quick
    raise AssertionError("unreachable")


def cumulative_tax(cumulative_taxable):
    """Total individual income tax owed on cumulative taxable income."""
    return _money(_tax_on(cumulative_taxable, TAX_BRACKETS))


def monthly_withholding(month_index, monthly_taxable):
    """Tax to withhold in month `month_index` (1-based) when taxable
    income is the same every month: cumulative tax minus what was
    already withheld in earlier months."""
    if month_index < 1:
        raise ValueError("month_index is 1-based")
    total_now = _tax_on(_d(monthly_taxable) * month_index, TAX_BRACKETS)
    total_before = _tax_on(_d(monthly_taxable) * (month_index - 1), TAX_BRACKETS)
    return _money(total_now - total_before)


def social_insurance(base, rates):
    """Employee-side contributions. `rates` maps name -> rate (0.08
    for 8%). Returns per-item amounts and the total."""
    base = _d(base)
    items = {name: _money(base * _d(rate)) for name, rate in rates.items()}
    return {"items": items, "total": _money(sum(_d(v) for v in items.values()))}


def net_pay(gross, insurance_base, rates, extra_deductions=0, month_index=1):
    """One month's take-home pay.

    Taxable income = gross - employee insurance - 5000 basic
    deduction - extra special deductions (children, rent, etc.).
    Withholding uses the cumulative method assuming the same
    taxable income every month up to `month_index`.
    """
    gross = _d(gross)
    insurance = social_insurance(insurance_base, rates)
    taxable = gross - _d(insurance["total"]) - BASIC_DEDUCTION_MONTHLY - _d(extra_deductions)
    tax = monthly_withholding(month_index, max(taxable, Decimal("0")))
    net = gross - _d(insurance["total"]) - _d(tax)
    return {
        "gross": _money(gross),
        "insurance_total": insurance["total"],
        "insurance_items": insurance["items"],
        "taxable": _money(max(taxable, Decimal("0"))),
        "tax": tax,
        "net": _money(net),
    }


def annual_bonus_tax_separate(bonus):
    """Tax on a year-end bonus taxed separately (bonus/12 picks the
    bracket, quick deduction applies once)."""
    bonus = _d(bonus)
    if bonus <= 0:
        return 0.0
    monthly = bonus / 12
    for upper, rate, quick in BONUS_BRACKETS:
        if upper is None or monthly <= _d(upper):
            return _money(bonus * rate - quick)
    raise AssertionError("unreachable")


def annual_bonus_tax_merged(annual_taxable_without_bonus, bonus):
    """Extra tax if the bonus is merged into annual taxable income."""
    base = _tax_on(annual_taxable_without_bonus, TAX_BRACKETS)
    with_bonus = _tax_on(_d(annual_taxable_without_bonus) + _d(bonus), TAX_BRACKETS)
    return _money(with_bonus - base)


def compare_bonus_methods(annual_taxable_without_bonus, bonus):
    """Which way of taxing the bonus costs less, and by how much."""
    separate = annual_bonus_tax_separate(bonus)
    merged = annual_bonus_tax_merged(annual_taxable_without_bonus, bonus)
    cheaper = "separate" if separate <= merged else "merged"
    return {
        "separate_tax": separate,
        "merged_tax": merged,
        "cheaper": cheaper,
        "saving": _money(abs(_d(separate) - _d(merged))),
    }


def hourly_wage(monthly_net, workdays_per_month=21.75, hours_per_day=8):
    """Effective hourly pay from monthly take-home pay."""
    hours = _d(workdays_per_month) * _d(hours_per_day)
    if hours <= 0:
        raise ValueError("hours must be positive")
    return _money(_d(monthly_net) / hours)


def raise_break_even_months(raise_amount, one_off_cost):
    """Months for a monthly raise to repay a one-off cost (training,
    certificate, commute change)."""
    if _d(raise_amount) <= 0:
        raise ValueError("raise_amount must be positive")
    return _money(_d(one_off_cost) / _d(raise_amount))


if __name__ == "__main__":
    rates = {"pension": 0.08, "medical": 0.02, "unemployment": 0.005, "housing_fund": 0.07}
    result = net_pay(15000, 15000, rates, extra_deductions=1000, month_index=6)
    print(result)
    print(compare_bonus_methods(120000, 30000))
    print("hourly:", hourly_wage(result["net"]))
