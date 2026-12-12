# web_snapshot.py — 网页快照与网址巡检工具

> 77工作室免费小工具：保存网页快照（HTML+纯文本），批量巡检网址是否活着、慢不慢。

## 它能做什么

- **snapshot 存快照**：抓取一个网页，同时保存原始 HTML、提取的纯文本（去脚本样式）、元信息（状态码、标题、响应时间、最终地址）。适合留存页面证据、做内容归档、对比页面改版前后
- **check 批量巡检**：给一份网址清单，逐个请求并生成 Markdown 报告：状态码、页面标题、响应毫秒、内容大小、跳转与错误原因。适合巡检自有网站的一批页面是否 404、是否变慢
- **失败说清原因**：HTTP 错误、超时、DNS 失败都写明类型与信息，不含糊

## 怎么用

需要 Python 3.8+，纯标准库。

```bash
# 保存单个网页快照（存到 snapshots/ 目录）
python web_snapshot.py snapshot https://example.com

# 批量巡检（每行一个网址，# 开头是注释）
python web_snapshot.py check sample_urls.txt

# 指定报告文件名与超时
python web_snapshot.py check 网址清单.txt -o 巡检报告.md --timeout 20
```

目录里 `sample_urls.txt` 是示例清单，可以直接试。

## 参数一览

| 子命令 | 参数 | 说明 |
|---|---|---|
| `snapshot` | `网址`、`--out-dir 目录`、`--timeout 秒` | 输出 `.html`、`.txt`、`_meta.txt` 三个文件 |
| `check` | `清单文件`、`-o 报告`、`--timeout 秒` | 报告默认 `check_report.md` |

## 注意事项（合规边界）

- 本工具只做**常规 HTTP 抓取**：使用标准 User-Agent（如实标识为 77Studio-WebSnapshot）、不绕验证码、不绕登录、不伪造身份、不做高频请求。请只用于巡检**自有网站**或保存**公开页面**，并遵守目标站点 robots 与服务条款；不要用来抓取需要登录或明确禁止抓取的内容。
- 单页最多保存 5MB，超出的截断并在元信息里注明；只支持 http/https。
- 纯文本提取会去掉 script/style，保留标题与正文段落；复杂单页应用（内容靠 JS 渲染）的文本可能不完整，快照 HTML 仍是服务器返回的原始内容。
- 巡检报告里响应超过 3 秒的网址会单独列出，方便优先排查。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

网站巡检、页面变更监测、公开信息归档这类重复活，可以找 77工作室 做脚本自动化或月度维护包（499 元/月，含每月巡检报告）。

## 测试

```bash
python -m unittest test_web_snapshot -v
```
