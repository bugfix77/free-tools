# task_tools.py — 任务管理工具

本地待办（优先级/截止日/标签）、番茄钟记录、周报生成。纯标准库，数据存单个 JSON，纯本地不联网。

## 用法

```bash
# 添加任务（优先级 高/中/低，默认中）
python task_tools.py add "交周报" --priority 高 --due 2026-12-18 --tag 工作

# 列出未完成任务（按优先级→截止日排序，逾期自动标 ⚠）
python task_tools.py list
python task_tools.py list --status all --tag 工作

# 完成 / 删除
python task_tools.py done 1
python task_tools.py del 2

# 记录一个番茄钟（可关联任务）
python task_tools.py pomodoro --task 1 --minutes 25

# 生成周报（本周完成/番茄钟/逾期/未来7天到期）
python task_tools.py weekly
python task_tools.py weekly -o 周报.md
```

## 说明

- 数据默认存当前目录 `tasks.json`，`--file` 可指定路径（多个清单分开管）；文件不存在时自动新建。
- 任务编号自动递增、删除后不复用；完成时间记到天，周报按「周一至周日」统计本周完成与番茄钟。
- 周报含四块：本周完成清单、番茄钟个数与总分钟、逾期未完成、未来 7 天到期；输出 Markdown，可直接贴周报文档。
- `--today 2026-12-13` 可指定「今天」（补录/复现/测试用），平时不用填。

## 参数

| 参数 | 说明 |
|---|---|
| `--file` | 数据文件路径（默认 tasks.json） |
| `add --priority` | 高/中/低（也接受 high/med/low） |
| `add --due` | 截止日期 `YYYY-MM-DD` |
| `add --tag` | 标签（如 工作/生活） |
| `list --status` | open（默认）/ done / all |
| `pomodoro --minutes` | 本次专注分钟数（默认 25） |
| `pomodoro --task` | 关联任务编号 |
| `weekly -o` | 周报写入文件（同时打印） |

## 注意事项

- 番茄钟是「记录」工具：专注结束后记一笔，不负责倒计时提醒（提醒请用 notify-tools 的定时提醒）。
- 数据是明文 JSON，方便备份与迁移；多设备同步请把 tasks.json 放进同步盘，注意避免两处同时改。

## 示例

`sample_commands.txt` 是一组可直接复制执行的命令：加 3 个任务、记番茄钟、完成、生成周报。

## 77工作室服务

需要待办/排班/周报自动化、把任务数据接进你的报表或提醒系统？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
