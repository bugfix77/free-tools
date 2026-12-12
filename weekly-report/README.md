# weekly_report.py — 电商周报生成

> 77工作室免费小工具：把销售 CSV 一键变成周报，营收、退款率、爆品、环比全算好。

## 它能做什么

读取销售 CSV，生成一份 Markdown 周报，包含：

- **核心指标表**：实收营收、订单量、客单价、销售额、退款金额（本周 vs 上周 + 环比涨跌）
- **退款情况**：退款订单率、退款金额占比
- **Top5 商品**：按实收营收排名，含订单量、销量、营收占比
- **一句话小结**：按环比结果自动给结论

周的划分：以数据中最新日期（或 `--end` 指定日期）为本周最后一天，本周 = 最近 7 天，上周 = 再往前 7 天。

## 怎么用

需要 Python 3.8+，纯标准库，无需安装任何东西。

```bash
# 最简用法（列名自动识别）
python weekly_report.py 销售数据.csv

# 指定输出文件和本周截止日
python weekly_report.py 销售数据.csv -o 本周周报.md --end 2026-01-12
```

试一试自带示例：

```bash
python weekly_report.py sample_sales.csv
```

## CSV 列名要求

工具会自动识别常见中英文表头：

| 需要的列 | 可识别的表头示例 |
|---|---|
| 日期（必需） | 日期、下单日期、下单时间、order_date、date |
| 商品（必需） | 商品、商品名称、product、item |
| 金额（必需） | 金额、实付金额、销售额、amount、total |
| 退款金额（可选） | 退款金额、refund |
| 订单状态（可选） | 状态、订单状态、status（含「退款」字样按全额退款计） |
| 数量（可选） | 数量、qty、quantity（缺省按 1） |

表头对不上时，用参数指定：`--date-col`、`--product-col`、`--amount-col`、`--refund-col`、`--status-col`、`--quantity-col`。

退款口径：优先用「退款金额」列；没有该列时，状态含「退款」的订单按订单金额全额退款计算。

## 参数一览

| 参数 | 说明 |
|---|---|
| `input` | 销售数据 CSV |
| `-o, --output` | 输出 Markdown 路径，默认 `weekly_report_日期.md` |
| `--end` | 本周最后一天 YYYY-MM-DD，默认取数据最新日期 |
| `--*-col` | 手动指定各列列名 |

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复、Excel/CSV 数据清洗与报表、脚本自动化、月度维护。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub 作品集：https://github.com/bugfix77
- 作品集仓库：https://github.com/bugfix77/bugfix-portfolio

想要每周自动生成的定制周报（多店铺汇总、品类拆分、图表版）？77工作室 有电商周报包：399 元/月，每周自动出营收/退款率/爆品/环比。

## 测试

```bash
python -m unittest test_weekly_report -v
```
