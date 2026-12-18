"""Electricity cost tools: tiered bills, appliance running costs,
peak/valley shifting savings, and EV charging comparisons.

Pure Python stdlib, no network. All tariffs are inputs you supply;
tier thresholds and prices vary by city and meter type, so pass your
local numbers in. Nothing here fetches or assumes a live tariff.
"""


def tiered_bill(kwh, tiers):
    """Bill under a tiered (ladder) tariff.

    tiers: list of (upper_kwh, price_per_kwh) sorted ascending; use
    None as the last upper bound for the open-ended top tier.
    Returns (total_cost, breakdown) where breakdown is a list of
    (kwh_in_tier, price, cost) per tier actually used.
    """
    if kwh < 0:
        raise ValueError("kwh must be non-negative")
    if not tiers:
        raise ValueError("tiers must not be empty")
    remaining = float(kwh)
    prev_cap = 0.0
    total = 0.0
    breakdown = []
    for cap, price in tiers:
        if remaining <= 0:
            break
        if cap is None:
            used = remaining
        else:
            width = cap - prev_cap
            if width < 0:
                raise ValueError("tier caps must be ascending")
            used = min(remaining, width)
            prev_cap = cap
        if used > 0:
            cost = used * price
            total += cost
            breakdown.append((used, price, cost))
            remaining -= used
    if remaining > 0:
        raise ValueError("tiers do not cover this usage; add an open-ended top tier")
    return total, breakdown


def appliance_monthly_cost(watts, hours_per_day, days_per_month, price_per_kwh):
    """Monthly cost of one appliance. Returns (kwh_per_month, cost)."""
    if watts < 0 or hours_per_day < 0 or days_per_month < 0:
        raise ValueError("inputs must be non-negative")
    kwh = watts / 1000.0 * hours_per_day * days_per_month
    return kwh, kwh * price_per_kwh


def appliance_hourly_cost(watts, price_per_kwh):
    """Cost of running an appliance for one hour, in yuan."""
    if watts < 0:
        raise ValueError("watts must be non-negative")
    return watts / 1000.0 * price_per_kwh


def peak_valley_saving(shiftable_kwh_per_month, peak_price, valley_price):
    """Monthly saving from shifting usage from peak to valley hours."""
    if shiftable_kwh_per_month < 0:
        raise ValueError("kwh must be non-negative")
    return shiftable_kwh_per_month * (peak_price - valley_price)


def ev_charge_cost(kwh_needed, price_per_kwh, charging_efficiency=0.9):
    """Cost to put kwh_needed into an EV battery.

    charging_efficiency: fraction of drawn energy that reaches the
    battery (0-1). Returns (kwh_drawn, cost).
    """
    if not (0 < charging_efficiency <= 1):
        raise ValueError("charging_efficiency must be in (0, 1]")
    if kwh_needed < 0:
        raise ValueError("kwh_needed must be non-negative")
    drawn = kwh_needed / charging_efficiency
    return drawn, drawn * price_per_kwh


def ev_vs_fuel_per_100km(kwh_per_100km, elec_price, litres_per_100km, fuel_price,
                         charging_efficiency=0.9):
    """Compare EV vs fuel-car energy cost per 100 km.

    Returns dict with ev_cost, fuel_cost, saving_per_100km (fuel - ev).
    """
    _, ev_cost = ev_charge_cost(kwh_per_100km, elec_price, charging_efficiency)
    fuel_cost = litres_per_100km * fuel_price
    return {
        "ev_cost": ev_cost,
        "fuel_cost": fuel_cost,
        "saving_per_100km": fuel_cost - ev_cost,
    }


def monthly_saving_from_efficiency(old_watts, new_watts, hours_per_day,
                                   days_per_month, price_per_kwh):
    """Monthly saving from replacing an appliance with a lower-watt one."""
    _, old_cost = appliance_monthly_cost(old_watts, hours_per_day, days_per_month, price_per_kwh)
    _, new_cost = appliance_monthly_cost(new_watts, hours_per_day, days_per_month, price_per_kwh)
    return old_cost - new_cost


def payback_months(price_difference, monthly_saving):
    """Months for an efficiency upgrade to pay back its price premium.
    Returns None if the upgrade never pays back (saving <= 0)."""
    if monthly_saving <= 0:
        return None
    if price_difference <= 0:
        return 0.0
    return price_difference / monthly_saving
