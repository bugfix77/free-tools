"""Tests for social_security_tools. Run: python3 -m pytest test_social_security_tools.py -q
(or plain: python3 test_social_security_tools.py)"""
from social_security_tools import (
    minimum_contribution_years,
    contribution_gap,
    total_contribution_months,
    basic_pension,
    personal_account_pension,
    estimate_monthly_pension,
    extra_year_value,
    flexible_worker_payback,
)


def test_minimum_years_buffer_period():
    assert minimum_contribution_years(2025) == 15.0
    assert minimum_contribution_years(2029) == 15.0


def test_minimum_years_ramp():
    assert minimum_contribution_years(2030) == 15.5
    assert minimum_contribution_years(2031) == 16.0
    assert minimum_contribution_years(2035) == 18.0
    assert minimum_contribution_years(2039) == 20.0
    assert minimum_contribution_years(2045) == 20.0


def test_contribution_gap_short():
    r = contribution_gap(12, 2031)
    assert r["required_years"] == 16.0
    assert r["gap_years"] == 4.0
    assert r["meets_minimum"] is False


def test_contribution_gap_met():
    r = contribution_gap(20, 2035)
    assert r["gap_years"] == 0.0
    assert r["meets_minimum"] is True


def test_total_months_single_segment():
    assert total_contribution_months([("202001", "202012")]) == 12


def test_total_months_with_gap():
    # 2015-2019 (60) + 2021-2025 (60), one-year gap in 2020
    assert total_contribution_months(
        [("201501", "201912"), ("202101", "202512")]) == 120


def test_total_months_overlap_merged():
    # overlapping segments must not double-count
    assert total_contribution_months(
        [("202001", "202012"), ("202006", "202105")]) == 17


def test_total_months_bad_segment():
    try:
        total_contribution_months([("202012", "202001")])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_basic_pension_index_1():
    # 8000 x (1+1)/2 x 20 x 1% = 1600
    assert basic_pension(8000, 1.0, 20) == 1600.0


def test_basic_pension_index_06():
    # 8000 x (1+0.6)/2 x 20 x 1% = 1280
    assert basic_pension(8000, 0.6, 20) == 1280.0


def test_personal_account_age_60():
    assert personal_account_pension(139000, 60) == 1000.0


def test_personal_account_age_50():
    assert personal_account_pension(63000, 50) == round(63000 / 195, 2)


def test_personal_account_unknown_age():
    try:
        personal_account_pension(100000, 59)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_estimate_monthly_total():
    r = estimate_monthly_pension(8000, 1.0, 20, 139000, 60)
    assert r["basic_pension"] == 1600.0
    assert r["personal_account_pension"] == 1000.0
    assert r["monthly_total"] == 2600.0


def test_extra_year_value():
    # one more year at index 0.6, base 8000: basic +64/month;
    # +9600 account -> +9600/139 = 69.06/month
    r = extra_year_value(8000, 0.6, 63000, 60, 20, extra_account_per_year=9600)
    assert r["monthly_gain"] == round(64 + 9600 / 139, 2)


def test_flexible_worker_payback():
    r = flexible_worker_payback(800, 100, years=1)
    assert r["total_paid"] == 9600.0
    assert r["payback_months"] == 96.0


def test_flexible_worker_payback_zero_gain():
    assert flexible_worker_payback(800, 0)["payback_months"] is None


if __name__ == "__main__":
    import sys
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception as e:
            failed += 1
            print(f"FAIL {fn.__name__}: {e}")
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
