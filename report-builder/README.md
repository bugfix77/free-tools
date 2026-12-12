# report_builder.py — CSV 报告生成器

> 77工作室免费小工具：CSV 一键出报告——汇总统计、Top 排行、趋势环比，Markdown/HTML 双格式，模板可配。

## 它能做什么

- **汇总统计**：数据行数 + 每个数值列的个数/合计/平均/最大/最小
- **Top 排行**：按分类列分组对指标求和排序，带占比与行数（默认 Top 10）
- **趋势**：按日或按周汇总指标，每期带环比变化（涨跌一眼看清）
- **自动识别列**：数值列、日期列、分类列自动识别；指标列优先选名字像「金额/营收」的列，也可手动指定
- **双格式输出**：Markdown（贴文档/发消息）或 HTML（浏览器打开、打印成 PDF）
- **模板可配**：自定义模板文件用 `{title}` `{summary}` `{top}` `{trend}` `{generated_at}` 占位，报告版式自己定

## 怎么用

需要 Python 3.8+，纯标准库。Excel 文件请先另存为 CSV。

```bash
# 基础报告（自动识别列，生成 sample_sales_report.md）
python report_builder.py sample_sales.csv

# 指定分组/指标/日期列，按周看趋势
python report_builder.py 销售数据.csv --group 商品 --metric 金额 --date 日期 --by week

# HTML 版 + 自定义标题
python report_builder.py 销售数据.csv --format html --title "12月第一周销售报告"

# 用自己的模板
python report_builder.py 销售数据.csv --template 我的模板.md
```

目录里 `sample_sales.csv` 是 12 行示例销售数据（日期/商品/数量/金额），跑一遍就能看到报告长什么样。金额列支持 `¥1,200.50`、`12%` 这类写法自动解析。

## 参数一览

| 参数 | 说明 |
|---|---|
| `CSV文件` | 待生成报告的 CSV（需带表头） |
| `-o 输出路径` | 默认 `<文件名>_report.md`（或 `.html`） |
| `--format md/html` | 输出格式，默认 md |
| `--title` | 报告标题，默认用文件名 |
| `--group 列名` | 排行分组列，默认自动识别 |
| `--metric 列名` | 指标列，默认优先金额类列 |
| `--date 列名` | 日期列，默认自动识别 |
| `--top N` | 排行条数，默认 10 |
| `--by day/week` | 趋势粒度，默认按日 |
| `--template 文件` | 自定义 Markdown 模板 |
| `--encoding` | CSV 编码，默认 utf-8-sig |

## 注意事项

- 列识别按多数原则（≥80% 合规）：数值列混少量文字会被跳过计数，不影响合计；识别不准时用 `--group/--metric/--date` 明确指定，指定错列名会报错并列出可用列。
- 日期支持 `2026-12-01`、`2026/12/01`、`2026年12月1日` 等常见格式；没有日期列时趋势段自动跳过并注明。
- 报告口径写在报告里（按哪列分组、对哪列求和），转发给同事也能对上数。只读原数据，纯本地运行。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

周报月报、经营数据汇总这类活，可以找 77工作室 做数据清洗与报表（200 元起）或电商周报包（399 元/月，自动出报）。

## 测试

```bash
python -m unittest test_report_builder -v
```
