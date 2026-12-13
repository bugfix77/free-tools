# meeting_tools.py — 会议小工具

会议纪要模板生成、待办提取（行动项）、会议时长统计。纯标准库，纪要文本本地处理。

## 用法

```bash
# 生成纪要模板
python meeting_tools.py template --title 周会 --date 2026-12-14 --attendees 张三,李四 --agenda 复盘,排期 -o 纪要.md

# 从纪要提取待办（负责人/截止日期自动解析）
python meeting_tools.py actions 纪要.md
python meeting_tools.py actions 纪要.md --format csv -o 待办.csv

# 会议时长统计：CSV 多场汇总，或单份纪要算时长
python meeting_tools.py stats 会议记录.csv
python meeting_tools.py stats 纪要.md
```

## 说明

- **待办提取**识别三类写法：未勾选复选框 `- [ ]`；「待办/行动项/TODO」段落下的条目行（含 Markdown 表格行）；含「负责人/由X负责/@某人」或截止提示的行。已勾选完成项不提取。
- 负责人解析：`负责人：张三`、`由张三负责`、`张三负责`、`@张三` 均可；截止日期支持 `2026-12-18` 与 `12月20日前`（后者用 `--year` 指定年份）。
- **时长统计** CSV 列：`日期,标题,开始,结束,参会人数`（或用 `时长分钟` 列）；输出总时长、平均时长、人时成本（时长×人数）、最长会议与按月汇总。无时长记录会跳过并计数标明。
- 单份纪要算时长：优先读「时长：X分钟/小时」，其次用开始-结束时间差。

## 参数

| 参数 | 说明 |
|---|---|
| `template --attendees/--agenda` | 参会人/议程，逗号分隔 |
| `actions --format` | md（默认）/ csv |
| `actions --year` | 「M月D日」截止的默认年份 |
| `-o` | 输出写入文件（同时打印） |

## 注意事项

- 提取是规则匹配不是语义理解：纪要里把待办写进「待办事项」段落或用复选框，提取最准；散落在讨论段落且无负责人/截止提示的句子不会被当待办。
- 输出的负责人/截止为空表示纪要里没写，工具不猜测，请人工补齐后再分发。

## 示例

`sample_minutes.md`（含复选框待办、@负责人、散落待办与已完成项）与 `sample_meetings.csv`（4 场会议记录），可直接跑 `actions` 与 `stats` 验证。

## 77工作室服务

需要纪要自动化、待办跟进、会议数据报表？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
