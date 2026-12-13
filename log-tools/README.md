# log_tools.py — 日志进阶工具

多个服务的日志散在不同文件、时间对不齐、旧日志占满磁盘？这个工具做三件事：按时间合并多份日志、按天看错误趋势、安全清理过期日志。纯标准库。

## 用法

```bash
python log_tools.py merge app.log worker.log -o merged.log   # 按时间合并，带来源标记
python log_tools.py trend app.log worker.log                 # 按天错误趋势表
python log_tools.py trend app.log -o trend.md                # 趋势表写入文件
python log_tools.py rotate /var/log/myapp --days 30          # 预览过期日志（不删）
python log_tools.py rotate /var/log/myapp --days 30 --apply  # 真正删除
```

## 参数

| 参数 | 说明 |
|---|---|
| `merge -o` | 合并输出文件（必填） |
| `merge --no-tag` | 不加 `[来源文件]` 前缀 |
| `trend -o` | 把 Markdown 趋势表写入文件 |
| `rotate --days N` | 保留天数，修改时间更早的算过期（默认 30） |
| `rotate --pattern` | 文件名匹配（默认 `*.log*`，只看目录第一层） |
| `rotate --apply` | 执行删除；不加只预览列清单 |

## 注意事项

- 时间识别支持 `2026-12-13 08:00:01`、`2026/12/13 08:00:01`、纯日期三种常见写法；识别不到日期的行合并时排在末尾、趋势里归「无日期」，不丢行。
- 级别识别：CRITICAL/FATAL/ERROR/WARNING/WARN/INFO/DEBUG（FATAL 归 CRITICAL，WARN 归 WARNING）；错误率只数 ERROR 及以上。
- rotate 按文件修改时间判断，只处理匹配 pattern 的普通文件，不动子文件夹；默认预览，先看清单再加 `--apply`。
- 与 [log-analyzer](../log-analyzer/) 分工：那个做单文件级别分布与 Top 错误，这个做多文件合并、按天趋势与轮转清理。

## 示例

`samples/` 里有两份示例日志（app 与 worker、跨两天）：

```bash
python log_tools.py merge samples/app-2026-12-12.log samples/worker-2026-12-13.log -o merged.log
python log_tools.py trend samples/app-2026-12-12.log samples/worker-2026-12-13.log
```

## 77工作室服务

日志排查、监控告警、自动化运维脚本？77工作室接单：Bug修复100-300元、数据清洗与报表200-500元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
