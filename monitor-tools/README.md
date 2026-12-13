# monitor_tools.py — 监控工具

网站可用性监控（状态码/响应时间/告警日志）、本地端口检查、监控报告。纯标准库，只做常规可用性检查，请监控自己的站点。

## 用法

```bash
# 单次巡检（有故障退出码为1，可配定时任务做门禁）
python monitor_tools.py check https://example.com http://127.0.0.1:8000
python monitor_tools.py check -f sample_urls.txt --save results.jsonl

# 循环监控：状态变化（故障/恢复/变慢）写告警日志
python monitor_tools.py watch -f sample_urls.txt --interval 60 --save results.jsonl

# 端口检查
python monitor_tools.py port 8080 127.0.0.1:3306 example.com:443

# 由巡检记录生成可用率报告
python monitor_tools.py report sample_results.jsonl
python monitor_tools.py report results.jsonl -o 监控报告.md
```

## 参数

| 参数 | 说明 |
|---|---|
| `-f` | 网址清单文件（一行一个，`#` 开头为注释） |
| `--timeout` | 单次超时秒数（check/watch 默认10，port 默认3） |
| `--expect` | 期望状态码，如 `200` 或 `200,301`（默认 <400 算可用） |
| `--slow-ms` | 慢响应阈值毫秒（默认3000，超过标「慢」/记 SLOW） |
| `--save` | 把每次结果追加到 JSONL 记录文件（供 report 用） |
| `watch --interval` | 轮询间隔秒数（默认60） |
| `watch --rounds` | 跑几轮后停（0=一直跑，Ctrl+C 停止） |
| `watch --alert-log` | 告警日志文件（默认 monitor_alerts.log） |
| `port --host` | 只给端口时的默认主机（默认 127.0.0.1） |

## 注意事项

- `watch` 只在**状态变化**时写告警（DOWN 故障 / RECOVERED 恢复 / SLOW 变慢），不会每轮刷屏；每轮原始结果可用 `--save` 全量留档。
- `check`/`port` 有故障时退出码为 1，适合放进定时任务或流水线做门禁。
- 请求带如实标识的 User-Agent，不绕登录/验证码；监控频率请克制（默认60秒），别对别人的站点高频请求。
- `report` 统计可用率、平均/最慢耗时、故障次数与最近故障记录；`sample_results.jsonl` 可直接试跑看报告长相。

## 示例

`sample_urls.txt` 是网址清单模板（换成自己的站点）；`sample_results.jsonl` 是一份示例巡检记录，`report` 跑它能看到 75% 可用率与故障记录的完整报告。

## 77工作室服务

需要店铺/网站可用性巡检、接口健康监控、异常自动告警与周报汇总？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
