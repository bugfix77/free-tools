# rent-tools 合租分账

合租账算不清的三个问题，一次算清：房租按面积分、水电按在住天数分、最后谁给谁转账最少笔。

## 用法

```python
from rent_tools import split_rent_by_area, split_by_days, settle_up, monthly_summary

split_rent_by_area(4500, {"主卧": 18, "次卧": 12, "小卧": 9})
split_by_days(360, {"主卧": 30, "次卧": 30, "小卧": 15})   # 小卧月中才搬入
monthly_summary(4500, {"主卧": 18, "次卧": 12, "小卧": 9}, {"水电": 360, "网费": 100})
settle_up({"主卧": 4960, "次卧": 0, "小卧": 0}, {"主卧": 2230.26, "次卧": 1537.95, "小卧": 1191.79})
```

所有分摊精确到分且总和恒等于总额（舍入差归最大份额方）；结清转账用贪心配对，最多 n-1 笔。

演示：`python rent_tools.py demo`，测试：`python -m unittest test_rent_tools`（11 个测试）。
