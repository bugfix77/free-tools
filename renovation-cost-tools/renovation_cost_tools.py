"""Home-renovation budget math (装修预算测算).

All unit prices, ratios and quotes are user-supplied parameters; this
module only does arithmetic and makes no claim about any city's or
company's official price standard.
"""


def _check(area=None, rate=None):
    if area is not None and area <= 0:
        raise ValueError("area must be positive")
    if rate is not None and rate < 0:
        raise ValueError("rate must be non-negative")


def total_by_area(area, rate_per_sqm):
    """Rough total = floor area (sqm) x all-in rate (yuan/sqm)."""
    _check(area=area, rate=rate_per_sqm)
    return round(area * rate_per_sqm, 2)


def itemised_budget(items):
    """Sum an itemised quote {name: amount} with each item's share."""
    if not items:
        raise ValueError("items must not be empty")
    for name, amount in items.items():
        if amount < 0:
            raise ValueError(f"amount for {name} must be non-negative")
    total = round(sum(items.values()), 2)
    shares = {name: (round(amount / total * 100, 2) if total else 0.0)
              for name, amount in items.items()}
    biggest = max(items, key=items.get)
    return {"total": total, "shares_pct": shares,
            "biggest_item": biggest, "biggest_amount": round(items[biggest], 2)}


def material_labor_split(total, material_ratio):
    """Split a total into materials vs labour by material share."""
    if total < 0:
        raise ValueError("total must be non-negative")
    if not 0 <= material_ratio <= 1:
        raise ValueError("material_ratio must be in [0, 1]")
    material = round(total * material_ratio, 2)
    return {"material": material, "labor": round(total - material, 2)}


def with_contingency(base_total, contingency_ratio=0.10):
    """Budget including an overrun buffer (增项预备金)."""
    if base_total < 0:
        raise ValueError("base_total must be non-negative")
    if contingency_ratio < 0:
        raise ValueError("contingency_ratio must be non-negative")
    buffer = round(base_total * contingency_ratio, 2)
    return {"base": round(base_total, 2), "buffer": buffer,
            "budget": round(base_total + buffer, 2)}


def overrun_check(quoted_total, actual_total):
    """How far the final bill ran past the original quote."""
    if quoted_total <= 0:
        raise ValueError("quoted_total must be positive")
    if actual_total < 0:
        raise ValueError("actual_total must be non-negative")
    extra = round(actual_total - quoted_total, 2)
    return {"extra": extra,
            "overrun_pct": round(extra / quoted_total * 100, 2)}


def compare_quotes(area, quotes):
    """Rank contractor quotes {name: total} by total and per-sqm cost."""
    _check(area=area)
    if not quotes:
        raise ValueError("quotes must not be empty")
    for name, total in quotes.items():
        if total < 0:
            raise ValueError(f"quote for {name} must be non-negative")
    ranked = sorted(quotes.items(), key=lambda kv: kv[1])
    rows = [{"name": name, "total": round(total, 2),
             "per_sqm": round(total / area, 2)} for name, total in ranked]
    gap = round(ranked[-1][1] - ranked[0][1], 2)
    return {"ranked": rows, "cheapest": ranked[0][0],
            "gap_cheapest_to_priciest": gap}


def stage_payments(total, ratios):
    """Split payment by construction stage, e.g. [0.3, 0.3, 0.35, 0.05]."""
    if total < 0:
        raise ValueError("total must be non-negative")
    if not ratios or any(r < 0 for r in ratios):
        raise ValueError("ratios must be non-empty and non-negative")
    if abs(sum(ratios) - 1.0) > 1e-9:
        raise ValueError("ratios must sum to 1")
    amounts = [round(total * r, 2) for r in ratios]
    amounts[-1] = round(total - sum(amounts[:-1]), 2)
    return amounts
