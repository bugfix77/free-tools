"""medical-cost-tools 医保算账

四笔医保账一次算清（估算口径，实际以参保地医保局现行政策与结算单为准）：
- 住院报销估算：总费用先扣自费部分与起付线，再按比例报销、封顶线内封顶
- 门诊统筹估算：普通门诊起付线、报销比例与年度限额
- 异地就医对比：同一笔费用本地 vs 异地（未备案比例下调）自付差多少
- 商业医疗险理赔估算：医保报销后剩余费用扣免赔额、按赔付比例赔多少

所有金额精确到分。纯标准库，无第三方依赖。
各地起付线、报销比例、封顶线不同，本工具把它们做成参数，默认值为常见档位示例。
"""
from __future__ import annotations


def _round2(x: float) -> float:
    return round(x + 1e-9, 2)


def _check_nonneg(**kw: float) -> None:
    for name, value in kw.items():
        if value < 0:
            raise ValueError(f"{name} 不能为负数")


def _check_rate(name: str, rate: float) -> None:
    if not 0 <= rate <= 1:
        raise ValueError(f"{name} 必须在 0 到 1 之间")


def inpatient_reimburse(
    total_cost: float,
    self_pay_items: float = 0.0,
    deductible: float = 800.0,
    rate: float = 0.80,
    cap: float = 300000.0,
) -> dict:
    """住院报销估算。

    可报销基数 = 总费用 − 自费项目（目录外药品/耗材等）− 起付线；
    医保支付 = min(基数 × 报销比例, 年度封顶线)。
    返回医保支付、自付合计与实际报销比例（医保支付/总费用）。
    """
    _check_nonneg(total_cost=total_cost, self_pay_items=self_pay_items,
                  deductible=deductible, cap=cap)
    _check_rate("rate", rate)
    if self_pay_items > total_cost:
        raise ValueError("self_pay_items 不能大于 total_cost")
    base = max(total_cost - self_pay_items - deductible, 0.0)
    paid = min(base * rate, cap)
    paid = _round2(paid)
    out_of_pocket = _round2(total_cost - paid)
    return {
        "total_cost": _round2(total_cost),
        "self_pay_items": _round2(self_pay_items),
        "deductible": _round2(deductible),
        "reimbursable_base": _round2(base),
        "insurance_paid": paid,
        "out_of_pocket": out_of_pocket,
        "effective_rate": _round2(paid / total_cost) if total_cost else 0.0,
    }


def outpatient_reimburse(
    total_cost: float,
    deductible: float = 100.0,
    rate: float = 0.60,
    annual_limit: float = 3000.0,
    already_used: float = 0.0,
) -> dict:
    """普通门诊统筹估算（年度累计口径）。

    本次可报 = min(max(总费用 − 起付线, 0) × 比例, 年度限额 − 已用额度)。
    """
    _check_nonneg(total_cost=total_cost, deductible=deductible,
                  annual_limit=annual_limit, already_used=already_used)
    _check_rate("rate", rate)
    remaining_limit = max(annual_limit - already_used, 0.0)
    base = max(total_cost - deductible, 0.0)
    paid = _round2(min(base * rate, remaining_limit))
    return {
        "total_cost": _round2(total_cost),
        "insurance_paid": paid,
        "out_of_pocket": _round2(total_cost - paid),
        "remaining_limit_after": _round2(remaining_limit - paid),
    }


def cross_region_compare(
    total_cost: float,
    self_pay_items: float = 0.0,
    deductible: float = 800.0,
    local_rate: float = 0.80,
    cross_rate: float = 0.60,
    cap: float = 300000.0,
) -> dict:
    """异地就医对比：同一笔住院费用，本地就医 vs 异地就医（备案/未备案比例）自付差。

    cross_rate 传备案后比例即为备案口径，传下调后比例即为未备案口径。
    """
    local = inpatient_reimburse(total_cost, self_pay_items, deductible, local_rate, cap)
    cross = inpatient_reimburse(total_cost, self_pay_items, deductible, cross_rate, cap)
    return {
        "local_out_of_pocket": local["out_of_pocket"],
        "cross_out_of_pocket": cross["out_of_pocket"],
        "extra_cost_cross": _round2(cross["out_of_pocket"] - local["out_of_pocket"]),
        "local_insurance_paid": local["insurance_paid"],
        "cross_insurance_paid": cross["insurance_paid"],
    }


def commercial_claim(
    out_of_pocket_after_insurance: float,
    deductible: float = 10000.0,
    rate: float = 1.0,
    limit: float = 1000000.0,
    non_covered: float = 0.0,
) -> dict:
    """商业医疗险（百万医疗类）理赔估算。

    理赔基数 = 医保报销后自付 − 不赔项目（目录外自费等，视条款）− 免赔额；
    理赔额 = min(基数 × 赔付比例, 保额)。
    返回理赔额与最终自付。
    """
    _check_nonneg(out_of_pocket_after_insurance=out_of_pocket_after_insurance,
                  deductible=deductible, limit=limit, non_covered=non_covered)
    _check_rate("rate", rate)
    base = max(out_of_pocket_after_insurance - non_covered - deductible, 0.0)
    claim = _round2(min(base * rate, limit))
    return {
        "claim": claim,
        "final_out_of_pocket": _round2(out_of_pocket_after_insurance - claim),
        "claim_base": _round2(base),
    }
