# markdown_table.py — Markdown 表格工具

> 77工作室免费小工具：CSV/Excel 一键变 Markdown 表格，文档里的表格也能变回数据。

## 它能做什么

- **CSV / Excel → Markdown 表格**：周报、README、文档里贴表格不用手打竖线
- **Markdown → CSV**：从文档、网页复制的表格抠出来变回可计算的数据；一个文件有多个表格可指定提取第几个
- **对齐美化**：按列宽自动对齐，中文按双宽计算（不会歪歪扭扭），支持左/中/右对齐
- **自动转义**：单元格里的 `|` 和换行会被正确处理，表格不会被撑破；转回 CSV 时自动还原

## 怎么用

需要 Python 3.8+；CSV 互转纯标准库，读 .xlsx 需 `pip install openpyxl`。

```bash
# CSV 转 Markdown（打印到终端，复制即用）
python markdown_table.py to-md 销售.csv

# Excel 转 Markdown 并写入文件，居中对齐
python markdown_table.py to-md 报表.xlsx --sheet 汇总 --align center -o 表格.md

# Markdown 转 CSV（默认提取第 1 个表格）
python markdown_table.py to-csv 周报.md -o 数据.csv

# 提取第 2 个表格
python markdown_table.py to-csv 周报.md --table 2 -o 数据.csv
```

示例数据见 `sample_sales.csv` 与 `sample_report.md`（含两个表格），可直接试跑。

转换效果：

```markdown
| 商品     | 金额 | 销量 |
|----------|------|------|
| 无线耳机 | 299  | 120  |
| 充电宝   | 129  | 85   |
```

## 参数一览

| 参数 | 说明 |
|---|---|
| `to-md 输入` | CSV/Excel 转 Markdown |
| `to-md -o` | 输出 .md 文件（默认打印终端） |
| `to-md --align` | left / center / right，默认 left |
| `to-md --sheet` | Excel 工作表名，默认第一个 |
| `to-csv 输入` | Markdown 转 CSV |
| `to-csv -o` | 输出 .csv 文件（默认打印终端） |
| `to-csv --table` | 提取第几个表格（从 1 开始），默认 1 |

## 注意事项

- CSV/Excel 第一行作为表头；数据行列数不足自动补空。
- Markdown 转 CSV 时，单元格里的 `<br>` 会还原为换行；`\|` 还原为 `|`。
- 超宽表格（几十列）转 Markdown 可读性差，建议先用同合集 csv_cleaner 选列清洗再转。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

每周报表要手工贴表格、算环比？同合集的 weekly_report 可自动出周报；需要定制报表自动化，找 77工作室，电商周报包 399 元/月。

## 测试

```bash
python -m unittest test_markdown_table -v
```
