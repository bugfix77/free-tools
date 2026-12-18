"""Deposit interest comparison and hourly-wage calculators.

Pure stdlib, no network. Interest uses simple interest on principal,
matching how Chinese term deposits quote 到期利息 = 本金 × 年利率 × 年数.
"""
from __future__ import annotations


def term_deposit_interest(principal: float, annual_rate_pct: float, years: float) -> float:
    if principal < 0 or annual_rate_pct < 0 or years < 0:
        raise ValueError("inputs must be non-negative")
    return round(principal * annual_rate_pct / 100.0 * years, 2)


def compare_rates(principal: float, years: float, rates_pct: dict[str, float]) -> dict:
    """Return per-bank interest plus best/worst spread in yuan."""
    if not rates_pct:
        raise ValueError("rates_pct must not be empty")
    rows = {name: term_deposit_interest(principal, r, years) for name, r in rates_pct.items()}
    best = max(rows, key=rows.get)
    worst = min(rows, key=rows.get)
    return {
        "principal": principal,
        "years": years,
        "interest_by_bank": rows,
        "best_bank": best,
        "worst_bank": worst,
        "spread_yuan": round(rows[best] - rows[worst], 2),
    }


def hourly_wage(monthly_salary: float, weekly_hours: float) -> float:
    """Monthly hours = weekly_hours * 52 / 12."""
    if monthly_salary < 0 or weekly_hours <= 0:
        raise ValueError("salary must be non-negative and hours positive")
    return round(monthly_salary / (weekly_hours * 52.0 / 12.0), 2)


def workstyle_change(old_salary: float, old_weekly_hours: float,
                     new_salary: float, new_weekly_hours: float) -> dict:
    old_h = hourly_wage(old_salary, old_weekly_hours)
    new_h = hourly_wage(new_salary, new_weekly_hours)
    return {
        "old_hourly": old_h,
        "new_hourly": new_h,
        "hourly_change_pct": round((new_h / old_h - 1.0) * 100.0, 2) if old_h else 0.0,
        "extra_half_days_per_year": round((old_weekly_hours - new_weekly_hours) / 4.0 * 52.0, 1),
    }


if __name__ == "__main__":
    print(compare_rates(100000, 3, {"1.75%": 1.75, "1.60%": 1.60}))
    print(workstyle_change(6000, 40, 6500, 36))
