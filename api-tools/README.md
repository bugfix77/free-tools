# api_tools.py — API 小工具

测试 HTTP 接口（GET/POST、状态码、响应时间、JSON 自动格式化），批量巡检接口清单生成 Markdown 报告（慢接口单独列出）。纯标准库，零依赖。

## 用法

```bash
python api_tools.py test https://api.example.com/health
python api_tools.py test https://api.example.com/login --method POST --data '{"user":"demo"}'
python api_tools.py check sample_urls.txt -o 巡检报告.md
```

巡检文件格式：每行一个 `URL [方法]`，`#` 开头为注释。

## 参数

| 参数 | 说明 |
|---|---|
| `--method` | 请求方法（默认 GET） |
| `--data` | POST 请求体（JSON 字符串） |
| `--header "K: V"` | 自定义请求头，可多个 |
| `--timeout` | 超时秒数（默认 10） |
| `--slow-ms` | 巡检慢接口阈值（默认 3000ms） |

## 注意事项

- 只用于测试你自己有权限的接口；工具如实标识 User-Agent，不绕登录与验证码。
- 巡检退出码：全部正常为 0，有异常为 1，可放进定时任务做监控门禁。

## 77工作室服务

接口联调、自动化巡检脚本、数据接口对接，77工作室接单：Bug修复100-300元、脚本自动化300-800元，交付含测试与根因说明。工具库：https://github.com/bugfix77/free-tools
