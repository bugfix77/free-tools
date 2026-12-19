# medical-cost-tools 医保算账

四笔医保账一次算清（估算口径，实际以参保地医保局现行政策与结算单为准）：

- `inpatient_reimburse(total_cost, self_pay_items, deductible, rate, cap)` — 住院报销：总费用扣自费项目与起付线后按比例报销，年度封顶线内封顶，返回医保支付、自付与实际报销比例
- `outpatient_reimburse(total_cost, deductible, rate, annual_limit, already_used)` — 普通门诊统筹：起付线、报销比例与年度限额剩余额度
- `cross_region_compare(total_cost, ...)` — 异地就医对比：同一笔住院费用本地 vs 异地自付差多少（备案与否只差报销比例参数）
- `commercial_claim(out_of_pocket_after_insurance, deductible, rate, limit, non_covered)` — 商业医疗险理赔：医保后自付扣免赔额与不赔项目、按赔付比例赔多少

纯标准库，14 个单元测试全过。示例：住院2万元（自费2000元）→ 医保付13,760元、自付6,240元；异地就医同一笔多花3,840元；医保后自付3万元配百万医疗（免赔1万）→ 理赔2万元。

> 各地起付线、报销比例、封顶线与门诊限额不同，工具内均为可调参数，默认值只是常见档位示例；报销结果以参保地医保经办机构结算为准。
