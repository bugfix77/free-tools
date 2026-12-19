"""Deposit interest calculator tools.

Work out what a deposit actually earns before you roll it over:
simple term-deposit interest, the cash cost of a rate cut, 3-year
vs 5-year term comparison, how far you are from a certificate-of-
deposit threshold, early-withdrawal loss at the demand rate, and
the deposit-insurance cap check. Pure Python stdlib, no network.
Rates are inputs you supply from your bank's posted board — nothing
here fetches a live rate. Not financial advice.
"""


def simple_interest(principal, rate_pct, years):
    """Interest on a term deposit: principal * rate% * years."""
    if principal < 0 or rate_pct < 0 or years <= 0:
        raise ValueError("principal/rate must be >= 0 and years > 0")
    return round(principal * rate_pct / 100 * years, 2)


def maturity_total(principal, rate_pct, years):
    """Principal plus interest at maturity."""
    return round(principal + simple_interest(principal, rate_pct, years), 2)


def rate_cut_cost(principal, old_rate_pct, new_rate_pct, years):
    """Interest lost when the rate drops from old to new."""
    return round(
        simple_interest(principal, old_rate_pct, years)
        - simple_interest(principal, new_rate_pct, years),
        2,
    )


def compare_terms(principal, options):
    """Rank (label, rate_pct, years) options by interest earned.

    Returns a list of (label, interest) sorted best-first.
    """
    ranked = [
        (label, simple_interest(principal, rate, years))
        for label, rate, years in options
    ]
    return sorted(ranked, key=lambda item: item[1], reverse=True)


def annualized_return(principal, interest, years):
    """Annualized simple return % implied by a total interest amount."""
    if principal <= 0 or years <= 0:
        raise ValueError("principal and years must be > 0")
    return round(interest / principal / years * 100, 4)


def threshold_gap(principal, threshold):
    """Extra cash needed to reach a minimum subscription threshold."""
    if threshold <= 0:
        raise ValueError("threshold must be > 0")
    return round(max(0.0, threshold - principal), 2)


def early_withdrawal_loss(principal, term_rate_pct, demand_rate_pct, held_years):
    """Interest given up if you break a term deposit early.

    Early withdrawal is typically paid at the demand-deposit rate
    for the time held, instead of the term rate.
    """
    return round(
        simple_interest(principal, term_rate_pct, held_years)
        - simple_interest(principal, demand_rate_pct, held_years),
        2,
    )


def daily_yield_interest(principal, per_10000_yield, days):
    """Interest from a money-market style per-10,000 daily yield."""
    if principal < 0 or per_10000_yield < 0 or days <= 0:
        raise ValueError("principal/yield must be >= 0 and days > 0")
    return round(principal / 10000 * per_10000_yield * days, 2)


def insurance_overage(total_at_bank, cap=500000):
    """Amount above the deposit-insurance cap at a single bank."""
    if cap <= 0:
        raise ValueError("cap must be > 0")
    return round(max(0.0, total_at_bank - cap), 2)


def split_across_banks(total, cap=500000):
    """Split a total into per-bank amounts that each stay within cap."""
    if total < 0 or cap <= 0:
        raise ValueError("total must be >= 0 and cap > 0")
    parts = []
    remaining = round(total, 2)
    while remaining > cap:
        parts.append(round(cap, 2))
        remaining = round(remaining - cap, 2)
    if remaining > 0 or not parts:
        parts.append(remaining)
    return parts
