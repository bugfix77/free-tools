# stock_tools.py — 库存小工具

库存台账：入库/出库/盘点滚算结存、低库存预警、库存报表。本地 CSV 驱动，纯标准库。本工具只做库存账务，不做投资建议。

## 用法

```bash
# 结存明细（可带期初库存）
python stock_tools.py balance 台账.csv --initial 期初.csv
python stock_tools.py balance 台账.csv -o 结存表.csv

# 低库存预警（有预警退出码 1，可做定时检查门禁）
python stock_tools.py alerts 台账.csv --initial 期初.csv --threshold 10

# 库存报表（结存/金额/预警/出库Top5）
python stock_tools.py report 台账.csv --initial 期初.csv -o 库存报告.md

# 追加一笔流水（文件不存在则新建）
python stock_tools.py add 台账.csv --date 2026-12-13 --sku A001 --name 打印纸 --type 入库 --qty 20 --price 25.5
```

## 说明

- 台账列：`日期,SKU,名称,类型,数量,单价,备注`（中英文列名均可，单价/备注可缺）。类型支持 入库/出库/盘点（及 in/out/count）。
- **盘点**按实盘数校正结存，差额自动记入入库或出库方向，便于对账；**出库超结存**会出现负库存并在预警中标红提示核账。
- 库存金额按每个 SKU 最近一次入库单价估算；没有单价的 SKU 金额显示「—」，不编造。
- 低库存判定：结存 ≤ 安全库存（期初文件逐 SKU 优先，缺省用 `--threshold`）；负库存必入选。
- 坏行（SKU 空、类型无法识别、数量无效）报行号并列入报表「台账问题行」，不静默丢数。

## 参数

| 参数 | 说明 |
|---|---|
| `--initial` | 期初库存 CSV：SKU,名称,期初库存,安全库存,单价 |
| `balance -o` | 结存表写入 CSV |
| `alerts/report --threshold` | 默认安全库存 |
| `add --type` | 入库/出库/盘点 |
| `add --price/--note` | 单价 / 备注（可选） |

## 注意事项

- 流水按日期顺序滚算：补录历史流水时日期要填对，结存才对。
- 本工具是单机台账，不处理多仓库调拨与批次效期；需要更复杂的进销存请用专业系统。

## 示例

`sample_ledger.csv` + `sample_initial.csv`：打印纸结存 80、墨盒盘点校正为 18、胶带结存 4 触发低库存预警，直接跑 `report` 可见。

## 77工作室服务

需要库存/销售数据清洗、自动报表、进销存脚本？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
