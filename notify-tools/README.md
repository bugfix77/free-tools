# notify_tools.py — 提醒工具

本地定时提醒 + 待办清单管理 + 提醒日志。纯标准库，数据存一个 JSON 文件，不联网、不注册。

## 用法

```bash
python notify_tools.py add "交周报" --at "2026-12-14 09:00"   # 定时提醒
python notify_tools.py add "喝水" --at "+30m" --repeat daily  # 30分钟后，每天重复
python notify_tools.py add "晨会" --at "09:00" --repeat weekly # 每天9点（已过则明天）
python notify_tools.py todo add "整理发票" --priority 高      # 待办
python notify_tools.py list                                   # 提醒+待办一览
python notify_tools.py check                                  # 检查到期提醒（配定时任务用）
python notify_tools.py run                                    # 常驻运行，到点提醒
python notify_tools.py done 3                                 # 标记完成
python notify_tools.py del 3                                  # 删除
python notify_tools.py log                                    # 提醒日志
```

## 参数

| 参数 | 说明 |
|---|---|
| `--at` | 时间：`2026-12-14 09:00` / `09:00` / `+30m` / `+2h` / `+1d` / `明天09:00` |
| `--repeat` | daily（每天）/ weekly（每周），触发后自动排下一次 |
| `--priority` | 待办优先级：高/中/低 |
| `--file` | 数据文件路径（默认当前目录 notify_data.json） |
| `run --interval` | 常驻检查间隔秒数（默认 30） |

## 注意事项

- 提醒靠 `run` 常驻或系统定时任务调用 `check` 触发；关机期间错过的提醒，下次 check 时会补触发并写入日志（重复提醒自动跳到下一个未来时间）。
- 系统装有 notify-send（多数 Linux 桌面自带）时还会弹桌面通知；没有则只在终端打印。
- 每次触发都写入 `notify_log.jsonl`，`log` 命令可回看。

## 示例

`sample_schedule.txt` 里有一组可直接复制执行的示例命令。

## 77工作室服务

需要给团队做自动提醒、报表定时推送、订单状态巡检？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
