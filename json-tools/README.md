# json_tools.py — JSON 工具

> 77工作室免费小工具：JSON 格式化/压缩、与 CSV 互转、按路径提取、校验报错定位到行列。

## 它能做什么

- **格式化 / 压缩**：一团挤在一起的 JSON 一键排整齐（中文不转义），或压成一行省体积
- **校验定位**：JSON 写错了直接告诉你第几行第几列错在哪，并把出错行指出来，不用逐字找逗号
- **JSON 转 CSV**：对象数组转表格，嵌套对象用点号展开成列（如 `a.b`），列表用分号拼接
- **CSV 转 JSON**：表格转 JSON 数组，数字/布尔自动识别（也可关掉推断全按字符串）
- **路径提取**：`data.items[0].name` 一句话取深层字段，取不到会告诉你哪一步断了、可用键有哪些

## 怎么用

需要 Python 3.8+，纯标准库。

```bash
# 格式化（打印，或加 -o 写文件）
python json_tools.py format sample_data.json
python json_tools.py format 数据.json -o 整理后.json --indent 4

# 压缩成一行
python json_tools.py minify sample_data.json

# 校验：合法打印结构，不合法定位行列（退出码 1）
python json_tools.py validate sample_data.json

# JSON 转 CSV / CSV 转 JSON
python json_tools.py to-csv 商品.json -o 商品.csv
python json_tools.py from-csv sample_orders.csv -o 订单.json

# 按路径提取
python json_tools.py get sample_data.json "items[0].name"
python json_tools.py get sample_data.json "$.items.1.price"
```

目录里 `sample_data.json`（店铺商品示例）和 `sample_orders.csv` 可直接试。输入写 `-` 可从标准输入读，方便接管道。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `format 文件 [-o 输出] [--indent N]` | 格式化，默认缩进 2 |
| `minify 文件 [-o 输出]` | 压缩为一行 |
| `validate 文件` | 校验并定位错误行列 |
| `to-csv 文件 [-o 输出]` | JSON 数组转 CSV，嵌套展开 |
| `from-csv 文件 [-o 输出] [--no-infer]` | CSV 转 JSON，默认推断数字/布尔 |
| `get 文件 路径 [-o 输出]` | 按路径提取字段 |

## 注意事项

- `to-csv` 适合「对象数组」结构；单个对象会转成一行；元素不是对象的数组会生成 `value` 列。
- `from-csv` 推断规则：纯整数→整数、小数→浮点、`true/false`→布尔、`null`→空值；订单号这类带前导零的编号请加 `--no-infer` 防止被当数字。
- 路径支持 `a.b[0].c`、`$.a.b`、`a.0.c`、`a['键 名']` 几种写法。
- 只读输入文件（除非你用 `-o` 指定输出），纯本地运行。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

接口数据对接、JSON/表格批量转换这类活，可以找 77工作室 做脚本自动化（300 元起）。

## 测试

```bash
python -m unittest test_json_tools -v
```
