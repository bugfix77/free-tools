# schedule_tools.py — 排班工具

按规则自动排班：轮班公平分配、避开休息日、连班上限、请假避开，输出 Markdown 打印版 + CSV，附班次统计与人手不足警告。纯标准库。

## 用法

```bash
python schedule_tools.py make --staff 张三,李四,王五,赵六 --start 2026-12-14 --days 14 --per-day 2 --rest 5,6 --csv 排班.csv
python schedule_tools.py make --staff 甲,乙,丙 --start 2026-12-14 --off 甲:2026-12-16 --max-consecutive 3
```

## 参数

| 参数 | 说明 |
|---|---|
| `--staff` | 员工名单，逗号分隔 |
| `--start` | 起始日期 YYYY-MM-DD |
| `--days` | 排班天数（默认 7） |
| `--per-day` | 每天当班人数（默认 1） |
| `--rest` | 休息星期：0=周一…6=周日（如 5,6 周末休） |
| `--max-consecutive` | 连班上限（默认 5） |
| `--off 姓名:日期` | 请假，可多个 |
| `--csv` | 导出 CSV 路径 |

## 注意事项

- 人手不足时先放宽连班上限补人并给出警告，请假始终避开。
- 班次分配优先班次少的人，保证公平。

## 77工作室服务

门店排班、考勤报表、自动提醒脚本，77工作室接单：脚本自动化300-800元、月度维护包499元/月，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
