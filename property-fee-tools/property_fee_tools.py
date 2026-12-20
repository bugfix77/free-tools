"""Property-management fee math (物业费测算).

All rates, discounts and late-fee terms are user-supplied parameters;
this module only does arithmetic and makes no claim about any city's
or community's official standard.
"""


def _check(area=None, rate=None, months=None):
    if area is not None and area <= 0:
        raise ValueError("area must be positive")
    if rate is not None and rate < 0:
        raise ValueError("rate must be non-negative")
    if months is not None and months <= 0:
        raise ValueError("months must be positive")


def monthly_property_fee(area, rate_per_sqm_month):
    """Monthly fee = chargeable area (sqm) x rate (yuan/sqm/month)."""
    _check(area=area, rate=rate_per_sqm_month)
    return round(area * rate_per_sqm_month, 2)


def annual_property_fee(area, rate_per_sqm_month, months=12, discount=0.0):
    """Fee over `months`, with an optional prepay discount fraction."""
    _check(area=area, rate=rate_per_sqm_month, months=months)
    if not 0 <= discount < 1:
        raise ValueError("discount must be in [0, 1)")
    return round(area * rate_per_sqm_month * months * (1 - discount), 2)


def total_home_fees(area, rate_per_sqm_month, months=12,
                    parking_monthly=0.0, other_monthly=0.0):
    """Property fee plus parking and other monthly charges, itemised."""
    _check(area=area, rate=rate_per_sqm_month, months=months)
    if parking_monthly < 0 or other_monthly < 0:
        raise ValueError("monthly extras must be non-negative")
    prop = round(area * rate_per_sqm_month * months, 2)
    parking = round(parking_monthly * months, 2)
    other = round(other_monthly * months, 2)
    return {"property_fee": prop, "parking": parking, "other": other,
            "total": round(prop + parking + other, 2)}


def vacancy_fee(area, rate_per_sqm_month, months, pay_ratio):
    """Fee for an unoccupied home charged at `pay_ratio` of full rate."""
    _check(area=area, rate=rate_per_sqm_month, months=months)
    if not 0 <= pay_ratio <= 1:
        raise ValueError("pay_ratio must be in [0, 1]")
    full = area * rate_per_sqm_month * months
    due = round(full * pay_ratio, 2)
    return {"full_fee": round(full, 2), "due": due,
            "saved": round(full - due, 2)}


def late_fee(principal, daily_rate, days, cap=None):
    """Late fee = principal x daily rate x days, optionally capped."""
    if principal < 0 or daily_rate < 0 or days < 0:
        raise ValueError("principal, daily_rate and days must be non-negative")
    fee = principal * daily_rate * days
    if cap is not None:
        fee = min(fee, cap)
    fee = round(fee, 2)
    return {"late_fee": fee, "total_due": round(principal + fee, 2)}


def rate_increase_impact(area, old_rate, new_rate, months=12):
    """Extra cost when the per-sqm rate rises from old to new."""
    _check(area=area, months=months)
    if old_rate < 0 or new_rate < 0:
        raise ValueError("rates must be non-negative")
    old = round(area * old_rate * months, 2)
    new = round(area * new_rate * months, 2)
    return {"old_total": old, "new_total": new,
            "extra": round(new - old, 2),
            "extra_per_month": round((new - old) / months, 2)}


def compare_communities(area, rates, months=12):
    """Rank communities by total fee for the same home area."""
    _check(area=area, months=months)
    rows = [{"name": name, "rate": rate,
             "total": round(area * rate * months, 2)}
            for name, rate in rates.items()]
    return sorted(rows, key=lambda r: r["total"])


def fee_per_day(area, rate_per_sqm_month, days_in_month=30):
    """What the monthly fee works out to per day."""
    _check(area=area, rate=rate_per_sqm_month)
    if days_in_month <= 0:
        raise ValueError("days_in_month must be positive")
    return round(area * rate_per_sqm_month / days_in_month, 2)


def prepay_saving(area, rate_per_sqm_month, months, discount):
    """Money saved by prepaying `months` at a discount vs paying monthly."""
    full = annual_property_fee(area, rate_per_sqm_month, months)
    prepaid = annual_property_fee(area, rate_per_sqm_month, months, discount)
    return {"pay_monthly_total": full, "prepaid_total": prepaid,
            "saved": round(full - prepaid, 2)}


if __name__ == "__main__":
    print("100sqm x 2.5 yuan/sqm/month, 12 months:",
          annual_property_fee(100, 2.5))
    print("with parking 300/month:", total_home_fees(100, 2.5, parking_monthly=300))
    print("vacant 6 months at 70%:", vacancy_fee(100, 2.5, 6, 0.7))
    print("rate 2.5 -> 3.0:", rate_increase_impact(100, 2.5, 3.0))
    print("prepay 12 months at 5% off:", prepay_saving(100, 2.5, 12, 0.05))
