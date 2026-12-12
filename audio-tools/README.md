# audio_tools.py — 音频小工具

> 77工作室免费小工具：看音频信息、批量转 MP3、裁剪片段，先看命令再执行，原文件永远不动。

## 它能做什么

- **查看信息**（`info`）：时长、码率、采样率、声道、格式。优先用 ffprobe 读全格式；没装 ffmpeg 时自动降级——WAV 标准库精确读，MP3 解析帧头估算（报告注明估算），其他格式明确提示装 ffmpeg，不静默失败
- **批量转 MP3**（`to-mp3`）：文件或整个文件夹批量生成转码命令，可设码率；默认只生成脚本 `to_mp3.sh` 先检查，加 `--run` 直接执行
- **裁剪片段**（`trim`）：按开始/结束时间或时长裁剪，时间可用 `90`、`1:30`、`00:01:30` 三种写法；同样默认生成脚本，加 `--run` 执行

## 怎么用

需要 Python 3.8+。查看 WAV/MP3 信息零依赖；转码与裁剪需要 ffmpeg（https://ffmpeg.org/download.html）。

```bash
# 看信息（可多个文件）
python audio_tools.py info sample_tone.mp3 sample_tone.wav

# 批量转 MP3：先生成脚本检查
python audio_tools.py to-mp3 ./录音文件夹 -o mp3输出 --bitrate 192k
# 确认无误后直接执行
python audio_tools.py to-mp3 ./录音文件夹 -o mp3输出 --run

# 裁剪 10 秒到 1 分 30 秒
python audio_tools.py trim 录音.mp3 --start 00:00:10 --end 00:01:30 --run
```

目录里 `sample_tone.wav` / `sample_tone.mp3` 是 2 秒测试音，可直接跑 `info` 验证。

## 参数一览

| 子命令 | 参数 | 说明 |
|---|---|---|
| `info` | 文件… | 查看信息，可多个 |
| `to-mp3` | 文件/文件夹… | 批量转 MP3 |
| | `-o 输出文件夹` | 默认 `mp3_out` |
| | `--bitrate` | MP3 码率，默认 192k |
| | `--run` | 直接执行（默认只生成 `to_mp3.sh`） |
| `trim` | 文件 | 裁剪单个音频 |
| | `--start` / `--end` | 开始/结束时间 |
| | `--duration` | 裁剪时长（与 `--end` 二选一） |
| | `-o 输出文件` | 默认 `<原名>_trim.mp3` |
| | `--run` | 直接执行（默认只生成 `trim.sh`） |

## 注意事项

- 默认不执行转码：先生成脚本是刻意设计，批量处理前能逐条核对命令，避免误操作。
- 没装 ffmpeg 时 `info` 对 WAV/MP3 仍可用（MP3 时长为按码率估算，VBR 文件有偏差）；转码/裁剪会打印等价命令并提示安装。
- 转码输出到新文件夹/新文件名，原文件永远不动。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

批量转码、录音切片、音频流水线这类活，可以找 77工作室 做脚本自动化，300 元起，交付含测试记录。

## 测试

```bash
python -m unittest test_audio_tools -v
```
