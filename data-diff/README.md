# data_diff.py — 数据对比工具

两 CSV 对比（新增/删除/变更行）、两文件夹对比、Markdown 对比报告。纯标准库。

## 用法

```bash
# 按订单号对比两份订单表（推荐：变更能定位到字段）
python data_diff.py csv sample_old.csv sample_new.csv --key 订单号

# 不指定 key：按整行对比（只有新增/删除，没有字段级变更）
python data_diff.py csv sample_old.csv sample_new.csv

# 报告写到文件
python data_diff.py csv sample_old.csv sample_new.csv --key 订单号 -o 对比报告.md

# 对比两个文件夹（递归，按内容哈希判定变更）
python data_diff.py folders samples/old samples/new
```

## 对比方式

- **CSV 按 key**：以 key 列对齐两边行，输出新增行、删除行、变更行（逐字段 `旧值 → 新值`）、未变行数，以及新增/删除的列。key 在任一文件里重复会直接报错（按 key 对比要求 key 唯一），不猜不凑。
- **CSV 不带 key**：按整行多重集对比，重复行按次数计算（如旧表有 2 行相同、新表 1 行，报删除 1 行）。
- **文件夹**：递归扫描相对路径，先比大小、再比 SHA-256 内容哈希（同大小不同内容也能发现）；变更文件报大小变化。
- **退出码**：有差异为 1、无差异为 0，可放进流水线当门禁；加 `--exit-zero` 则有差异也返回 0。

## 参数

| 参数 | 说明 |
|---|---|
| `csv --key` | 对齐列名（如订单号、商品编码） |
| `-o / --output` | 对比报告写到文件（Markdown，同时打印） |
| `--exit-zero` | 有差异也返回退出码 0 |

## 注意事项

- CSV 值对比前会去掉首尾空格；金额 `20` 与 `20.0` 会被视为不同（文本对比），对账前建议先用 csv-cleaner 统一格式。
- 按 key 对比时，只比较两边共有的列；新增/删除的列单独列出，不逐行报变更。
- 文件夹对比只看文件内容，不看修改时间；空文件夹不参与对比。

## 示例

`sample_old.csv` 与 `sample_new.csv`：A002 金额 20→25（变更）、A003 删除、A004 新增、新表多一列「备注」。`samples/old` 与 `samples/new` 演示文件夹的新增/删除/变更各一。

## 77工作室服务

需要定期对账、数据变更监控、两套系统数据核对自动化？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
