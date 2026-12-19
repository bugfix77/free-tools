"""housing-fund-tools 公积金算账

四笔公积金账一次算清（估算口径，实际以参保地公积金中心现行政策为准）：
- 月缴存：缴存基数（有上下限）× 个人与单位缴存比例，每月账户进账多少
- 余额积累：每月缴存 + 现有余额，按年利率计息，N 年后攒下多少
- 贷款额度：按账户余额倍数与月还款能力双口径估算可贷额度（取低）
- 组合贷省息：同一笔贷款，纯商贷 vs 公积金+商贷组合，总利息差多少

所有金额精确到分。纯标准库，无第三方依赖。
各地缴存比例、基数上下限、贷款倍数与额度上限不同，本工具把它们做成参数，
默认值为常见档位示例（比例各 12%、余额倍数 15 倍、单人上限 60 万元示例）。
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


def monthly_contribution(
    salary: float,
    employee_rate: float = 0.12,
    employer_rate: float = 0.12,
    base_floor: float = 0.0,
    base_cap: float = float("inf"),
) -> dict:
    """月缴存估算。

    缴存基数 = min(max(工资, 基数下限), 基数上限)；
    个人缴存 = 基数 × 个人比例（从工资里扣），单位缴存 = 基数 × 单位比例（白给）。
    返回每月账户进账合计与一年合计。
    """
    _check_nonneg(salary=salary, base_floor=base_floor)
    _check_rate("employee_rate", employee_rate)
    _check_rate("employer_rate", employer_rate)
    if base_cap < base_floor:
        raise ValueError("base_cap 不能小于 base_floor")
    base = min(max(salary, base_floor), base_cap)
    employee = _round2(base * employee_rate)
    employer = _round2(base * employer_rate)
    total = _round2(employee + employer)
    return {
        "contribution_base": _round2(base),
        "employee_monthly": employee,
        "employer_monthly": employer,
        "monthly_total": total,
        "annual_total": _round2(total * 12),
    }


def accumulate(
    monthly_total: float,
    months: int,
    current_balance: float = 0.0,
    annual_rate: float = 0.015,
) -> dict:
    """余额积累估算：每月缴存入账，余额按月计息（年利率/12 近似）。

    返回期末余额、累计缴存与累计利息。
    """
    _check_nonneg(monthly_total=monthly_total, current_balance=current_balance)
    _check_rate("annual_rate", annual_rate)
    if months < 0:
        raise ValueError("months 不能为负数")
    monthly_rate = annual_rate / 12
    balance = current_balance
    for _ in range(months):
        balance = balance * (1 + monthly_rate) + monthly_total
    contributed = _round2(monthly_total * months)
    final = _round2(balance)
    return {
        "final_balance": final,
        "total_contributed": contributed,
        "total_interest": _round2(final - current_balance - contributed),
    }


def loan_limit(
    balance: float,
    multiple: float = 15.0,
    cap: float = 600000.0,
    monthly_income: float = 0.0,
    income_ratio: float = 0.5,
    years: int = 30,
    annual_rate: float = 0.0285,
) -> dict:
    """公积金贷款额度估算（双口径取低）。

    口径一（余额倍数）：额度 = min(账户余额 × 倍数, 额度上限)。
    口径二（还款能力）：月供不超过月收入 × income_ratio（默认 50%），
    按等额本息反推可贷本金；monthly_income 为 0 时不启用口径二。
    返回两个口径的额度与最终可贷额度。
    """
    _check_nonneg(balance=balance, multiple=multiple, cap=cap,
                  monthly_income=monthly_income)
    _check_rate("income_ratio", income_ratio)
    _check_rate("annual_rate", annual_rate)
    if years <= 0:
        raise ValueError("years 必须为正数")
    by_balance = _round2(min(balance * multiple, cap))
    by_income = None
    if monthly_income > 0:
        max_payment = monthly_income * income_ratio
        n = years * 12
        r = annual_rate / 12
        if r == 0:
            principal = max_payment * n
        else:
            principal = max_payment * ((1 + r) ** n - 1) / (r * (1 + r) ** n)
        by_income = _round2(min(principal, cap))
    final = by_balance if by_income is None else min(by_balance, by_income)
    return {
        "limit_by_balance": by_balance,
        "limit_by_income": by_income,
        "loan_limit": _round2(final),
    }


def _total_interest(principal: float, annual_rate: float, years: int) -> float:
    """等额本息总利息。"""
    n = years * 12
    r = annual_rate / 12
    if principal <= 0:
        return 0.0
    if r == 0:
        return 0.0
    payment = principal * r * (1 + r) ** n / ((1 + r) ** n - 1)
    return _round2(payment * n - principal)


def combined_loan_saving(
    total_loan: float,
    fund_loan: float,
    years: int = 30,
    fund_rate: float = 0.0285,
    commercial_rate: float = 0.031,
) -> dict:
    """组合贷省息对比：同一笔贷款，纯商贷 vs 公积金贷+商贷组合。

    返回两种方式的总利息、省下的利息与每月月供差（组合贷月供按两笔分别等额本息相加）。
    利率默认值为示例档位，实际以贷款时公布利率为准。
    """
    _check_nonneg(total_loan=total_loan, fund_loan=fund_loan)
    _check_rate("fund_rate", fund_rate)
    _check_rate("commercial_rate", commercial_rate)
    if fund_loan > total_loan:
        raise ValueError("fund_loan 不能大于 total_loan")
    if years <= 0:
        raise ValueError("years 必须为正数")
    commercial_part = total_loan - fund_loan
    pure_interest = _total_interest(total_loan, commercial_rate, years)
    combined_interest = _round2(
        _total_interest(fund_loan, fund_rate, years)
        + _total_interest(commercial_part, commercial_rate, years)
    )

    def _payment(principal: float, rate: float) -> float:
        if principal <= 0:
            return 0.0
        n = years * 12
        r = rate / 12
        if r == 0:
            return principal / n
        return principal * r * (1 + r) ** n / ((1 + r) ** n - 1)

    pure_payment = _payment(total_loan, commercial_rate)
    combined_payment = _payment(fund_loan, fund_rate) + _payment(commercial_part, commercial_rate)
    return {
        "pure_commercial_interest": pure_interest,
        "combined_interest": combined_interest,
        "interest_saved": _round2(pure_interest - combined_interest),
        "pure_monthly_payment": _round2(pure_payment),
        "combined_monthly_payment": _round2(combined_payment),
        "monthly_saved": _round2(pure_payment - combined_payment),
    }
