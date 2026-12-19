"""Rent-splitting tools: split rent by room area, split utilities by
days present, and compute the smallest set of settle-up transfers.

Pure Python stdlib, no network. Amounts are rounded to cents with the
rounding remainder assigned deterministically so shares always sum to
the total.
"""


def _round_shares(raw, total):
    """Round raw shares to cents; adjust the largest share so the
    rounded shares sum exactly to total (rounded to cents)."""
    total_c = round(total * 100)
    cents = [round(x * 100) for x in raw]
    diff = total_c - sum(cents)
    if cents and diff != 0:
        idx = max(range(len(cents)), key=lambda i: cents[i])
        cents[idx] += diff
    return [c / 100 for c in cents]


def split_rent_by_area(total_rent, areas):
    """Split rent proportional to each room's area.

    areas: dict name -> area (any unit). Returns dict name -> share.
    """
    if total_rent < 0:
        raise ValueError("total_rent must be non-negative")
    if not areas:
        raise ValueError("areas must not be empty")
    if any(a <= 0 for a in areas.values()):
        raise ValueError("areas must be positive")
    names = list(areas)
    total_area = sum(areas.values())
    raw = [total_rent * areas[n] / total_area for n in names]
    return dict(zip(names, _round_shares(raw, total_rent)))


def split_by_days(total, days_present):
    """Split a utility bill proportional to days each person lived
    there during the billing period. days_present: dict name -> days.
    """
    if total < 0:
        raise ValueError("total must be non-negative")
    if not days_present:
        raise ValueError("days_present must not be empty")
    if any(d < 0 for d in days_present.values()):
        raise ValueError("days must be non-negative")
    total_days = sum(days_present.values())
    if total_days == 0:
        raise ValueError("at least one person must have days > 0")
    names = list(days_present)
    raw = [total * days_present[n] / total_days for n in names]
    return dict(zip(names, _round_shares(raw, total)))


def split_evenly(total, names):
    """Split a total evenly among names, cent-exact."""
    if total < 0:
        raise ValueError("total must be non-negative")
    if not names:
        raise ValueError("names must not be empty")
    raw = [total / len(names)] * len(names)
    return dict(zip(names, _round_shares(raw, total)))


def settle_up(paid, owed):
    """Given what each person paid and what each owes, return a list of
    (payer, receiver, amount) transfers that settles everyone with at
    most n-1 transfers (greedy largest-first matching).

    paid/owed: dicts over the same names. Totals must match to the cent.
    """
    names = list(paid)
    if set(paid) != set(owed):
        raise ValueError("paid and owed must cover the same names")
    if round(sum(paid.values()) * 100) != round(sum(owed.values()) * 100):
        raise ValueError("total paid must equal total owed")
    balance = {n: round((paid[n] - owed[n]) * 100) for n in names}  # cents
    creditors = sorted([n for n in names if balance[n] > 0],
                       key=lambda n: -balance[n])
    debtors = sorted([n for n in names if balance[n] < 0],
                     key=lambda n: balance[n])
    transfers = []
    ci = di = 0
    while ci < len(creditors) and di < len(debtors):
        c, d = creditors[ci], debtors[di]
        amount = min(balance[c], -balance[d])
        if amount > 0:
            transfers.append((d, c, amount / 100))
        balance[c] -= amount
        balance[d] += amount
        if balance[c] == 0:
            ci += 1
        if balance[d] == 0:
            di += 1
    return transfers


def monthly_summary(rent, areas, utilities):
    """Combine rent-by-area and evenly split utilities into one table.

    utilities: dict utility_name -> total amount, split evenly.
    Returns dict name -> {"rent": x, "utilities": y, "total": z}.
    """
    rent_shares = split_rent_by_area(rent, areas)
    names = list(areas)
    util_shares = {n: 0.0 for n in names}
    for amount in utilities.values():
        part = split_evenly(amount, names)
        for n in names:
            util_shares[n] = round(util_shares[n] + part[n], 2)
    return {
        n: {
            "rent": rent_shares[n],
            "utilities": util_shares[n],
            "total": round(rent_shares[n] + util_shares[n], 2),
        }
        for n in names
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) >= 2 and sys.argv[1] == "demo":
        areas = {"主卧": 18, "次卧": 12, "小卧": 9}
        summary = monthly_summary(4500, areas, {"水电": 360, "网费": 100})
        for name, row in summary.items():
            print(name, row)
        paid = {"主卧": 4960, "次卧": 0, "小卧": 0}
        owed = {n: r["total"] for n, r in summary.items()}
        print("settle:", settle_up(paid, owed))
    else:
        print("usage: python rent_tools.py demo")
