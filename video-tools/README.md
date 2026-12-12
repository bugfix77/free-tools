# video_tools.py — 视频小工具

> 77工作室免费小工具：看视频信息、提取音频、批量生成转码命令，先看再跑。

## 它能做什么

- **info 看信息**：时长、分辨率、视频/音频编码、码率、文件大小。优先用 ffprobe 读全格式；没装 ffprobe 时，MP4/MOV 自动降级用内置解析读时长与分辨率，不装任何东西也能用
- **extract 提音频**：把视频里的声音提取成音频文件（默认无损复制音轨，失败自动降级重编码 MP3）。需要 ffmpeg；没装时会明确告诉你等价命令和安装方法，不会静默失败
- **cmds 批量转码命令**：给一个文件夹，生成一份转码脚本（.sh），5 种预设：标准 MP4、压缩版 MP4（720p）、WebM、GIF、MP3。脚本先看再跑，也可以 `--run` 直接执行

## 怎么用

需要 Python 3.8+。info 读 MP4 不需要任何依赖；extract 与实际转码需要 ffmpeg（安装：Windows 到 ffmpeg.org 下载解压后把 bin 加入 PATH；macOS `brew install ffmpeg`；Ubuntu `sudo apt install ffmpeg`）。

```bash
# 看单个视频信息
python video_tools.py info 录像.mp4

# 看整个文件夹的视频信息
python video_tools.py info ./videos

# 提取音频（生成 录像.m4a）
python video_tools.py extract 录像.mp4

# 只打印提取命令，不执行
python video_tools.py extract 录像.mp4 --dry-run

# 给文件夹生成压缩转码脚本（720p），看过再跑
python video_tools.py cmds ./videos --preset mp4-small
bash transcode.sh

# 生成并直接执行
python video_tools.py cmds ./videos --preset mp4 --run
```

目录里 `sample.mp4` 是示例视频（2 秒测试画面+440Hz 音调），可直接试：`python video_tools.py info sample.mp4`。

## 参数一览

| 子命令 | 参数 | 说明 |
|---|---|---|
| `info` | `路径` | 视频文件或文件夹（递归找视频） |
| `extract` | `路径`、`-o 输出`、`--dry-run` | 输出默认同名 .m4a |
| `cmds` | `路径`、`--preset`、`--out-dir`、`-o 脚本名`、`--run` | 预设：mp4 / mp4-small / webm / gif / mp3 |
| 全局 | `--ffmpeg 路径`、`--ffprobe 路径` | 指定工具位置（默认从 PATH 找） |

## 注意事项

- 转码脚本默认只生成不执行，打开看过命令没问题再 `bash transcode.sh`，避免误覆盖；输出统一进 `converted/` 目录，原视频不动。
- extract 无损复制音轨时输出 .m4a；源音轨编码不兼容会自动改走 MP3 重编码。
- 内置 MP4 解析只读时长与分辨率（编码、码率读不到）；要读 MKV/AVI 等格式的完整信息请装 ffprobe（随 ffmpeg 一起提供）。
- 本工具只处理本地文件，不联网、不上传视频。

## 关于 77工作室

77工作室做小而可验证的修复与自动化：先复现，再修复，用测试证明。
服务：Python/JS Bug修复（100 元起）、Excel/CSV 数据清洗与报表（200 元起）、脚本自动化（300 元起）、月度维护包（499 元/月）、电商周报包（399 元/月）。
每单交付含代码、测试记录与根因说明，结果可自己复核。

- GitHub：https://github.com/bugfix77
- 免费工具合集：https://github.com/bugfix77/free-tools

批量转码、视频巡检、媒体文件整理这类重复活，可以找 77工作室 做脚本自动化，300 元起，交付源码与测试记录。

## 测试

```bash
python -m unittest test_video_tools -v
```
