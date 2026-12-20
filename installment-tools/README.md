# installment-tools — 分期与消费贷真实年化测算

「每期手续费只要 0.6%」听着像年化 7.2%，实际接近翻倍：本金逐月在还，
手续费却按原始金额收。本工具用现金流内部收益率（IRR）把手续费口径
换算成可比的真实年化，并测算最低还款与提前结清的账。

## 算例（工具实跑）

- 借 10,000 元、12 期、每期手续费 0.6%：每期还 893.33 元，
  总手续费 720 元；表面年化 7.2%，**真实名义年化 13.03%、
  有效年化 13.84%**。
- 同上再加 200 元前置费用（到手 9,800 元）：有效年化升到 **18.27%**。
- 信用卡欠 10,000 元、年化 18%、只还最低 10%：要还 **62 个月（5.2 年）**，
  利息共 **1,725.91 元**。
- 上例分期还了 6 期提前结清：剩本金 5,000 元；剩余手续费 360 元
  是否免除看合同，不免则结清要付 5,360 元。

## 用法

```python
from installment_tools import (
    installment_true_apr, loan_true_apr, compare_installments,
    minimum_payment_trap, early_settlement,
)

installment_true_apr(10000, 12, 0.006)   # 每期手续费率口径
loan_true_apr(10000, 12, 720, upfront_fee=200)
minimum_payment_trap(10000, 0.18)
early_settlement(10000, 12, 0.006, paid_periods=6)
```

## 测试

22 项测试全部通过：`python3 test_installment_tools.py`。示例输出见 `sample_output.txt`。

> 本工具为测算工具，不构成借贷建议。实际费率、提前结清规则以合同为准；
> 比较借贷产品时请以合同载明的年化利率（APR）口径为准。
