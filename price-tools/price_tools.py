"""Price comparison tools: unit-price normalization, discount & coupon math.

Stdlib only. Every function is pure and covered by tests in test_price_tools.py.
"""
from __future__ import annotations
import csv, io

UNIT_TO_GRAMS = {"g": 1.0, "克": 1.0, "kg": 1000.0, "千克": 1000.0, "斤": 500.0, "oz": 28.349523125, "lb": 453.59237}

def unit_price_per_500g(price: float, qty: float, unit: str) -> float:
    """Price normalized to per-500g (per 斤). Raises ValueError on bad input."""
    if price < 0 or qty <= 0:
        raise ValueError("price must be >= 0 and qty > 0")
    u = unit.strip().lower()
    if u not in UNIT_TO_GRAMS:
        raise ValueError(f"unknown unit: {unit}")
    grams = qty * UNIT_TO_GRAMS[u]
    return round(price / grams * 500, 2)

def price_per_piece(price: float, pieces: int) -> float:
    if pieces <= 0:
        raise ValueError("pieces must be > 0")
    return round(price / pieces, 2)

def discount_rate(original: float, sale: float) -> float:
    """Fraction saved, e.g. 0.54 for 54% off. Rounded to 4 decimals."""
    if original <= 0:
        raise ValueError("original must be > 0")
    return round((original - sale) / original, 4)

def effective_price(subtotal: float, threshold: float, off: float) -> float:
    """Apply a 满减 coupon once: if subtotal >= threshold, subtract off (floor 0)."""
    if subtotal >= threshold:
        return round(max(subtotal - off, 0.0), 2)
    return round(subtotal, 2)

def rank_offers(offers: list[dict]) -> list[dict]:
    """Rank offers by per-500g unit price ascending.

    Each offer: {name, price, qty, unit}. Adds 'per_500g' and 'rank'.
    """
    ranked = []
    for o in offers:
        item = dict(o)
        item["per_500g"] = unit_price_per_500g(float(o["price"]), float(o["qty"]), str(o["unit"]))
        ranked.append(item)
    ranked.sort(key=lambda x: x["per_500g"])
    for i, item in enumerate(ranked, 1):
        item["rank"] = i
    return ranked

def compare_csv(text: str) -> str:
    """Read offers CSV (name,price,qty,unit) and return a Markdown ranking."""
    rows = list(csv.DictReader(io.StringIO(text)))
    ranked = rank_offers(rows)
    lines = ["| Rank | Offer | Price | Qty | Per 500g |", "|---|---|---|---|---|"]
    for r in ranked:
        lines.append(f"| {r['rank']} | {r['name']} | {float(r['price']):.2f} | {r['qty']}{r['unit']} | {r['per_500g']:.2f} |")
    if ranked:
        best = ranked[0]
        lines.append("")
        lines.append(f"Best unit price: **{best['name']}** at {best['per_500g']:.2f} per 500g.")
    return "\n".join(lines)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "compare":
        print(compare_csv(sys.stdin.read()))
    else:
        print("Usage: python price_tools.py compare < offers.csv")
