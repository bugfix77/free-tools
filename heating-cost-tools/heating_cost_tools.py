"""取暖费算账工具：面积计费、空置折扣、取暖方式对比、保温改造回本。

全部参数自填，只做算账；各地供暖价格、计费面积口径、空置政策
以当地供热公司与物业通知为准，示例参数不代表任何城市现行标准。
"""


def _check_non_negative(**values):
    for name, value in values.items():
        if value < 0:
            raise ValueError(f"{name} 不能为负数")


def season_cost(area_sqm, price_per_sqm):
    """一个采暖季总费用 = 计费面积 × 每平方米价格。"""
    _check_non_negative(area_sqm=area_sqm, price_per_sqm=price_per_sqm)
    return round(area_sqm * price_per_sqm, 2)


def monthly_equivalent(total_cost, heating_months):
    """把一季费用摊到每个采暖月，并给出全年12个月摊销。"""
    _check_non_negative(total_cost=total_cost)
    if heating_months <= 0:
        raise ValueError("heating_months 必须大于0")
    return {
        "per_heating_month": round(total_cost / heating_months, 2),
        "per_calendar_month": round(total_cost / 12, 2),
    }


def empty_house_cost(area_sqm, price_per_sqm, pay_ratio):
    """空置房按比例缴费：返回应缴、省下金额。pay_ratio 如0.3表示缴30%。"""
    _check_non_negative(area_sqm=area_sqm, price_per_sqm=price_per_sqm)
    if not 0 <= pay_ratio <= 1:
        raise ValueError("pay_ratio 必须在0到1之间")
    full = season_cost(area_sqm, price_per_sqm)
    due = round(full * pay_ratio, 2)
    return {"full": full, "due": due, "saved": round(full - due, 2)}


def metered_cost(usage, unit_price, fixed_fee=0):
    """按表计量（燃气/电）：用量 × 单价 + 固定费。"""
    _check_non_negative(usage=usage, unit_price=unit_price, fixed_fee=fixed_fee)
    return round(usage * unit_price + fixed_fee, 2)


def compare_heating(options):
    """对比多种取暖方式一季总价，返回从便宜到贵的排序与差额。

    options: {名称: 一季总价}
    """
    if not options:
        raise ValueError("options 不能为空")
    for name, cost in options.items():
        _check_non_negative(**{name: cost})
    ranked = sorted(options.items(), key=lambda kv: kv[1])
    cheapest_name, cheapest_cost = ranked[0]
    return {
        "ranked": [(name, round(cost, 2)) for name, cost in ranked],
        "cheapest": cheapest_name,
        "spread": round(ranked[-1][1] - cheapest_cost, 2),
    }


def insulation_payback(retrofit_cost, saving_per_season):
    """保温/换窗改造回本：需要几个采暖季省回改造成本。"""
    _check_non_negative(retrofit_cost=retrofit_cost)
    if saving_per_season <= 0:
        raise ValueError("saving_per_season 必须大于0")
    seasons = retrofit_cost / saving_per_season
    return {
        "seasons": round(seasons, 2),
        "full_seasons": int(seasons) + (1 if seasons % 1 else 0),
        "saving_10_seasons": round(saving_per_season * 10 - retrofit_cost, 2),
    }


def late_fee(unpaid, daily_rate, days):
    """逾期违约金估算 = 欠费 × 日费率 × 天数（费率以合同为准）。"""
    _check_non_negative(unpaid=unpaid, daily_rate=daily_rate, days=days)
    return round(unpaid * daily_rate * days, 2)


if __name__ == "__main__":
    print("100㎡ × 30元/㎡ 一季:", season_cost(100, 30))
    print("摊到4个采暖月:", monthly_equivalent(3000, 4))
    print("空置缴30%:", empty_house_cost(100, 30, 0.3))
    print("燃气壁挂 800方 × 2.6元:", metered_cost(800, 2.6))
    print("电暖 3600度 × 0.55元:", metered_cost(3600, 0.55))
    print("三方式对比:", compare_heating(
        {"集中供暖": 3000, "燃气壁挂": 2080, "电暖": 1980}))
    print("换窗8000元每季省600:", insulation_payback(8000, 600))
    print("欠3000逾期60天日万分之三:", late_fee(3000, 0.0003, 60))
