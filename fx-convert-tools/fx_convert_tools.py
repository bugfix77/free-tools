"""FX conversion cost tools.

Work out what converting money actually costs: the parity (central
rate) amount vs the bank sell-rate amount, the spread you pay over
parity, what a 1% rate move does to your total, splitting a
conversion into batches, and 100-unit quotes (e.g. 100 JPY = x CNY).
Pure Python stdlib, no network. Rates are inputs you supply from
your bank's board and the central parity announcement — nothing
here fetches a live rate. Not financial advice.
"""


def convert(amount, rate):
    """Convert `amount` foreign currency at `rate` CNY per unit."""
    if amount < 0 or rate <= 0:
        raise ValueError("amount must be >= 0 and rate > 0")
    return round(amount * rate, 2)


def convert_100_unit(amount, rate_per_100):
    """Convert using a per-100 quote, e.g. 100 JPY = 4.1495 CNY."""
    if amount < 0 or rate_per_100 <= 0:
        raise ValueError("amount must be >= 0 and rate > 0")
    return round(amount / 100 * rate_per_100, 2)


def spread_cost(amount, parity, bank_sell):
    """Extra CNY paid at the bank sell rate vs the parity rate."""
    return round(convert(amount, bank_sell) - convert(amount, parity), 2)


def swing(amount, rate, pct=1.0):
    """CNY change in the converted total if the rate moves `pct`%."""
    return round(convert(amount, rate) * pct / 100, 2)


def split_batches(amount, batches):
    """Split `amount` into `batches` near-equal batches (last takes remainder)."""
    if batches <= 0:
        raise ValueError("batches must be > 0")
    base = round(amount / batches, 2)
    parts = [base] * batches
    parts[-1] = round(amount - base * (batches - 1), 2)
    return parts


def reverse_convert(cny, rate):
    """Foreign currency you get for `cny` at `rate` CNY per unit."""
    if cny < 0 or rate <= 0:
        raise ValueError("cny must be >= 0 and rate > 0")
    return round(cny / rate, 2)


def effective_rate(cny_paid, amount_received):
    """Effective CNY-per-unit rate from an actual transaction."""
    if amount_received <= 0:
        raise ValueError("amount_received must be > 0")
    return round(cny_paid / amount_received, 4)
