"""Tests for loan_tools. Run: python3 -m pytest test_loan_tools.py -q
or: python3 test_loan_tools.py"""
import loan_tools as lt


def test_monthly_rate():
    assert abs(lt.monthly_rate(3.6) - 0.003) < 1e-12
    assert lt.monthly_rate(0) == 0.0


def test_equal_installment_zero_rate():
    assert lt.equal_installment_payment(120000, 0, 12) == 10000.0


def test_equal_installment_known_value():
    # 1,000,000 CNY, 3.6%/yr, 360 months -> 4546.45/month (standard annuity)
    assert lt.equal_installment_payment(1000000, 3.6, 360) == 4546.45


def test_equal_installment_summary_consistency():
    s = lt.equal_installment_summary(1000000, 3.6, 360)
    assert s["total_paid"] == round(s["monthly_payment"] * 360, 2)
    assert s["total_interest"] == round(s["total_paid"] - 1000000, 2)
    assert s["total_interest"] > 0


def test_equal_principal_first_and_last():
    s = lt.equal_principal_summary(120000, 12.0, 12)
    # principal part 10000; first interest 1200; last interest 100
    assert s["first_payment"] == 11200.0
    assert s["last_payment"] == 10100.0
    assert s["total_interest"] == 7800.0


def test_equal_principal_schedule_balance_ends_zero():
    rows = lt.equal_principal_schedule(50000, 6.0, 10)
    assert len(rows) == 10
    assert rows[-1]["balance_after"] == 0.0
    payments = [r["payment"] for r in rows]
    assert payments == sorted(payments, reverse=True)


def test_compare_repayment_equal_principal_saves_interest():
    c = lt.compare_repayment(1000000, 3.6, 360)
    assert c["interest_saved_by_equal_principal"] > 0
    assert c["first_month_extra_for_equal_principal"] > 0
    assert (c["equal_principal"]["total_interest"]
            < c["equal_installment"]["total_interest"])


def test_remaining_balance_bounds():
    assert lt.remaining_balance_equal_installment(100000, 5.0, 120, 0) == 100000.0
    end = lt.remaining_balance_equal_installment(100000, 5.0, 120, 120)
    assert end < 1.0  # fully repaid (rounding residue only)


def test_prepayment_reduce_payment_saves_interest():
    r = lt.prepayment_savings(1000000, 3.6, 360, 36, 100000, mode="reduce_payment")
    assert r["interest_saved"] > 0
    assert r["months_saved"] == 0
    assert r["new_monthly_payment"] < 4546.45


def test_prepayment_shorten_term_saves_months_and_interest():
    r = lt.prepayment_savings(1000000, 3.6, 360, 36, 100000, mode="shorten_term")
    assert r["months_saved"] > 0
    assert r["interest_saved"] > 0
    assert r["new_monthly_payment"] == 4546.45


def test_prepayment_shorten_saves_more_than_reduce():
    a = lt.prepayment_savings(1000000, 3.6, 360, 36, 100000, mode="shorten_term")
    b = lt.prepayment_savings(1000000, 3.6, 360, 36, 100000, mode="reduce_payment")
    assert a["interest_saved"] > b["interest_saved"]


def test_rate_cut_saving():
    r = lt.rate_cut_saving(1000000, 4.2, 3.6, 360)
    assert r["monthly_saving"] > 0
    assert r["total_interest_saving"] > 0
    assert r["new_monthly_payment"] == 4546.45


def test_invalid_inputs_raise():
    for fn in (lambda: lt.equal_installment_payment(0, 3.6, 12),
               lambda: lt.equal_installment_payment(1000, -1, 12),
               lambda: lt.equal_principal_schedule(1000, 3.6, 0),
               lambda: lt.prepayment_savings(1000, 3.6, 12, 1, 999999),
               lambda: lt.prepayment_savings(1000, 3.6, 12, 1, 10, mode="bad")):
        try:
            fn()
        except ValueError:
            continue
        raise AssertionError("expected ValueError")


if __name__ == "__main__":
    import sys
    fns = [(n, f) for n, f in sorted(globals().items())
           if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in fns:
        try:
            fn()
            print(f"PASS {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
    print(f"{len(fns) - failed}/{len(fns)} passed")
    sys.exit(1 if failed else 0)
