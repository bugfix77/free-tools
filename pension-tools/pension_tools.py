"""pension-tools 养老金算账

四个问题一次算清（中国城镇职工基本养老保险口径，估算非官方承诺）：
- 个人账户养老金：账户余额 ÷ 计发月数（50岁195/55岁170/60岁139）
- 基础养老金：(社平工资+本人指数化月均缴费工资)/2 × 缴费年限 × 1%
- 缴费年限缺口：离最低年限（现行15年，2030年起逐步升至20年）还差几年、补缴估算
- 退休收入替代率：预估月养老金 ÷ 退休前月工资

所有金额精确到分。纯标准库，无第三方依赖。参数以参保地社保局公布为准。
"""
from __future__ import annotations

def _round2(x: float) -> float:
    return round(x + 1e-9, 2)

PAYOUT_MONTHS = {50: 195, 55: 170, 60: 139}

def personal_account_pension(balance: float, retire_age: int = 60) -> dict:
    if balance < 0:
        raise ValueError("balance must be >= 0")
    if retire_age not in PAYOUT_MONTHS:
        raise ValueError("retire_age must be one of 50/55/60")
    months = PAYOUT_MONTHS[retire_age]
    monthly = _round2(balance / months)
    return {"balance": _round2(balance), "retire_age": retire_age,
            "payout_months": months, "monthly": monthly}

def basic_pension(avg_wage: float, contribution_index: float, years: float) -> dict:
    if avg_wage < 0 or years < 0:
        raise ValueError("inputs must be >= 0")
    if not (0.6 <= contribution_index <= 3.0):
        raise ValueError("contribution_index must be within 0.6-3.0")
    indexed = avg_wage * contribution_index
    monthly = _round2((avg_wage + indexed) / 2 * years * 0.01)
    return {"avg_wage": _round2(avg_wage), "contribution_index": contribution_index,
            "indexed_wage": _round2(indexed), "years": years, "monthly": monthly}

def total_pension(avg_wage: float, contribution_index: float, years: float,
                  balance: float, retire_age: int = 60) -> dict:
    b = basic_pension(avg_wage, contribution_index, years)
    p = personal_account_pension(balance, retire_age)
    total = _round2(b["monthly"] + p["monthly"])
    return {"basic_monthly": b["monthly"], "personal_monthly": p["monthly"],
            "total_monthly": total, "yearly": _round2(total * 12)}

def years_gap(paid_years: float, required_years: float = 15,
              monthly_base: float = 0.0, rate: float = 0.20) -> dict:
    if paid_years < 0 or required_years < 0 or monthly_base < 0:
        raise ValueError("inputs must be >= 0")
    gap_years = max(0.0, required_years - paid_years)
    gap_months = int(round(gap_years * 12))
    back_pay = _round2(monthly_base * rate * gap_months)
    return {"paid_years": paid_years, "required_years": required_years,
            "gap_years": _round2(gap_years), "gap_months": gap_months,
            "back_pay_estimate": back_pay, "meets_minimum": gap_years == 0}

def replacement_rate(monthly_pension: float, pre_retire_wage: float) -> dict:
    if monthly_pension < 0:
        raise ValueError("monthly_pension must be >= 0")
    if pre_retire_wage <= 0:
        raise ValueError("pre_retire_wage must be > 0")
    ratio = monthly_pension / pre_retire_wage
    return {"monthly_pension": _round2(monthly_pension),
            "pre_retire_wage": _round2(pre_retire_wage),
            "rate_percent": _round2(ratio * 100)}

if __name__ == "__main__":
    print(total_pension(8000, 1.0, 30, 139000, 60))
    print(years_gap(11.5, 15, 5000))
    print(replacement_rate(3800, 8000))
