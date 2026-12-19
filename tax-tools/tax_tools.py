"""tax-tools 个税算账

四个问题一次算清（中国居民个人综合所得口径，估算非申报依据）：
- 工资薪金个税：累计预扣法下的年应纳税额（七级超额累进）
- 年终奖二选一：单独计税 vs 并入综合所得，哪个省
- 专项附加扣除：子女教育/赡养老人/房贷/房租/继续教育/大病医疗/婴幼儿照护月扣除合计
- 个人养老金节税：缴存抵扣当年个税、领取时3%税、净省多少

所有金额精确到分。纯标准库，无第三方依赖。税率与扣除标准以国家税务总局现行公布为准。
"""
from __future__ import annotations

def _round2(x: float) -> float:
    return round(x + 1e-9, 2)

# 综合所得七级超额累进（年应纳税所得额上限, 税率, 速算扣除数）
BRACKETS = [
    (36000, 0.03, 0),
    (144000, 0.10, 2520),
    (300000, 0.20, 16920),
    (420000, 0.25, 31920),
    (660000, 0.30, 52920),
    (960000, 0.35, 85920),
    (float("inf"), 0.45, 181920),
]

# 年终奖单独计税月换算表（月均上限, 税率, 速算扣除数）
BONUS_BRACKETS = [
    (3000, 0.03, 0),
    (12000, 0.10, 210),
    (25000, 0.20, 1410),
    (35000, 0.25, 2660),
    (55000, 0.30, 4410),
    (80000, 0.35, 7160),
    (float("inf"), 0.45, 15160),
]

def _bracket(taxable: float, table) -> tuple[float, float]:
    for cap, rate, quick in table:
        if taxable <= cap:
            return rate, quick
    return table[-1][1], table[-1][2]

def salary_tax(annual_income: float, social_insurance: float = 0.0,
               special_deductions: float = 0.0, other_deductions: float = 0.0,
               basic_deduction: float = 60000) -> dict:
    """年综合所得个税 = 应纳税所得额 × 税率 − 速算扣除数（下限0）。"""
    if min(annual_income, social_insurance, special_deductions, other_deductions) < 0:
        raise ValueError("inputs must be >= 0")
    taxable = annual_income - basic_deduction - social_insurance - special_deductions - other_deductions
    taxable = max(0.0, taxable)
    rate, quick = _bracket(taxable, BRACKETS)
    tax = _round2(max(0.0, taxable * rate - quick))
    return {"taxable_income": _round2(taxable), "rate": rate, "quick_deduction": quick,
            "tax": tax, "after_tax_income": _round2(annual_income - tax),
            "effective_rate_percent": _round2(tax / annual_income * 100) if annual_income > 0 else 0.0}

def bonus_tax_compare(annual_income_without_bonus: float, bonus: float,
                      social_insurance: float = 0.0, special_deductions: float = 0.0,
                      other_deductions: float = 0.0) -> dict:
    """年终奖单独计税 vs 并入综合所得：返回两法税额与省税较优法。
    单独计税：bonus/12 查月换算表，税额 = bonus×税率−速算扣除数。"""
    if annual_income_without_bonus < 0 or bonus < 0:
        raise ValueError("inputs must be >= 0")
    base = salary_tax(annual_income_without_bonus, social_insurance, special_deductions, other_deductions)
    monthly_avg = bonus / 12
    b_rate, b_quick = _bracket(monthly_avg, BONUS_BRACKETS)
    separate_bonus_tax = _round2(max(0.0, bonus * b_rate - b_quick))
    separate_total = _round2(base["tax"] + separate_bonus_tax)
    merged = salary_tax(annual_income_without_bonus + bonus, social_insurance, special_deductions, other_deductions)
    merged_total = merged["tax"]
    saving = _round2(abs(separate_total - merged_total))
    better = "separate" if separate_total <= merged_total else "merged"
    return {"base_tax": base["tax"], "bonus_rate": b_rate, "separate_bonus_tax": separate_bonus_tax,
            "separate_total_tax": separate_total, "merged_total_tax": merged_total,
            "better": better, "saving": saving}

def special_deductions_monthly(children: int = 0, children_split_half: bool = False,
                               elderly_parents: bool = False, only_child: bool = True,
                               mortgage: bool = False, rent_tier: int = 0,
                               continuing_education: bool = False,
                               infants: int = 0, infants_split_half: bool = False,
                               serious_illness_annual: float = 0.0) -> dict:
    """专项附加扣除月合计（2023年提高后标准）：
    子女教育2000元/孩/月（可50%分摊）、婴幼儿照护2000元/孩/月、赡养老人3000元/月（独生全额、非独生分摊上限1500）、
    住房贷款利息1000元/月、住房租金按城市层级1500/1100/800元/月（rent_tier 1/2/3，0为无）、
    继续教育学历400元/月、大病医疗年80000元限额内据实（月均摊示意）。"""
    if children < 0 or infants < 0 or serious_illness_annual < 0:
        raise ValueError("inputs must be >= 0")
    if rent_tier not in (0, 1, 2, 3):
        raise ValueError("rent_tier must be 0/1/2/3")
    items = {}
    if children:
        v = 2000 * children * (0.5 if children_split_half else 1)
        items["children_education"] = _round2(v)
    if infants:
        v = 2000 * infants * (0.5 if infants_split_half else 1)
        items["infant_care"] = _round2(v)
    if elderly_parents:
        items["elderly_support"] = 3000.0 if only_child else 1500.0
    if mortgage:
        items["mortgage_interest"] = 1000.0
    if rent_tier:
        items["rent"] = {1: 1500.0, 2: 1100.0, 3: 800.0}[rent_tier]
    if continuing_education:
        items["continuing_education"] = 400.0
    if serious_illness_annual:
        items["serious_illness_monthly_avg"] = _round2(min(serious_illness_annual, 80000) / 12)
    monthly = _round2(sum(items.values()))
    return {"items": items, "monthly_total": monthly, "annual_total": _round2(monthly * 12)}

def pension_saving(contribution: float, marginal_rate: float,
                   withdrawal_tax_rate: float = 0.03) -> dict:
    """个人养老金节税：缴存额在当年税前扣除（上限12000元/年），领取时按3%单独计税。
    净省 = 当年抵扣税额 − 领取税额（不计投资收益与时间价值）。"""
    if contribution < 0:
        raise ValueError("contribution must be >= 0")
    if not (0 <= marginal_rate <= 0.45):
        raise ValueError("marginal_rate must be within 0-0.45")
    deductible = min(contribution, 12000.0)
    saved_now = _round2(deductible * marginal_rate)
    tax_later = _round2(contribution * withdrawal_tax_rate)
    return {"contribution": _round2(contribution), "deductible": _round2(deductible),
            "marginal_rate": marginal_rate, "saved_now": saved_now,
            "tax_on_withdrawal": tax_later, "net_saving": _round2(saved_now - tax_later)}

if __name__ == "__main__":
    print(salary_tax(240000, 30000, 36000))
    print(bonus_tax_compare(240000, 50000, 30000, 36000))
    print(special_deductions_monthly(children=1, elderly_parents=True, mortgage=True))
    print(pension_saving(12000, 0.20))
