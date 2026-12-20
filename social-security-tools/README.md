# social-security-tools — 社保养老金测算

职工基本养老保险的规划测算工具：最低缴费年限（按退休年份）、分段缴费年限累计、基础养老金、个人账户养老金、多缴1年的收益、灵活就业自缴回本月数。

## 公式与口径（官方框架）

- **基础养老金** = 退休时当地计发基数 ×（1 + 本人平均缴费指数）÷ 2 × 缴费年限 × 1%（国发〔2005〕38号框架，各地人社部门计发办法一致）。平均缴费指数：长期按最低档缴约0.6，按当地平均工资缴约1。
- **个人账户养老金** = 退休时个人账户储存额 ÷ 计发月数（50岁195、55岁170、58岁152、60岁139、61岁132、62岁125、63岁117、65岁101）。计发月数只是除数、不是领取期限，养老金终身发放，账户领完后由统筹基金继续支付。
- **最低缴费年限**：2025—2029年退休仍为15年；自2030年1月1日起每年提高6个月（2030年15.5年、2035年18年），2039年及以后为20年（《国务院关于渐进式延迟法定退休年龄的办法》，2024年9月13日全国人大常委会批准）。
- 本工具不含过渡性养老金（个人账户建立前年限的补偿，各地口径不同），也不含养老金年度调整。

## 用法

```python
from social_security_tools import (
    minimum_contribution_years, contribution_gap,
    total_contribution_months, estimate_monthly_pension,
    extra_year_value, flexible_worker_payback,
)

minimum_contribution_years(2032)          # 16.5
total_contribution_months([("201501", "201912"), ("202101", "202512")])  # 120
estimate_monthly_pension(8000, 0.6, 20, 63000, 60)
# {'basic_pension': 1280.0, 'personal_account_pension': 453.24, 'monthly_total': 1733.24}
```

## 测试

17项测试全部通过：`python3 test_social_security_tools.py`。示例输出见 `sample_output.txt`。

> 本工具为规划估算，不构成社保办理建议。计发基数、缴费指数、年限认定以参保地社保经办机构核定为准。
