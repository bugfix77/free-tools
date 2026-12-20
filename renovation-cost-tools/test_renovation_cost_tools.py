"""Tests for renovation_cost_tools. Run: python3 test_renovation_cost_tools.py"""
from renovation_cost_tools import (
    total_by_area, itemised_budget, material_labor_split,
    with_contingency, overrun_check, compare_quotes, stage_payments,
)

passed = 0


def check(actual, expected, label):
    global passed
    assert actual == expected, f"{label}: {actual} != {expected}"
    passed += 1


def check_raises(fn, label):
    global passed
    try:
        fn()
    except ValueError:
        passed += 1
        return
    raise AssertionError(f"{label}: expected ValueError")


check(total_by_area(100, 1500), 150000.0, "area total")
check(total_by_area(89.5, 1200), 107400.0, "area total decimal")
check_raises(lambda: total_by_area(0, 1500), "zero area")
check_raises(lambda: total_by_area(100, -1), "negative rate")

budget = itemised_budget({"水电": 18000, "泥瓦": 32000, "木工": 25000,
                          "油漆": 15000, "主材": 60000})
check(budget["total"], 150000.0, "itemised total")
check(budget["biggest_item"], "主材", "biggest item")
check(budget["shares_pct"]["主材"], 40.0, "main material share")
check(budget["shares_pct"]["水电"], 12.0, "plumbing share")
check_raises(lambda: itemised_budget({}), "empty items")
check_raises(lambda: itemised_budget({"x": -5}), "negative item")

split = material_labor_split(150000, 0.6)
check(split, {"material": 90000.0, "labor": 60000.0}, "material/labor 60/40")
check(material_labor_split(100000, 0.5)["labor"], 50000.0, "even split")
check_raises(lambda: material_labor_split(100000, 1.2), "ratio > 1")

buf = with_contingency(150000)
check(buf, {"base": 150000.0, "buffer": 15000.0, "budget": 165000.0},
      "default 10% buffer")
check(with_contingency(150000, 0.15)["budget"], 172500.0, "15% buffer")

over = overrun_check(150000, 172500)
check(over, {"extra": 22500.0, "overrun_pct": 15.0}, "overrun 15%")
check(overrun_check(150000, 150000)["overrun_pct"], 0.0, "no overrun")
check_raises(lambda: overrun_check(0, 100), "zero quote")

cmp_ = compare_quotes(100, {"A公司": 165000, "B公司": 150000, "C公司": 158000})
check(cmp_["cheapest"], "B公司", "cheapest quote")
check(cmp_["gap_cheapest_to_priciest"], 15000.0, "quote gap")
check(cmp_["ranked"][0]["per_sqm"], 1500.0, "cheapest per sqm")
check_raises(lambda: compare_quotes(100, {}), "empty quotes")

check(stage_payments(150000, [0.3, 0.3, 0.35, 0.05]),
      [45000.0, 45000.0, 52500.0, 7500.0], "stage payments")
check(sum(stage_payments(99999, [0.3, 0.3, 0.4])), 99999.0,
      "stage payments sum to total")
check_raises(lambda: stage_payments(150000, [0.3, 0.3]), "ratios not 1")

print(f"All {passed} tests passed.")
