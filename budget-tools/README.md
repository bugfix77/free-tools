# budget-tools 家庭预算算账

月收入怎么分、应急金攒多久、订阅一年花多少、目标每月存多少——四个账一次算清。

## 用法

```python
from budget_tools import split_50_30_20, emergency_fund, subscription_audit, savings_goal, budget_check

split_50_30_20(12000)
# {'needs': 6000.0, 'wants': 3600.0, 'savings': 2400.0, 'total': 12000.0}

emergency_fund(6000, months=6, current=10000, monthly_save=2000)
# 目标36000，还差26000，每月2000需13个月

subscription_audit([{"name": "视频会员", "monthly": 25}, {"name": "云存储", "yearly": 240}])
# 月总计与年总计、按金额降序、砍最贵一项年省多少

savings_goal(100000, 24, current=10000, annual_rate=0.02)
# 每月需存3661.96，利息约2113.03

budget_check(12000, 6500, 3200, 2300)
# 对照50/30/20，必需超500、想要少400、储蓄少100
```

所有金额精确到分，50/30/20 分配总和恒等于收入。演示：`python budget_tools.py demo`，测试：`python -m unittest test_budget_tools`（14 个测试）。
