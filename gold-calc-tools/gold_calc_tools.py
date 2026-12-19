"""Gold price calculator tools.

Turn a headline gold price into money you can picture: convert
USD/oz to CNY/gram, value a holding, see what the buy/sell spread
really costs, work out the break-even price after a recycling
discount, strip the jewellery premium down to a per-gram markup,
convert karat jewellery to pure-gold equivalent, and average a
monthly gram-buying plan. Pure Python stdlib, no network. Prices
and exchange rates are inputs you supply — nothing here fetches a
live quote. Not financial advice.
"""

TROY_OUNCE_GRAMS = 31.1034768


def _require_positive(name, value):
    if value <= 0:
        raise ValueError(f"{name} must be > 0")


def ounce_to_gram(ounces):
    """Convert troy ounces to grams."""
    if ounces < 0:
        raise ValueError("ounces must be >= 0")
    return round(ounces * TROY_OUNCE_GRAMS, 4)


def gram_to_ounce(grams):
    """Convert grams to troy ounces."""
    if grams < 0:
        raise ValueError("grams must be >= 0")
    return round(grams / TROY_OUNCE_GRAMS, 6)


def usd_oz_to_cny_gram(usd_per_oz, usd_cny):
    """Convert a USD-per-ounce quote to CNY per gram."""
    _require_positive("usd_per_oz", usd_per_oz)
    _require_positive("usd_cny", usd_cny)
    return round(usd_per_oz * usd_cny / TROY_OUNCE_GRAMS, 2)


def cny_gram_to_usd_oz(cny_per_gram, usd_cny):
    """Convert a CNY-per-gram quote back to USD per ounce."""
    _require_positive("cny_per_gram", cny_per_gram)
    _require_positive("usd_cny", usd_cny)
    return round(cny_per_gram * TROY_OUNCE_GRAMS / usd_cny, 2)


def gold_value(weight_g, price_per_g):
    """Value of a holding at a given per-gram price."""
    if weight_g < 0 or price_per_g < 0:
        raise ValueError("weight/price must be >= 0")
    return round(weight_g * price_per_g, 2)


def buy_sell_spread_cost(weight_g, buy_price_per_g, sell_price_per_g):
    """Cash lost to the spread if you buy and sell at these prices.

    Returns (spread_per_g, total_cost). Positive when the sell
    price is below the buy price, as it normally is at a counter.
    """
    if weight_g < 0:
        raise ValueError("weight_g must be >= 0")
    spread = round(buy_price_per_g - sell_price_per_g, 2)
    return spread, round(spread * weight_g, 2)


def breakeven_rise_pct(buy_price_per_g, sell_discount_pct):
    """How far the spot price must rise (%) for a resale to break even.

    You buy at buy_price_per_g; the shop buys back at spot minus
    sell_discount_pct. Break-even spot = buy / (1 - discount).
    """
    _require_positive("buy_price_per_g", buy_price_per_g)
    if not 0 <= sell_discount_pct < 100:
        raise ValueError("sell_discount_pct must be in [0, 100)")
    breakeven_spot = buy_price_per_g / (1 - sell_discount_pct / 100)
    return round((breakeven_spot / buy_price_per_g - 1) * 100, 4)


def jewelry_premium_pct(jewelry_price_per_g, spot_per_g):
    """Premium (%) of a jewellery per-gram price over spot gold."""
    _require_positive("spot_per_g", spot_per_g)
    if jewelry_price_per_g < 0:
        raise ValueError("jewelry_price_per_g must be >= 0")
    return round((jewelry_price_per_g / spot_per_g - 1) * 100, 2)


def pure_gold_equivalent(weight_g, karat):
    """Pure-gold grams contained in karat jewellery (24K = pure)."""
    if weight_g < 0:
        raise ValueError("weight_g must be >= 0")
    if not 0 < karat <= 24:
        raise ValueError("karat must be in (0, 24]")
    return round(weight_g * karat / 24, 4)


def recycle_value(weight_g, karat, spot_per_g, recycle_discount_pct):
    """What a recycler pays: pure content x spot x (1 - discount)."""
    if not 0 <= recycle_discount_pct < 100:
        raise ValueError("recycle_discount_pct must be in [0, 100)")
    pure = pure_gold_equivalent(weight_g, karat)
    return round(pure * spot_per_g * (1 - recycle_discount_pct / 100), 2)


def monthly_gold_plan(monthly_amount, prices_per_g):
    """Accumulate grams buying a fixed cash amount each month.

    Returns (total_grams, average_cost_per_g, total_spent).
    """
    _require_positive("monthly_amount", monthly_amount)
    if not prices_per_g:
        raise ValueError("prices_per_g must not be empty")
    total_grams = 0.0
    for price in prices_per_g:
        _require_positive("price", price)
        total_grams += monthly_amount / price
    total_spent = round(monthly_amount * len(prices_per_g), 2)
    avg_cost = round(total_spent / total_grams, 2)
    return round(total_grams, 4), avg_cost, total_spent


def price_change_pct(old_price, new_price):
    """Percentage move from old to new price."""
    _require_positive("old_price", old_price)
    if new_price < 0:
        raise ValueError("new_price must be >= 0")
    return round((new_price / old_price - 1) * 100, 4)


def holding_gain(weight_g, buy_price_per_g, current_price_per_g):
    """Paper gain/loss on a holding: (gain_cash, gain_pct)."""
    if weight_g < 0:
        raise ValueError("weight_g must be >= 0")
    _require_positive("buy_price_per_g", buy_price_per_g)
    gain = round(weight_g * (current_price_per_g - buy_price_per_g), 2)
    return gain, price_change_pct(buy_price_per_g, current_price_per_g)
