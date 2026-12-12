# csv_cleaner.py — CSV/Excel 数据清洗

> 77工作室免费小工具：把脏数据洗干净，每一步改了多少行都记在日志里，可复核。

## 它能做什么

- **去空行**：整行空白的行删掉
- **去重复行**：整行内容相同的只留一行
- **去首尾空格**：单元格两边的空格清掉
- **日期格式统一**：`2026/1/5`、`2026年1月5日`、`2026.01.05` 等统一成 `2026-01-05`
- **金额符号清洗**：`¥1,234.50`、`$99`、`2,500 元` 清洗成纯数字，可直接求和
- **处理日志**：输出一份日志，写清每项操作影响了多少行/单元格

原文件不会被修改，清洗结果写到新文件。

## 怎么用

需要 Python 3.8+。清洗 CSV 不需要装任何库；清洗 Excel(.xlsx) 需要 `pip install openpyxl`。

```bash
# 最简用法：自动识别日期列和金额列
python csv_cleaner.py 你的文件.csv

# 指定输出文件
python csv_cleaner.py 你的文件.xlsx -o 清洗后.xlsx

# 手动指定要处理的列
python csv_cleaner.py 你的文件.csv --date-cols 下单日期,发货日期 --amount-cols 金额,运费

# 不去重
python csv_cleaner.py 你的文件.csv --no-dedupe
```

试一试自带示例：

```bash
python csv_cleaner.py sample_messy.csv
```

会生成 `sample_messy_cleaned.csv` 和 `sample_messy_cleaned_log.txt`。

## 参数一览

| 参数 | 说明 |
|---|---|
| `input` | 输入文件（.csv 或 .xlsx） |
| `-o, --output` | 输出文件，默认 `原名_cleaned.扩展名` |
| `--date-cols` | 要统一日期的列名，逗号分隔，默认自动识别 |
| `--amount-cols` | 要清洗金额的列名，逗号分隔，默认自动识别 |
| `--no-dedupe` | 不去除重复行 |
| `--log` | 处理日志路径，默认与输出文件同目录 |

## 常见问题

**日期列没被识别？** 自动识别按抽样判断；识别不准时用 `--date-cols 列名` 手动指定。

**金额清洗后变整数了？** `¥10.00` 会变成 `10`；已经是纯数字的（如 `88.00`）不会被改动。

**Excel 日期读出来不对？** 工具按文本读取单元格；如果原表日期是 Excel 日期格式且显示异常，建议先在 Excel 里把该列设为文本，或用 `--date-cols` 指定后核对日志。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复、Excel/CSV 数据清洗与报表、脚本自动化、月度维护。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub 作品集：https://github.com/bugfix77
- 作品集仓库：https://github.com/bugfix77/bugfix-portfolio

数据更复杂（多表合并、跨文件对账、定时自动跑）？可以找 77工作室 定制，价格带：数据清洗 200 元起、脚本自动化 300 元起。

## 测试

```bash
python -m unittest test_csv_cleaner -v
```
