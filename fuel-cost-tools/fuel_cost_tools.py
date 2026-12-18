"""Fuel cost calculators: price-adjustment conversion, tank savings, detour break-even.

Stdlib only. Every function is pure and covered by tests in
test_fuel_cost_tools.py. All prices are user-supplied inputs; nothing
here fetches live market data. Density factors are the commonly used
approximations for converting a yuan-per-tonne adjustment into a
yuan-per-litre change (gasoline ~1355 L/tonne, diesel ~1190 L/tonne);
actual retail adjustments are set by the pricing authority and may
differ slightly.
"""
from __future__ import annotations

LITRES_PER_TONNE = {"gasoline": 1355.0, "diesel": 1190.0}


def adjustment_per_litre(adjustment_yuan_per_tonne: float, fuel: str = "gasoline") -> float:
    """Convert a yuan/tonne price adjustment to yuan/litre (signed)."""
    if fuel not in LITRES_PER_TONNE:
        raise ValueError("fuel must be 'gasoline' or 'diesel'")
    return round(adjustment_yuan_per_tonne / LITRES_PER_TONNE[fuel], 3)


def tank_cost(litres: float, price_per_litre: float) -> float:
    """Cost of filling `litres` at `price_per_litre`."""
    if litres < 0 or price_per_litre < 0:
        raise ValueError("litres and price_per_litre must be >= 0")
    return round(litres * price_per_litre, 2)


def adjustment_saving(litres: float, adjustment_yuan_per_tonne: float,
                      fuel: str = "gasoline") -> dict:
    """Saving (positive) or extra cost (negative) on one fill after an adjustment."""
    if litres < 0:
        raise ValueError("litres must be >= 0")
    per_litre = adjustment_yuan_per_tonne / LITRES_PER_TONNE[fuel] \
        if fuel in LITRES_PER_TONNE else None
    if per_litre is None:
        raise ValueError("fuel must be 'gasoline' or 'diesel'")
    delta = -per_litre * litres  # price cut (negative adjustment) => saving
    return {"per_litre_change": round(per_litre, 3),
            "saving": round(delta, 2)}


def monthly_fuel_cost(km_per_month: float, litres_per_100km: float,
                      price_per_litre: float) -> dict:
    """Monthly litres used and cost at a given consumption and price."""
    if km_per_month < 0 or litres_per_100km < 0 or price_per_litre < 0:
        raise ValueError("inputs must be >= 0")
    litres = km_per_month * litres_per_100km / 100.0
    return {"litres": round(litres, 2),
            "cost": round(litres * price_per_litre, 2)}


def detour_break_even(fill_litres: float, price_gap_per_litre: float,
                      litres_per_100km: float, cheap_price_per_litre: float) -> dict:
    """Max extra round-trip km worth driving for a cheaper station.

    The detour is worth it while the fuel burned on the extra km,
    valued at the cheaper station's price, costs less than the
    saving on the fill.
    """
    if fill_litres < 0 or litres_per_100km <= 0 or cheap_price_per_litre <= 0:
        raise ValueError("fill_litres must be >= 0, consumption and price > 0")
    saving = fill_litres * price_gap_per_litre
    cost_per_km = litres_per_100km / 100.0 * cheap_price_per_litre
    max_km = saving / cost_per_km if cost_per_km else 0.0
    return {"saving_yuan": round(saving, 2),
            "detour_cost_per_km": round(cost_per_km, 3),
            "max_detour_km": round(max_km, 1)}


def wait_or_fill_now(litres_needed: float, price_now: float,
                     adjustment_yuan_per_tonne: float,
                     fuel: str = "gasoline") -> dict:
    """Compare filling now vs waiting for an announced adjustment."""
    if litres_needed < 0 or price_now < 0:
        raise ValueError("litres_needed and price_now must be >= 0")
    per_litre = adjustment_per_litre(adjustment_yuan_per_tonne, fuel)
    price_after = round(price_now + per_litre, 3)
    cost_now = tank_cost(litres_needed, price_now)
    cost_after = tank_cost(litres_needed, price_after)
    return {"price_after": price_after,
            "cost_now": cost_now,
            "cost_after": cost_after,
            "saving_by_waiting": round(cost_now - cost_after, 2)}
