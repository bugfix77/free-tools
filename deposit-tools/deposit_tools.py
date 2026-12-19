"""deposit-tools — 存款算账：整存整取、阶梯存法、通胀后实际收益、提前支取损失。

All functions are pure stdlib and return rounded yuan floats.
Scenario math only; actual interest follows the bank's contract and rate table.
"""


def lump_sum(principal, annual_rate, years):
    """整存整取：单利到期利息与本息合计。annual_rate 为小数（如 0.0175）。"""
    if principal < 0 or annual_rate < 0 or years < 0:
        raise ValueError("inputs must be non-negative")
    interest = principal * annual_rate * years
    return {"interest": round(interest, 2), "total": round(principal + interest, 2)}


def ladder_saving(total, rates_by_years):
    """阶梯存法：把 total 等分存入不同期限，到期利息合计与加权年化。

    rates_by_years: dict {期限年数: 年利率小数}，如 {1: 0.014, 2: 0.0155, 3: 0.0175}
    每份等额；返回各份利息、总利息、加权年化收益率（按金额×期限加权）。
    """
    if total < 0 or not rates_by_years:
        raise ValueError("total must be non-negative and rates non-empty")
    parts = len(rates_by_years)
    each = total / parts
    rows = []
    total_interest = 0.0
    weighted = 0.0
    weight_sum = 0.0
    for years in sorted(rates_by_years):
        rate = rates_by_years[years]
        interest = each * rate * years
        total_interest += interest
        weighted += each * years * rate
        weight_sum += each * years
        rows.append({"years": years, "amount": round(each, 2), "rate": rate,
                     "interest": round(interest, 2)})
    avg_rate = weighted / weight_sum if weight_sum else 0.0
    return {"rows": rows, "total_interest": round(total_interest, 2),
            "weighted_annual_rate": round(avg_rate, 6)}


def real_return(principal, annual_rate, years, inflation):
    """通胀调整：名义本息与按通胀折现后的实际购买力（今天的钱口径）。"""
    if principal < 0 or annual_rate < 0 or years < 0 or inflation <= -1:
        raise ValueError("invalid inputs")
    nominal = principal * (1 + annual_rate * years)
    real = nominal / ((1 + inflation) ** years)
    return {"nominal_total": round(nominal, 2),
            "real_value_today": round(real, 2),
            "real_gain": round(real - principal, 2)}


def early_withdrawal_loss(principal, term_rate, term_years, held_years, demand_rate=0.0025):
    """提前支取损失：到期利息 vs 提前按活期计息，差多少。

    held_years 可为小数（如 0.5 表示半年）。
    """
    if principal < 0 or term_rate < 0 or term_years < 0 or held_years < 0 or demand_rate < 0:
        raise ValueError("inputs must be non-negative")
    if held_years > term_years:
        raise ValueError("held_years cannot exceed term_years")
    maturity_interest = principal * term_rate * term_years
    early_interest = principal * demand_rate * held_years
    return {"maturity_interest": round(maturity_interest, 2),
            "early_interest": round(early_interest, 2),
            "loss": round(maturity_interest - early_interest, 2)}


if __name__ == "__main__":
    print(lump_sum(100000, 0.0175, 3))
    print(ladder_saving(90000, {1: 0.014, 2: 0.0155, 3: 0.0175}))
    print(real_return(100000, 0.0175, 3, 0.02))
    print(early_withdrawal_loss(100000, 0.0175, 3, 1))
