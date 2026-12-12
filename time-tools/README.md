# time_tools.py — 时间工具

> 77工作室免费小工具：时区转换、时间戳互转、工作日计算（可扣节假日）、倒计时，一条命令搞定。

## 它能做什么

- **时区转换**：北京 10:30 是纽约几点？支持 IANA 时区名、UTC+8 写法和「北京/东京/纽约」别名，夏令时由系统时区库处理
- **时间戳互转**：秒级/毫秒级自动识别，日期转时间戳可指定时区
- **工作日计算**：两日期之间几个工作日、某日期加 N 个工作日落在哪天（自动跳周末），节假日可传日期列表或文件扣除
- **倒计时**：到目标时间还剩几天几小时几分几秒，过期会明确提示
- **看当前时间**：指定时区 + UTC + 时间戳一并给出

## 怎么用

需要 Python 3.8+（3.9+ 内置时区库最佳），纯标准库。

```bash
# 时区转换：北京 10:30 → UTC / 纽约
python time_tools.py convert "2026-12-13 10:30" --from Asia/Shanghai --to America/New_York

# 时间戳互转（毫秒自动识别）
python time_tools.py ts2date 1767225600 --tz Asia/Shanghai
python time_tools.py date2ts "2026-01-01 00:00:00" --tz UTC

# 工作日：区间计数 / 加工作日（可带节假日文件）
python time_tools.py workdays 2026-12-07 2026-12-13
python time_tools.py add-workdays 2026-12-11 5 --holidays sample_holidays.txt

# 倒计时
python time_tools.py countdown "2027-01-01 00:00:00"

# 当前时间
python time_tools.py now --tz Asia/Shanghai
```

目录里 `sample_holidays.txt` 是示例节假日文件（每行一个日期），换成你公司的放假表即可。

## 参数一览

| 子命令 | 说明 |
|---|---|
| `convert 时间 [--from 时区] [--to 时区]` | 时区转换，默认上海→UTC |
| `ts2date 时间戳 [--tz 时区]` | 时间戳转日期，毫秒自动识别 |
| `date2ts 时间 [--tz 时区] [--ms]` | 日期转时间戳 |
| `workdays 起 止 [--holidays ...]` | 区间工作日数（含首尾） |
| `add-workdays 日期 N [--holidays ...]` | 加 N 个工作日（负数往前算） |
| `countdown 目标 [--tz 时区] [--now 时间]` | 倒计时，--now 可复现指定时刻 |
| `now [--tz 时区]` | 当前时间与时间戳 |

## 注意事项

- 日期写法支持 `2026-12-13 10:30`、`2026/12/13`、`2026年12月13日 10:30`、ISO 格式；不带时区的时间按 `--from`/`--tz` 解释（默认 Asia/Shanghai）。
- 工作日 = 周一至周五且不在节假日清单里；调休上班的周六日请把它们从节假日清单里去掉（本工具不内置法定节假日表，以你给的清单为准）。
- `workdays` 含首尾两端；起止写反会返回负数，提醒你核对顺序。
- 纯本地计算，不联网。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

排班、交期、跨时区协作这类时间计算想自动化，可以找 77工作室 做脚本自动化（300 元起）。

## 测试

```bash
python -m unittest test_time_tools -v
```
