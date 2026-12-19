"""Water, gas and heating cost tools (stdlib only, no network).

All tariffs are inputs you supply: ladder thresholds, unit prices,
sewage fees and heating rates vary by city and meter type, so pass
your local numbers in. Nothing here assumes a live tariff.

Functions
---------
tiered_bill(amount, tiers)          Ladder (tiered) bill with breakdown.
water_bill(tons, tiers, sewage_per_ton, resource_per_ton)
                                    Water bill incl. sewage/resource fees.
gas_bill(cubic_meters, tiers)       Natural-gas ladder bill.
leak_cost(drips_per_minute, ...)    What a dripping tap costs per month.
heating_cost(area_m2, rate, months) Area-based heating season cost.
heating_per_day(area_m2, rate, days)
boiler_gas_cost(...)                Gas boiler heating cost estimate.
shower_cost(...)                    One shower: water + gas heating.
compare_tiers(amount, tiers_a, tiers_b)
                                    Same usage under two ladders.
"""


def _check_tiers(tiers):
    if not tiers:
        raise ValueError("tiers must not be empty")
    prev = 0
    for limit, price in tiers:
        if price < 0:
            raise ValueError("tier price must be >= 0")
        if limit is not None:
            if limit <= prev:
                raise ValueError("tier limits must increase")
            prev = limit
    if tiers[-1][0] is not None:
        raise ValueError("last tier limit must be None (open-ended)")


def tiered_bill(amount, tiers):
    """Price `amount` under a ladder tariff.

    tiers: list of (upper_limit, unit_price); last limit must be None.
    Returns dict(total, breakdown=[(tier_index, qty, price, subtotal)]).
    """
    if amount < 0:
        raise ValueError("amount must be >= 0")
    _check_tiers(tiers)
    breakdown = []
    remaining = amount
    lower = 0
    total = 0.0
    for i, (limit, price) in enumerate(tiers):
        if remaining <= 0:
            break
        capacity = remaining if limit is None else min(remaining, limit - lower)
        qty = capacity
        subtotal = round(qty * price, 4)
        breakdown.append((i, qty, price, subtotal))
        total += subtotal
        remaining -= qty
        if limit is not None:
            lower = limit
    return {"total": round(total, 2), "breakdown": breakdown}


def water_bill(tons, tiers, sewage_per_ton=0.0, resource_per_ton=0.0):
    """Monthly water bill: ladder water price + sewage + resource fees."""
    if tons < 0 or sewage_per_ton < 0 or resource_per_ton < 0:
        raise ValueError("inputs must be >= 0")
    base = tiered_bill(tons, tiers)
    sewage = round(tons * sewage_per_ton, 2)
    resource = round(tons * resource_per_ton, 2)
    return {
        "water": base["total"],
        "sewage": sewage,
        "resource": resource,
        "total": round(base["total"] + sewage + resource, 2),
        "breakdown": base["breakdown"],
    }


def gas_bill(cubic_meters, tiers):
    """Natural-gas ladder bill for `cubic_meters` m^3."""
    return tiered_bill(cubic_meters, tiers)


def leak_cost(drips_per_minute, price_per_ton, ml_per_drip=0.25, days=30):
    """Monthly cost of a dripping tap.

    Default drip volume 0.25 ml is a common rule of thumb; pass your
    own measured value for a tighter estimate.
    """
    if drips_per_minute < 0 or price_per_ton < 0 or ml_per_drip <= 0 or days <= 0:
        raise ValueError("invalid input")
    ml = drips_per_minute * ml_per_drip * 60 * 24 * days
    tons = ml / 1_000_000
    return {"tons": round(tons, 4), "cost": round(tons * price_per_ton, 2)}


def heating_cost(area_m2, rate_per_m2_month, months):
    """Area-based heating cost for a season (rate per m^2 per month)."""
    if area_m2 <= 0 or rate_per_m2_month < 0 or months <= 0:
        raise ValueError("invalid input")
    return round(area_m2 * rate_per_m2_month * months, 2)


def heating_per_day(area_m2, rate_per_m2_month, days_in_month=30):
    """Daily heating cost at an area-based monthly rate."""
    if area_m2 <= 0 or rate_per_m2_month < 0 or days_in_month <= 0:
        raise ValueError("invalid input")
    return round(area_m2 * rate_per_m2_month / days_in_month, 2)


def boiler_gas_cost(area_m2, watts_per_m2, hours_per_day, days,
                    gas_price_per_m3, efficiency=0.9, kwh_per_m3=10.0):
    """Estimate gas-boiler heating cost.

    Heat demand = area * watts_per_m2 * hours * days (kWh thermal).
    Gas use = demand / (kwh_per_m3 * efficiency).
    """
    if area_m2 <= 0 or watts_per_m2 <= 0 or hours_per_day <= 0 or days <= 0:
        raise ValueError("invalid input")
    if gas_price_per_m3 < 0 or not (0 < efficiency <= 1) or kwh_per_m3 <= 0:
        raise ValueError("invalid input")
    kwh = area_m2 * watts_per_m2 * hours_per_day * days / 1000
    m3 = kwh / (kwh_per_m3 * efficiency)
    return {"kwh_thermal": round(kwh, 2), "gas_m3": round(m3, 2),
            "cost": round(m3 * gas_price_per_m3, 2)}


def shower_cost(liters, cold_c, hot_c, water_price_per_ton,
                gas_price_per_m3, efficiency=0.85, kwh_per_m3=10.0):
    """Cost of one shower: water volume + gas to heat it.

    Heating energy: 1 liter * 1 degC = 0.001163 kWh.
    """
    if liters <= 0 or hot_c <= cold_c:
        raise ValueError("invalid input")
    if water_price_per_ton < 0 or gas_price_per_m3 < 0 or not (0 < efficiency <= 1):
        raise ValueError("invalid input")
    kwh = liters * (hot_c - cold_c) * 0.001163
    m3 = kwh / (kwh_per_m3 * efficiency)
    water = liters / 1000 * water_price_per_ton
    gas = m3 * gas_price_per_m3
    return {"water_cost": round(water, 3), "gas_m3": round(m3, 4),
            "gas_cost": round(gas, 3), "total": round(water + gas, 3)}


def compare_tiers(amount, tiers_a, tiers_b):
    """Same usage under two ladders; returns both totals and the saving."""
    a = tiered_bill(amount, tiers_a)["total"]
    b = tiered_bill(amount, tiers_b)["total"]
    return {"a": a, "b": b, "saving_b_vs_a": round(a - b, 2)}


if __name__ == "__main__":
    water_tiers = [(20, 2.8), (30, 4.2), (None, 5.6)]
    print(water_bill(25, water_tiers, sewage_per_ton=1.2))
    print(gas_bill(120, [(100, 2.6), (None, 3.1)]))
    print(leak_cost(60, 4.0))
    print(heating_cost(100, 5.5, 4))
    print(boiler_gas_cost(100, 60, 12, 30, 2.8))
    print(shower_cost(60, 10, 40, 4.0, 2.8))
