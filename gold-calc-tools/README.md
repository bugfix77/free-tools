# gold-calc-tools — 金价算账工具

看到金价新闻先算清三笔账：1克到底多少钱、买卖价差吃掉多少、涨多少才回本。

## 功能

- `usd_oz_to_cny_gram` / `cny_gram_to_usd_oz`：国际金价（美元/盎司）与人民币克价互换
- `gold_value` / `holding_gain`：持仓市值与浮动盈亏（金额+百分比）
- `buy_sell_spread_cost`：买入价与回购价之间的价差成本（买了立刻卖亏多少）
- `breakeven_rise_pct`：回购打折时，金价要涨百分之几才回本
- `jewelry_premium_pct`：首饰克价比金价贵百分之几（工费溢价一目了然）
- `pure_gold_equivalent` / `recycle_value`：18K等首饰折纯金克数与回购到手价
- `monthly_gold_plan`：每月定额攒金的累计克数与平均成本
- `price_change_pct`：金价涨跌幅

## 用法

```python
from gold_calc_tools import usd_oz_to_cny_gram, buy_sell_spread_cost

print(usd_oz_to_cny_gram(2600, 7.20))          # 601.86 元/克
print(buy_sell_spread_cost(20, 615, 590))      # (25.0, 500.0) 价差吃掉500元
```

纯标准库、无网络请求；金价与汇率由使用者按当日行情输入。本工具只做算术，不构成投资建议。

测试：13项，全部通过（`python3 -m unittest`）。
