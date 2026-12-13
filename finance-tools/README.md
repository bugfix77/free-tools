# finance_tools.py — 财务小工具

记账 CSV 汇总（按月/分类）、预算对比、发票金额大小写转换与校验。纯标准库，金额用 Decimal 计算不丢精度。

## 用法

```bash
# 记账汇总：总收入/总支出/净额 + 按月表 + 按分类表
python finance_tools.py summary sample_ledger.csv
python finance_tools.py summary sample_ledger.csv --month 2026-12 -o 汇总.md

# 预算对比：某月各分类预算 vs 已花（有超支退出码为 1）
python finance_tools.py budget sample_ledger.csv sample_budget.csv --month 2026-12

# 金额转人民币大写（发票/合同用）
python finance_tools.py amount 1234.56
# 壹仟贰佰叁拾肆元伍角陆分

# 校验发票大小写金额是否一致（不一致退出码为 1）
python finance_tools.py amount-check 1234.56 壹仟贰佰叁拾肆元伍角陆分
```

## 输入格式

记账 CSV 需含三列（列名中英文均可）：`日期`（2026-12-13 / 2026/12/13 / 2026年12月13日）、`分类`、`金额`（支持 ¥1,200、(300)、-45.5、12.5元）。可选 `类型` 列（收入/支出）决定正负方向，也可直接用负数记支出；可选 `备注` 列。日期或金额识别不了的行会逐行报行号并跳过，不静默丢数。

预算 CSV 两列：`分类`、`预算`（月预算金额）。

## 参数

| 参数 | 说明 |
|---|---|
| `summary --month` | 只汇总某月（YYYY-MM） |
| `summary -o` | 把 Markdown 报告写入文件（默认打印） |
| `budget --month` | 对比月份（默认本月） |

## 注意事项

- 大写转换按人民币规范：整元加「整」、零角补「零」、万/亿分段补零；支持 1 万亿以内，负数以「负」开头。`amount-check` 同时做正向生成与反向解析双校验。
- 预算对比只统计支出（负数或类型为支出），使用率 ≥80% 标「接近上限」，超支标「超支」且退出码为 1，可放进定时任务提醒。
- 本工具是记账辅助不是会计软件，不处理借贷分录与税务申报。

## 示例

`sample_ledger.csv` 是 12 笔示例记账（11-12 月），`sample_budget.csv` 是月预算：跑 2026-12 的预算对比会看到餐饮与办公超支（示例故意埋的）。

## 77工作室服务

需要记账自动汇总、月度财务报表、发票金额批量校验、预算执行跟踪？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
