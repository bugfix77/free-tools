"""Mobile-plan cost math (话费套餐算账).

All plan fees, data allowances and overage rates are user-supplied
parameters; this module only does arithmetic and makes no claim about
any carrier's current pricing.
"""


def _non_negative(name, value):
    if value < 0:
        raise ValueError(f"{name} must be non-negative")


def monthly_cost(monthly_fee, included_gb, used_gb, overage_per_gb=0):
    """Monthly bill: base fee plus data overage beyond the allowance."""
    _non_negative("monthly_fee", monthly_fee)
    _non_negative("included_gb", included_gb)
    _non_negative("used_gb", used_gb)
    _non_negative("overage_per_gb", overage_per_gb)
    over_gb = max(0.0, used_gb - included_gb)
    overage = round(over_gb * overage_per_gb, 2)
    return {"base_fee": round(monthly_fee, 2),
            "over_gb": round(over_gb, 2),
            "overage_fee": overage,
            "total": round(monthly_fee + overage, 2)}


def annual_cost(monthly_total, months=12):
    """Annualise a monthly bill (default 12 months)."""
    _non_negative("monthly_total", monthly_total)
    if months <= 0:
        raise ValueError("months must be positive")
    return round(monthly_total * months, 2)


def unused_data_waste(monthly_fee, included_gb, used_gb):
    """Value of allowance paid for but not used, at the plan's per-GB rate."""
    _non_negative("monthly_fee", monthly_fee)
    if included_gb <= 0:
        raise ValueError("included_gb must be positive")
    _non_negative("used_gb", used_gb)
    unused = max(0.0, included_gb - used_gb)
    per_gb = monthly_fee / included_gb
    return {"unused_gb": round(unused, 2),
            "per_gb_rate": round(per_gb, 2),
            "wasted_value": round(unused * per_gb, 2),
            "usage_pct": round(min(used_gb, included_gb) / included_gb * 100, 2)}


def compare_plans(plans, used_gb):
    """Rank plans {name: (monthly_fee, included_gb, overage_per_gb)} by
    real monthly cost at a given usage level."""
    if not plans:
        raise ValueError("plans must not be empty")
    rows = []
    for name, spec in plans.items():
        fee, included, overage = spec
        result = monthly_cost(fee, included, used_gb, overage)
        rows.append({"name": name, "monthly_total": result["total"],
                     "annual_total": annual_cost(result["total"]),
                     "over_gb": result["over_gb"]})
    rows.sort(key=lambda r: r["monthly_total"])
    gap = round(rows[-1]["monthly_total"] - rows[0]["monthly_total"], 2)
    return {"ranked": rows, "cheapest": rows[0]["name"],
            "monthly_gap": gap, "annual_gap": annual_cost(gap)}


def family_plan_split(total_fee, members):
    """Split a shared family-plan fee across members (equal shares)."""
    _non_negative("total_fee", total_fee)
    if members <= 0:
        raise ValueError("members must be positive")
    per = round(total_fee / members, 2)
    return {"members": members, "per_person_monthly": per,
            "per_person_annual": annual_cost(per)}


def bundle_saving(separate_mobile, separate_broadband, bundle_fee):
    """Saving from bundling mobile + broadband vs buying separately."""
    for name, value in (("separate_mobile", separate_mobile),
                        ("separate_broadband", separate_broadband),
                        ("bundle_fee", bundle_fee)):
        _non_negative(name, value)
    separate = round(separate_mobile + separate_broadband, 2)
    saving = round(separate - bundle_fee, 2)
    return {"separate_total": separate, "bundle_fee": round(bundle_fee, 2),
            "monthly_saving": saving, "annual_saving": round(saving * 12, 2)}


def switch_saving(current_monthly, new_monthly, switch_cost=0):
    """Monthly/annual saving from switching plans and break-even months
    if switching carries a one-off cost (e.g. contract buyout)."""
    _non_negative("current_monthly", current_monthly)
    _non_negative("new_monthly", new_monthly)
    _non_negative("switch_cost", switch_cost)
    saving = round(current_monthly - new_monthly, 2)
    break_even = None
    if saving > 0:
        break_even = round(switch_cost / saving, 2) if switch_cost else 0.0
    return {"monthly_saving": saving,
            "annual_saving": round(saving * 12, 2),
            "break_even_months": break_even}
