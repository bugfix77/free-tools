# qr_tools.py — 二维码生成与解析

> 77工作室免费小工具：生成二维码零依赖（内置纯标准库编码器），WiFi 码、批量出码、图片解析一条龙。

## 它能做什么

- **生成二维码 PNG**：文本、网址任意内容，纠错等级 L/M/Q/H 可选，自动选最小版本
- **WiFi 二维码**：扫码直接连 WiFi，客人不用手输密码
- **批量生成**：读 CSV 一次出几十上百个码（商品链接、活动签到、桌牌）
- **解析二维码**：读图片里的二维码内容（需装一个解码库，见下）
- 生成的码可用任意扫码 App / OpenCV / zbar 解码，已交叉验证

## 怎么用

需要 Python 3.8+。生成功能纯标准库，零安装；解析功能需 `pip install opencv-python-headless`（或 pyzbar + Pillow）。

```bash
# 生成单个二维码
python qr_tools.py gen "https://example.com" -o site.png

# WiFi 码（打印贴墙上，客人扫码连网）
python qr_tools.py wifi --ssid MyHome --password secret123 -o wifi.png

# 批量生成：CSV 需含 content 列，可选 name 列作文件名（见 sample_links.csv）
python qr_tools.py batch links.csv --out-dir qrcodes

# 解析图片中的二维码
python qr_tools.py decode site.png

# 终端预览
python qr_tools.py gen "hello" --preview
```

## 参数一览

| 子命令 | 参数 | 说明 |
|---|---|---|
| `gen` | `text` | 二维码内容 |
| | `-o` | 输出 PNG 路径，默认 qrcode.png |
| | `--level` | 纠错等级 L/M/Q/H，默认 M（打印破损场景用 Q/H） |
| | `--scale` | 每模块像素数，默认 10 |
| | `--preview` | 终端打印预览 |
| `wifi` | `--ssid` | WiFi 名称（必填） |
| | `--password` | WiFi 密码 |
| | `--security` | WPA / WEP / NOPASS，默认 WPA |
| | `--hidden` | 隐藏网络 |
| `batch` | `csv` | 输入 CSV（content 列必填） |
| | `--out-dir` | 输出目录，默认 qrcodes |
| `decode` | `image` | 要解析的图片 |

## 注意事项

- 内容上限：版本 10 容量，M 级约 213 字节、L 级约 271 字节（中文按 UTF-8 字节计）。网址太长建议先用短链接。
- 打印时保持四周白边（工具已自动留 4 模块边距），不要裁掉。
- 解析失败先检查：图片是否清晰、二维码是否完整入镜；工具会依次尝试 pyzbar 与 OpenCV。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

需要带 Logo 的定制二维码、批量桌牌生成、扫码签到系统？可以找 77工作室 定制，300 元起。

## 测试

```bash
python -m unittest test_qr_tools -v
```
