# csv_tools.py — CSV 进阶工具

> 77工作室免费小工具：CSV 合并、筛选、排序、去重、转 Excel，一条命令搞定，纯标准库零依赖。

## 它能做什么

- **多文件合并**：按列名对齐（列顺序不同、缺列多列都行），可选合并后去重、加「来源文件」追溯列
- **按列筛选**：`城市=上海`、`金额>100`、`备注 contains 加急`，多个条件 AND 组合；数值自动识别（`¥1,200`、`12.5%` 都认）
- **排序**：文本或数值排序，升序/降序（数值排序不会把 9 排在 100 后面）
- **去重**：整行去重，或按指定列判重（如按手机号去重，保留第一条）
- **转 Excel**：CSV 一键转 .xlsx，内置写入器零依赖；形如 `00123` 的编号保持文本不丢前导零
- **快速体检**：行数/列数、每列空值数、不同值数、数值列的最小/最大/合计

## 怎么用

Python 3.8+，纯标准库（转 Excel 也不需要 openpyxl）。

```bash
# 合并两个月订单（列顺序不同也没关系），顺手去重
python csv_tools.py merge sample_orders_jan.csv sample_orders_feb.csv -o 合并.csv --dedupe

# 筛选：上海且金额大于1000
python csv_tools.py filter 合并.csv --where "城市=上海" --where "金额>1000" -o 筛选.csv

# 按金额数值降序
python csv_tools.py sort 合并.csv --by 金额 --numeric --desc -o 排序.csv

# 按订单号去重
python csv_tools.py dedupe 合并.csv --key 订单号 -o 去重.csv

# 转 Excel / 快速体检
python csv_tools.py to-excel 合并.csv -o 合并.xlsx
python csv_tools.py info 合并.csv
```

目录里带 `sample_orders_jan.csv`、`sample_orders_feb.csv` 两份示例（2 月的列顺序故意不同，还有一条与 1 月重复的订单），可直接试上面的命令。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `merge 文件... -o 输出 [--dedupe] [--source]` | 多文件按列名对齐合并 |
| `filter 文件 --where 条件 -o 输出` | 条件支持 `= != > < >= <= contains`，可重复 |
| `sort 文件 --by 列 [--numeric] [--desc] -o 输出` | 按列排序 |
| `dedupe 文件 [--key 列] -o 输出` | 整行或按列去重 |
| `to-excel 文件 -o 输出.xlsx` | 转 Excel |
| `info 文件` | 行列数、空值、数值统计 |

## 注意事项

- 读取自动识别 utf-8-sig 与 gb18030（Excel 导出的中文 CSV 常见两种），输出统一 utf-8-sig，Excel 打开不乱码。
- 筛选/排序判重时列名写错会明确报错并列出可用列，不会静默出错。
- 转 Excel 时纯数字自动存为数值；带前导零的编号（如 00123）保持文本。
- 纯本地运行，不联网；原文件不修改，结果写到 `-o` 指定的新文件。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools
