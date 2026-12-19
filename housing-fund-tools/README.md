# housing-fund-tools 公积金算账

四笔公积金账一次算清（估算口径，实际以参保地公积金中心现行政策为准）：

- `monthly_contribution(salary, employee_rate, employer_rate, base_floor, base_cap)` — 月缴存：缴存基数（有上下限）× 个人与单位比例，每月账户进账多少、一年多少
- `accumulate(monthly_total, months, current_balance, annual_rate)` — 余额积累：每月缴存加现有余额按月计息，N 年后攒下多少、利息多少
- `loan_limit(balance, multiple, cap, monthly_income, ...)` — 贷款额度：余额倍数与月还款能力双口径取低（传月收入才启用还款能力口径）
- `combined_loan_saving(total_loan, fund_loan, years, fund_rate, commercial_rate)` — 组合贷省息：纯商贷 vs 公积金+商贷组合，总利息与月供差多少

纯标准库，15 个单元测试全过。示例：月薪1万元（各12%）→ 每月进账2,400元、一年28,800元；余额2万元月缴2,400元攒5年 → 170,997元（利息6,997元）；余额2万元按15倍 → 可贷30万元；贷100万元用60万元公积金贷（30年）→ 总利息省29,071元、月供少81元。

> 各地缴存比例、基数上下限、贷款倍数、额度上限与利率不同，工具内均为可调参数，默认值只是常见档位示例；缴存与贷款结果以参保地公积金中心核定为准。
