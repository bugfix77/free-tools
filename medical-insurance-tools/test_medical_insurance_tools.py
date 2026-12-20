from medical_insurance_tools import (reimbursement, tiered_reimbursement,
    critical_illness_secondary, full_bill, compare_plans, annual_premium_value)

def approx(a,b): return abs(a-b) < 0.01
r = reimbursement(50000, 5000, 1000, 0.85)
assert approx(r["eligible"],44000) and approx(r["reimbursed"],37400)
assert approx(r["out_of_pocket"],12600) and approx(r["effective_ratio"],0.748)
r = reimbursement(3000, 300, 500, 0.7)
assert approx(r["reimbursed"],1540) and approx(r["out_of_pocket"],1460)
assert reimbursement(800, 0, 1000, 0.8)["reimbursed"] == 0
assert reimbursement(100000, 0, 0, 0.9, cap=60000)["reimbursed"] == 60000
assert reimbursement(0)["effective_ratio"] == 0
t = tiered_reimbursement(30000, [(10000,0.8),(None,0.9)], deductible=0)
assert approx(t["reimbursed"], 8000+18000)
t = tiered_reimbursement(5000, [(10000,0.8),(None,0.9)])
assert approx(t["reimbursed"],4000)
s = critical_illness_secondary(12600, 10000, 0.6)
assert approx(s["secondary_paid"],1560) and approx(s["final_out_of_pocket"],11040)
assert critical_illness_secondary(8000,10000,0.6)["secondary_paid"] == 0
f = full_bill(50000,5000,1000,0.85,critical_threshold=10000,critical_ratio=0.6)
assert approx(f["total_reimbursed"],38960) and approx(f["final_out_of_pocket"],11040)
assert approx(f["effective_ratio"],0.7792)
f2 = full_bill(50000,5000,1000,0.85)
assert f2["secondary_paid"] == 0 and approx(f2["final_out_of_pocket"],12600)
c = compare_plans(20000, {"A":(800,0.85,None),"B":(1500,0.65,None)}, 2000)
assert approx(c["A"]["reimbursed"],14620) and approx(c["B"]["reimbursed"],10725)
assert c["A"]["out_of_pocket"] < c["B"]["out_of_pocket"]
v = annual_premium_value(400, [1540, 0])
assert v["net"] == 1140
for bad in [lambda: reimbursement(-1), lambda: reimbursement(100,200),
            lambda: reimbursement(100,0,0,1.5),
            lambda: critical_illness_secondary(100,0,2)]:
    try:
        bad(); raise AssertionError("should raise")
    except ValueError:
        pass
print("18 tests passed")
