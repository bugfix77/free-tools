# excel_merger.py — Excel 多表合并

> 77工作室免费小工具：多个 Excel 文件、多个工作表一键合并成一张表，列对不齐也不怕。

## 它能做什么

- **多文件多工作表合并**：1月、2月、3月的销售表，或者一个文件里华东、华南、华北多个工作表，一次合完
- **按列名对齐**：各文件列顺序不同、某文件少一列、多一列，自动对齐到统一列集合，缺的补空
- **可选去重**：整行完全重复的行只留一条（适合多渠道汇总防重复计数）
- **来源追溯**：可加「来源文件 / 来源工作表」两列，合并后每行从哪来一清二楚
- **合并报告**：每个文件读了多少行、跳过多少空行、去重多少，输出 Markdown 报告可复核

## 怎么用

需要 Python 3.8+；读/写 .xlsx 需 `pip install openpyxl`（只处理 CSV 则零依赖）。

```bash
# 合并两个月销售表
python excel_merger.py 1月.xlsx 2月.xlsx -o 合并.xlsx

# 通配符批量 + 去重 + 来源列 + 报告
python excel_merger.py *.xlsx --dedupe --source-column --report report.md -o 合并.xlsx

# 只合并指定工作表
python excel_merger.py 区域销售.xlsx --sheets 华东,华南 -o 华东华南.xlsx

# 输出 CSV（给其他系统导入）
python excel_merger.py a.xlsx b.xlsx -o 合并.csv
```

示例数据见 `sample_sales_jan.csv`、`sample_sales_feb.csv`（两个月份、列顺序故意不同），可直接试跑：

```bash
python excel_merger.py sample_sales_jan.csv sample_sales_feb.csv --dedupe --report report.md -o 合并.csv
```

## 参数一览

| 参数 | 说明 |
|---|---|
| `inputs` | 输入文件（.xlsx / .xlsm / .csv），可多个，支持通配符 |
| `-o` | 输出文件（.xlsx 或 .csv），默认 merged.xlsx |
| `--sheets` | 只合并指定工作表，逗号分隔 |
| `--dedupe` | 整行去重 |
| `--source-column` | 增加「来源文件 / 来源工作表」两列 |
| `--report` | 合并报告输出路径（Markdown） |

## 注意事项

- 默认每个工作表的第一行是表头；表头为空的列会被忽略。
- 全空行自动跳过并在报告中计数；数字单元格保留数值类型，不转文本。
- 去重按整行完全一致判断（各列字符串化后比对）；金额 100 与 "100" 视为相同。
- 合并前建议先看报告里的列集合：同名列但含义不同（如两套「金额」口径）请先改名再合并。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

合并前数据还很脏（重复行、日期乱、金额带符号）？先用同合集的 csv_cleaner 清洗，再合并；多店多月汇总口径复杂，也可以找 77工作室 做数据清洗与报表，200 元起。

## 测试

```bash
python -m unittest test_excel_merger -v
```
