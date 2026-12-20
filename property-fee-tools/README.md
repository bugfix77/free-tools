# property-fee-tools — 物业费测算

物业费看着每月几百，一年就是几千，再加停车费常常翻倍。
本工具把面积×单价、停车等附加项、空置房折扣、预缴优惠、
涨价影响和滞纳金一笔笔算清。单价与折扣全部自填，只做算账。

## 算例（工具实跑，参数为演示示例、非任何小区官方标准）

- 100㎡ × 2.5 元/㎡/月：每月 250 元，一年 **3,000 元**。
- 再加停车费 300 元/月：一年总支出 **6,600 元**，停车比物业费还贵。
- 空置 6 个月按 70% 交：应交 1,050 元，比全额省 450 元
  （空置折扣各地各小区规定不同，以物业合同为准）。
- 单价从 2.5 涨到 3.0 元/㎡/月：一年多交 **600 元**，每月多 50 元。
- 预缴一年打 95 折：实付 2,850 元，省 150 元——先想想这笔钱
  放银行一年的利息，再决定要不要预缴。

## 用法

```python
from property_fee_tools import (
    annual_property_fee, total_home_fees, vacancy_fee,
    rate_increase_impact, prepay_saving, compare_communities,
)

annual_property_fee(100, 2.5)
total_home_fees(100, 2.5, parking_monthly=300)
compare_communities(100, {"A小区": 3.0, "B小区": 1.8})
```

## 测试

19 项测试全部通过：`python3 test_property_fee_tools.py`。示例输出见 `sample_output.txt`。

> 本工具为测算工具。物业费单价、空置房收费比例、滞纳金条款以
> 物业服务合同与当地规定为准；示例参数不代表任何小区标准。
