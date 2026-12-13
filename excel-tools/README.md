# excel_tools.py — Excel 进阶工具

> 77工作室免费小工具：把表拆开、把数算清——按工作表拆文件、按列值拆表、透视汇总。

## 它能做什么

- **按工作表拆分**：一个工作簿里有十几个工作表，一键拆成十几个文件，一表一文件
- **按列值拆表**：按「城市」「部门」「状态」这类列拆，每个值一个文件（空值自动归「未分类」），发给各负责人不用手动筛选复制
- **透视汇总**：按一到三列分组，对金额等数值列求和/计数/平均/最大/最小，类似 Excel 数据透视表，结果可直接打印或写文件
- **容错数字解析**：`1,499.00`、`¥66`、`12.5%` 都能识别成数字；坏数据跳过不报错，平均值分母只算有效数字
- **安全落盘**：拆出的文件名自动清洗非法字符，同名文件自动加序号，绝不覆盖已有文件

## 怎么用

读写 Excel 需要 openpyxl（`pip install openpyxl`）；只处理 CSV 则纯标准库。

```bash
# 每个工作表拆成一个文件
python excel_tools.py split-sheets sample_orders.xlsx -o 拆分结果
python excel_tools.py split-sheets 汇总.xlsx --format csv -o 拆分结果

# 按城市拆表（空城市归入「未分类」）
python excel_tools.py split-by sample_orders.csv --column 城市 -o 按城市
python excel_tools.py split-by 订单.xlsx --column 部门 --sheet 明细 -o 按部门

# 透视：各城市销售总额（直接打印）
python excel_tools.py pivot sample_orders.xlsx --group 城市 --value 金额 --agg sum

# 透视：城市×品类 平均金额，写到文件
python excel_tools.py pivot sample_orders.csv --group 城市,品类 --value 金额 --agg avg -o 透视.csv

# 只数单量
python excel_tools.py pivot 订单.csv --group 城市 --agg count
```

目录里 `sample_orders.xlsx`（订单明细+退货记录两个工作表）和 `sample_orders.csv` 可直接试。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `split-sheets 文件 [-o 目录] [--format xlsx/csv]` | 每个工作表一个文件，文件名「原名_工作表名」 |
| `split-by 文件 --column 列名 [-o 目录] [--format] [--sheet]` | 按列值拆分，文件名「原名_列值」 |
| `pivot 文件 --group 列[,列...] [--value 数值列] [--agg sum/count/avg/min/max] [-o 输出] [--sheet]` | 分组汇总；不带 `-o` 打印到屏幕 |

## 注意事项

- 第一行必须是表头；空行自动跳过；列名写错会报错并列出可用列，不会静默生成错表。
- 透视的数值解析：千分位、货币符号、百分号都认；解析不了的单元格在求和/平均时跳过（计数模式按行数算，除非同时给了 `--value`，则只数有效数字）。
- 拆分输出目录会自动创建；同名文件加 `(1)(2)` 后缀，不覆盖。
- 只读源文件，纯本地运行。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

每月都要拆表汇总、口径还总变？这类重复活可以找 77工作室 做成脚本自动化（300 元起），或直接上电商周报包（399 元/月）自动出报。

## 测试

```bash
python -m unittest test_excel_tools -v
```
