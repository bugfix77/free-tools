# medical-insurance-tools — 医保报销测算

医保报销不是「花多少报百分之多少」：先扣自费项目，再扣起付线，
剩下的按比例报，报到封顶线为止；大病保险再对自付部分二次报销。
各地起付线、比例、封顶线不同，本工具全部参数自填，只做算账。

## 算例（工具实跑，参数为演示示例、非任何地区官方标准）

- 住院总费用 50,000 元、自费项目 5,000、起付线 1,000、报销比例 85%：
  可报 44,000 元，基本医保报 **37,400 元**，自付 12,600 元，
  实际报销比例只有 **74.8%**（不是 85%）。
- 自付 12,600 元再过大病保险（起付标准 10,000、比例 60%）：
  二次报销 1,560 元，最终自付 **11,040 元**，总实际比例 77.92%。
- 门诊小账 3,000 元、自费 300、起付线 500、比例 70%：
  只报 1,540 元，实际比例 51.33%——小额账单起付线吃掉的比例最高。
- 同一张 20,000 元账单（自费 2,000）：示例方案A（起付800/85%）自付
  5,380 元，示例方案B（起付1500/65%）自付 9,275 元，差近 3,900 元。

## 用法

```python
from medical_insurance_tools import (
    reimbursement, tiered_reimbursement, critical_illness_secondary,
    full_bill, compare_plans, annual_premium_value,
)

full_bill(50000, self_pay_items=5000, deductible=1000, ratio=0.85,
          critical_threshold=10000, critical_ratio=0.6)
compare_plans(20000, {"A": (800, 0.85, None), "B": (1500, 0.65, None)},
              self_pay_items=2000)
```

## 测试

18 项测试全部通过：`python3 test_medical_insurance_tools.py`。示例输出见 `sample_output.txt`。

> 本工具为测算工具，不构成就医或参保建议。起付线、报销比例、封顶线、
> 大病保险标准以参保地医保部门公布为准；示例参数不代表任何地区标准。
