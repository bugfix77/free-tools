"""Social-security (pension) estimation tools for China employee basic pension.

Formulas follow the State Council 2005 No.38 decision framework as published
by local human-resources bureaus:
- Basic pension = local calculation base x (1 + average contribution index)
  / 2 x contribution years x 1%.
- Personal-account pension = account balance / payment-divisor months for
  the retirement age (the divisor is NOT a payment limit; the pension is
  paid for life).
- Minimum contribution years for a monthly pension: 15 years for retirements
  in 2025-2029; from 2030-01-01 it rises by 6 months per year to 20 years
  (2039 and later), per the 2024 gradual-retirement-age decision.

All outputs are estimates for planning only. Actual amounts depend on the
local calculation base, the full contribution record (including any
transitional pension for pre-account years, not modelled here), and the
rules in force at retirement. Verify with the local social-security bureau.
"""

# Payment-divisor months by retirement age (national table, common ages).
PAYMENT_DIVISOR_MONTHS = {
    45: 216,
    50: 195,
    55: 170,
    58: 152,
    60: 139,
    61: 132,
    62: 125,
    63: 117,
    65: 101,
}


def minimum_contribution_years(retirement_year):
    """Minimum years needed for a monthly pension, by retirement year.

    2025-2029: 15 years. From 2030: +0.5 year per year (2030 -> 15.5),
    capped at 20 years from 2039.
    """
    if retirement_year <= 2029:
        return 15.0
    years = 15.0 + 0.5 * (retirement_year - 2029)
    return min(years, 20.0)


def contribution_gap(current_years, retirement_year):
    """How many more years are needed to reach the minimum, if any."""
    required = minimum_contribution_years(retirement_year)
    gap = round(required - current_years, 2)
    return {
        "required_years": required,
        "current_years": current_years,
        "gap_years": max(gap, 0.0),
        "meets_minimum": gap <= 0,
    }


def total_contribution_months(segments):
    """Total paid months from (start_yyyymm, end_yyyymm) inclusive segments.

    Segments are strings like ("201501", "202012"). Overlapping segments
    are merged so a month is never counted twice.
    """
    spans = []
    for start, end in segments:
        s = int(start[:4]) * 12 + int(start[4:6]) - 1
        e = int(end[:4]) * 12 + int(end[4:6]) - 1
        if e < s:
            raise ValueError(f"segment end before start: {start}-{end}")
        spans.append((s, e))
    spans.sort()
    total = 0
    cur_s = cur_e = None
    for s, e in spans:
        if cur_s is None:
            cur_s, cur_e = s, e
        elif s <= cur_e + 1:
            cur_e = max(cur_e, e)
        else:
            total += cur_e - cur_s + 1
            cur_s, cur_e = s, e
    if cur_s is not None:
        total += cur_e - cur_s + 1
    return total


def basic_pension(calculation_base, avg_index, contribution_years):
    """Monthly basic pension (基础养老金), yuan.

    calculation_base: local pension calculation base (计发基数), yuan/month.
    avg_index: average contribution-wage index (0.6 = minimum tier, 1 = average wage).
    """
    return round(calculation_base * (1 + avg_index) / 2 * contribution_years * 0.01, 2)


def personal_account_pension(account_balance, retirement_age):
    """Monthly personal-account pension (个人账户养老金), yuan."""
    if retirement_age not in PAYMENT_DIVISOR_MONTHS:
        raise ValueError(
            f"no divisor for age {retirement_age}; known ages: "
            f"{sorted(PAYMENT_DIVISOR_MONTHS)}"
        )
    return round(account_balance / PAYMENT_DIVISOR_MONTHS[retirement_age], 2)


def estimate_monthly_pension(calculation_base, avg_index, contribution_years,
                             account_balance, retirement_age):
    """Combined monthly estimate: basic + personal-account pension.

    Excludes any transitional pension (过渡性养老金) for pre-account years.
    """
    basic = basic_pension(calculation_base, avg_index, contribution_years)
    account = personal_account_pension(account_balance, retirement_age)
    return {
        "basic_pension": basic,
        "personal_account_pension": account,
        "monthly_total": round(basic + account, 2),
    }


def extra_year_value(calculation_base, avg_index, account_balance,
                     retirement_age, contribution_years,
                     extra_account_per_year=0.0):
    """Monthly gain from contributing one more year.

    Adds 1% x base-average to the basic pension and, optionally, one more
    year of personal-account deposits (extra_account_per_year) spread over
    the divisor months.
    """
    before = estimate_monthly_pension(
        calculation_base, avg_index, contribution_years,
        account_balance, retirement_age)
    after = estimate_monthly_pension(
        calculation_base, avg_index, contribution_years + 1,
        account_balance + extra_account_per_year, retirement_age)
    return {
        "monthly_before": before["monthly_total"],
        "monthly_after": after["monthly_total"],
        "monthly_gain": round(after["monthly_total"] - before["monthly_total"], 2),
    }


def flexible_worker_payback(monthly_contribution, monthly_gain, years=1):
    """Rough payback months for a flexible worker paying out of pocket.

    Compares `years` of contributions against the resulting permanent
    monthly pension gain. Ignores future pension adjustments and the
    medical-insurance value bundled in many flexible-worker payments.
    """
    total_paid = round(monthly_contribution * 12 * years, 2)
    if monthly_gain <= 0:
        return {"total_paid": total_paid, "payback_months": None}
    return {
        "total_paid": total_paid,
        "payback_months": round(total_paid / monthly_gain, 1),
    }
