# db_tools.py — 数据库小工具

SQLite 查看表结构、CSV 导入 SQLite、SQL 查询导出 CSV。纯标准库，不用装任何数据库软件，数据文件就是一个 .db 文件。

## 用法

```bash
python db_tools.py tables 数据.db                     # 列出所有表与行数
python db_tools.py schema 数据.db 订单                # 查看表结构（列/类型/建表语句）
python db_tools.py import 数据.db 销售.csv            # CSV 导入（自动建表，默认重建）
python db_tools.py import 数据.db 销售.csv --mode append   # 追加导入
python db_tools.py query 数据.db "SELECT 城市, SUM(金额) FROM 订单 GROUP BY 城市"
python db_tools.py query 数据.db "SELECT * FROM 订单 WHERE 金额>100" -o 结果.csv
python db_tools.py export 数据.db 订单 -o 订单.csv     # 整表导出 CSV
```

## 参数

| 参数 | 说明 |
|---|---|
| `import --table` | 表名（默认用 CSV 文件名） |
| `import --mode` | replace=重建表（默认），append=追加到现有表 |
| `query -o` | 查询结果导出 CSV（不填直接打印表格，前 50 行） |

## 注意事项

- 导入时自动推断列类型：全整数→INTEGER、全数字→REAL、否则 TEXT；形如 `00123` 的编号保持文本不丢前导零，空值存为 NULL。
- query 可以执行任意 SQL（含 UPDATE/DELETE），操作前建议先备份 .db 文件。
- 中文表名/列名直接可用。

## 示例

```bash
python db_tools.py import shop.db sample_orders.csv --table 订单
python db_tools.py query shop.db "SELECT 城市, SUM(金额*数量) AS 总额 FROM 订单 GROUP BY 城市 ORDER BY 总额 DESC"
```

## 77工作室服务

需要把一堆 Excel 变成可查询的数据库、做数据报表或数据迁移？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
