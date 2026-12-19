# pension-tools 养老金算账

一句话：按中国城镇职工基本养老保险公开公式，一次算清个人账户养老金、基础养老金、缴费年限缺口与补缴估算、退休收入替代率（估算口径，非官方承诺）。

## 函数清单（5个）

- `personal_account_pension(balance, retire_age=60)` — 个人账户养老金：账户余额 ÷ 计发月数（50岁195 / 55岁170 / 60岁139）
- `basic_pension(avg_wage, contribution_index, years)` — 基础养老金：(社平工资 + 本人指数化月均缴费工资) / 2 × 缴费年限 × 1%（指数范围0.6–3.0）
- `total_pension(avg_wage, contribution_index, years, balance, retire_age=60)` — 合计月养老金与年养老金（基础 + 个人账户）
- `years_gap(paid_years, required_years=15, monthly_base=0.0, rate=0.20)` — 缴费年限缺口（年/月）、是否达到最低年限、按月缴费基数估算的补缴金额
- `replacement_rate(monthly_pension, pre_retire_wage)` — 退休收入替代率：预估月养老金 ÷ 退休前月工资（%）

所有金额精确到分。纯标准库，无第三方依赖。

## 示例

社平工资8000、缴费指数1.0、缴30年、个人账户13.9万元、60岁退休：

```python
from pension_tools import total_pension

print(total_pension(8000, 1.0, 30, 139000, 60))
# {'basic_monthly': 2400.0, 'personal_monthly': 1000.0, 'total_monthly': 3400.0, 'yearly': 40800.0}
```

即基础养老金2400元/月 + 个人账户养老金1000元/月 = 月养老金3400元。更多输出见 `sample_output.txt`。

运行测试（13个用例）：

```bash
python -m unittest test_pension_tools -v
```

## 免责声明

本工具仅为公开公式的复算工具，计算结果为估算值，不构成任何养老待遇承诺或官方核定依据。实际待遇以参保地社保局核定为准，社平工资、缴费基数、计发月数等参数以参保地公布为准。注意：最低缴费年限现行为15年，2030年起逐步升至20年，规划时请预留余量。
