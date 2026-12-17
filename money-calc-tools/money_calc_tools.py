"""Money calculators: gold price conversion, FX spread cost, pension tax saving.

Stdlib only. Every function is pure and covered by tests in
test_money_calc_tools.py. All rates/prices are user-supplied inputs;
nothing here fetches live market data.
"""
from __future__ import annotations

TROY_OUNCE_GRAMS = 31.1034768  # 1 troy ounce in grams


def london_gold_to_cny_per_gram(usd_per_ounce: float, usd_cny_rate: float) -> float:
    """Convert London gold (USD/troy oz) to CNY per gram at a given USD/CNY rate."""
    if usd_per_ounce < 0 or usd_cny_rate <= 0:
        raise ValueError("usd_per_ounce must be >= 0 and usd_cny_rate > 0")
    return round(usd_per_ounce * usd_cny_rate / TROY_OUNCE_GRAMS, 2)


def gold_premium(brand_price_per_gram: float, raw_price_per_gram: float) -> dict:
    """Brand jewellery premium over raw gold price, per gram and as % of raw."""
    if raw_price_per_gram <= 0 or brand_price_per_gram < 0:
        raise ValueError("raw_price_per_gram must be > 0 and brand price >= 0")
    diff = brand_price_per_gram - raw_price_per_gram
    return {"premium_per_gram": round(diff, 2),
            "premium_pct": round(diff / raw_price_per_gram * 100, 2)}


def gold_cost(grams: float, price_per_gram: float) -> float:
    """Total cost of `grams` of gold at `price_per_gram` (excl. making charges)."""
    if grams < 0 or price_per_gram < 0:
        raise ValueError("grams and price_per_gram must be >= 0")
    return round(grams * price_per_gram, 2)


def recycle_discount(raw_price_per_gram: float, recycle_price_per_gram: float) -> dict:
    """How far a recycle (buy-back) quote sits below the raw gold price."""
    if raw_price_per_gram <= 0 or recycle_price_per_gram < 0:
        raise ValueError("raw_price_per_gram must be > 0 and recycle price >= 0")
    diff = raw_price_per_gram - recycle_price_per_gram
    return {"discount_per_gram": round(diff, 2),
            "discount_pct": round(diff / raw_price_per_gram * 100, 2)}


def fx_cost(amount_foreign: float, bank_sell_rate: float) -> float:
    """CNY cost of buying `amount_foreign` at a bank's sell rate (CNY per unit)."""
    if amount_foreign < 0 or bank_sell_rate <= 0:
        raise ValueError("amount_foreign must be >= 0 and bank_sell_rate > 0")
    return round(amount_foreign * bank_sell_rate, 2)


def fx_spread_cost(amount_foreign: float, central_parity: float,
                   bank_sell_rate: float) -> dict:
    """Extra CNY paid vs central parity, and the spread as % of parity cost."""
    if amount_foreign < 0 or central_parity <= 0 or bank_sell_rate <= 0:
        raise ValueError("amount must be >= 0 and rates > 0")
    parity_cost = amount_foreign * central_parity
    bank_cost = amount_foreign * bank_sell_rate
    extra = bank_cost - parity_cost
    return {"parity_cost": round(parity_cost, 2),
            "bank_cost": round(bank_cost, 2),
            "extra_vs_parity": round(extra, 2),
            "spread_pct": round(extra / parity_cost * 100, 4) if parity_cost else 0.0}


def fx_move_impact(amount_foreign: float, rate: float, move_pct: float) -> float:
    """CNY impact of a `move_pct`% rate move on `amount_foreign` (signed)."""
    if amount_foreign < 0 or rate <= 0:
        raise ValueError("amount_foreign must be >= 0 and rate > 0")
    return round(amount_foreign * rate * move_pct / 100, 2)


def pension_tax_saving(contribution: float, marginal_rate_pct: float,
                       withdrawal_tax_pct: float = 3.0) -> dict:
    """Personal-pension static tax math (China): deduction now vs 3% at withdrawal.

    contribution is capped by the caller at the 12,000 CNY annual limit;
    net saving here deducts withdrawal tax on principal only (excl. returns).
    """
    if contribution < 0 or not (0 <= marginal_rate_pct <= 100):
        raise ValueError("contribution must be >= 0 and rate within 0-100")
    saved_now = contribution * marginal_rate_pct / 100
    withdrawal_tax = contribution * withdrawal_tax_pct / 100
    return {"saved_now": round(saved_now, 2),
            "withdrawal_tax_on_principal": round(withdrawal_tax, 2),
            "net_saving": round(saved_now - withdrawal_tax, 2)}


def hourly_wage(monthly_salary: float, weekly_hours: float) -> float:
    """Hourly wage from monthly salary and weekly hours (52 weeks / 12 months)."""
    if monthly_salary < 0 or weekly_hours <= 0:
        raise ValueError("monthly_salary must be >= 0 and weekly_hours > 0")
    monthly_hours = weekly_hours * 52 / 12
    return round(monthly_salary / monthly_hours, 2)
