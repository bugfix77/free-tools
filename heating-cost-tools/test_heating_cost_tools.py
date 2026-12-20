"""heating_cost_tools 测试：python3 test_heating_cost_tools.py"""
from heating_cost_tools import (
    season_cost, monthly_equivalent, empty_house_cost, metered_cost,
    compare_heating, insulation_payback, late_fee,
)

passed = 0


def check(name, got, want):
    global passed
    assert got == want, f"{name}: got {got}, want {want}"
    passed += 1


check("season", season_cost(100, 30), 3000.0)
check("season_decimal", season_cost(89.5, 28), 2506.0)
check("monthly", monthly_equivalent(3000, 4),
      {"per_heating_month": 750.0, "per_calendar_month": 250.0})
check("empty", empty_house_cost(100, 30, 0.3),
      {"full": 3000.0, "due": 900.0, "saved": 2100.0})
check("empty_full", empty_house_cost(100, 30, 1.0)["saved"], 0.0)
check("gas", metered_cost(800, 2.6), 2080.0)
check("electric", metered_cost(3600, 0.55), 1980.0)
check("metered_fixed", metered_cost(100, 2.6, fixed_fee=50), 310.0)
cmp_result = compare_heating({"集中供暖": 3000, "燃气壁挂": 2080, "电暖": 1980})
check("cheapest", cmp_result["cheapest"], "电暖")
check("spread", cmp_result["spread"], 1020.0)
check("ranked_first", cmp_result["ranked"][0], ("电暖", 1980.0))
payback = insulation_payback(8000, 600)
check("payback_seasons", payback["seasons"], 13.33)
check("payback_full", payback["full_seasons"], 14)
check("payback_10", payback["saving_10_seasons"], -2000.0)
check("late", late_fee(3000, 0.0003, 60), 54.0)

for bad_call in (
    lambda: season_cost(-1, 30),
    lambda: monthly_equivalent(3000, 0),
    lambda: empty_house_cost(100, 30, 1.5),
    lambda: compare_heating({}),
    lambda: insulation_payback(8000, 0),
):
    try:
        bad_call()
    except ValueError:
        passed += 1
    else:
        raise AssertionError("应抛 ValueError")

print(f"{passed} tests passed")
