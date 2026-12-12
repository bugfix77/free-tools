#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""video_tools.py — 视频小工具（77工作室免费工具）

功能：
- info：查看视频时长 / 分辨率 / 编码 / 大小（优先 ffprobe，缺失时用内置 MP4 解析降级）
- extract：提取音频（需要 ffmpeg；缺失时给出安装指引与等价命令，不静默失败）
- cmds：批量生成转码命令脚本（.sh），先看再跑，支持 --run 直接执行

只处理本地文件，不联网。需要 Python 3.8+。
"""

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".flv", ".wmv", ".ts"}


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f}{unit}" if unit != "B" else f"{int(n)}B"
        n /= 1024.0
    return f"{n:.1f}TB"


def human_duration(seconds):
    if seconds is None:
        return "未知"
    seconds = float(seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    if h:
        return f"{h}时{m}分{s:.1f}秒"
    if m:
        return f"{m}分{s:.1f}秒"
    return f"{s:.1f}秒"


# ---------- ffprobe 路径 ----------

def probe_with_ffprobe(path, ffprobe="ffprobe"):
    """用 ffprobe 读信息；失败返回 None。"""
    exe = shutil.which(ffprobe) if os.sep not in ffprobe else (ffprobe if os.path.exists(ffprobe) else None)
    if not exe:
        return None
    cmd = [exe, "-v", "quiet", "-print_format", "json",
           "-show_format", "-show_streams", path]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    try:
        data = json.loads(out.stdout)
    except json.JSONDecodeError:
        return None
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), {})
    duration = None
    try:
        duration = float(fmt.get("duration") or v.get("duration"))
    except (TypeError, ValueError):
        pass
    return {
        "duration": duration,
        "width": v.get("width"),
        "height": v.get("height"),
        "video_codec": v.get("codec_name"),
        "audio_codec": a.get("codec_name"),
        "bitrate": int(fmt["bit_rate"]) if str(fmt.get("bit_rate", "")).isdigit() else None,
        "source": "ffprobe",
    }


# ---------- 内置 MP4 解析（降级） ----------

def _iter_boxes(f, end):
    while f.tell() < end:
        header = f.read(8)
        if len(header) < 8:
            return
        size, box_type = struct.unpack(">I4s", header)
        start = f.tell() - 8
        if size == 1:
            size = struct.unpack(">Q", f.read(8))[0]
        elif size == 0:
            size = end - start
        yield box_type.decode("latin1"), start, size
        f.seek(start + size)


def probe_mp4_fallback(path):
    """无 ffprobe 时解析 MP4/MOV 的 moov/mvhd/tkhd 拿时长与分辨率。"""
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            file_end = f.tell()
            f.seek(0)
            moov = None
            for btype, start, size in _iter_boxes(f, file_end):
                if btype == "moov":
                    moov = (start, size)
                    break
            if not moov:
                return None
            duration = None
            width = height = None
            f.seek(moov[0] + 8)
            for btype, start, size in _iter_boxes(f, moov[0] + moov[1]):
                if btype == "mvhd":
                    f.seek(start + 8)
                    version = f.read(1)[0]
                    f.seek(start + 8 + (20 if version == 1 else 12))
                    timescale, dur = struct.unpack(">II", f.read(8)) if version == 0 else (None, None)
                    if version == 1:
                        f.seek(start + 8 + 20)
                        timescale = struct.unpack(">I", f.read(4))[0]
                        dur = struct.unpack(">Q", f.read(8))[0]
                    if timescale:
                        duration = dur / timescale
                elif btype == "trak":
                    f.seek(start + 8)
                    for ttype, tstart, tsize in _iter_boxes(f, start + size):
                        if ttype == "tkhd":
                            f.seek(tstart + tsize - 8)
                            w, h = struct.unpack(">II", f.read(8))
                            w, h = w >> 16, h >> 16
                            if w and h:
                                width, height = w, h
            return {"duration": duration, "width": width, "height": height,
                    "video_codec": None, "audio_codec": None,
                    "bitrate": None, "source": "内置MP4解析"}
    except (OSError, struct.error):
        return None


def video_info(path, ffprobe="ffprobe"):
    info = probe_with_ffprobe(path, ffprobe)
    if info is None:
        info = probe_mp4_fallback(path)
    if info is None:
        info = {"duration": None, "width": None, "height": None,
                "video_codec": None, "audio_codec": None, "bitrate": None,
                "source": "仅文件大小"}
    info["path"] = path
    info["size"] = os.path.getsize(path) if os.path.exists(path) else 0
    return info


def format_info(info):
    lines = [f"文件：{info['path']}"]
    lines.append(f"大小：{human_size(info['size'])}")
    lines.append(f"时长：{human_duration(info['duration'])}")
    if info.get("width") and info.get("height"):
        lines.append(f"分辨率：{info['width']}x{info['height']}")
    else:
        lines.append("分辨率：未知（装 ffprobe 可读全格式）")
    if info.get("video_codec"):
        lines.append(f"视频编码：{info['video_codec']}")
    if info.get("audio_codec"):
        lines.append(f"音频编码：{info['audio_codec']}")
    if info.get("bitrate"):
        lines.append(f"码率：{info['bitrate'] // 1000} kbps")
    lines.append(f"信息来源：{info['source']}")
    return "\n".join(lines)


# ---------- 提取音频 ----------

def build_extract_command(src, dst, ffmpeg="ffmpeg", copy=True):
    if copy:
        return [ffmpeg, "-y", "-i", src, "-vn", "-c:a", "copy", dst]
    return [ffmpeg, "-y", "-i", src, "-vn", "-q:a", "2", dst]


def extract_audio(src, dst=None, ffmpeg="ffmpeg", run=True):
    """提取音频。ffmpeg 缺失时返回 (False, 指引文本)。"""
    if dst is None:
        base, _ = os.path.splitext(src)
        dst = base + ".m4a"
    cmd = build_extract_command(src, dst, ffmpeg)
    exe = shutil.which(ffmpeg) if os.sep not in ffmpeg else (ffmpeg if os.path.exists(ffmpeg) else None)
    if not exe:
        guide = (
            "未检测到 ffmpeg，无法直接提取。等价命令（装好 ffmpeg 后执行）：\n"
            f"  {' '.join(cmd)}\n"
            "安装指引：Windows 到 ffmpeg.org 下载解压后把 bin 加入 PATH；"
            "macOS 用 brew install ffmpeg；Ubuntu 用 sudo apt install ffmpeg。"
        )
        return False, guide
    if not run:
        return True, " ".join(cmd)
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        # copy 失败（如编码不兼容）时降级重编码为 mp3
        dst2 = os.path.splitext(dst)[0] + ".mp3"
        cmd2 = build_extract_command(src, dst2, ffmpeg, copy=False)
        out2 = subprocess.run(cmd2, capture_output=True, text=True)
        if out2.returncode != 0:
            return False, f"ffmpeg 提取失败：{out2.stderr.strip()[-500:]}"
        return True, dst2
    return True, dst


# ---------- 批量转码命令生成 ----------

PRESETS = {
    "mp4": ("-c:v libx264 -crf 23 -preset medium -c:a aac", ".mp4"),
    "mp4-small": ("-vf scale=-2:720 -c:v libx264 -crf 28 -preset fast -c:a aac", ".mp4"),
    "webm": ("-c:v libvpx-vp9 -crf 32 -b:v 0 -c:a libopus", ".webm"),
    "gif": ("-vf fps=12,scale=640:-1:flags=lanczos", ".gif"),
    "mp3": ("-vn -q:a 2", ".mp3"),
}


def collect_videos(target):
    if os.path.isfile(target):
        return [target]
    found = []
    for root, _dirs, files in os.walk(target):
        for name in sorted(files):
            if os.path.splitext(name)[1].lower() in VIDEO_EXTS:
                found.append(os.path.join(root, name))
    return found


def build_transcode_commands(videos, preset="mp4", out_dir="converted", ffmpeg="ffmpeg"):
    args, ext = PRESETS[preset]
    commands = []
    for src in videos:
        name = os.path.splitext(os.path.basename(src))[0] + ext
        dst = os.path.join(out_dir, name)
        commands.append(f'{ffmpeg} -y -i "{src}" {args} "{dst}"')
    return commands


def write_command_script(commands, script_path, out_dir):
    with open(script_path, "w", encoding="utf-8") as f:
        f.write("#!/usr/bin/env bash\n# 77工作室 video_tools 生成的转码脚本，先看再跑\n")
        f.write(f'mkdir -p "{out_dir}"\n')
        for c in commands:
            f.write(c + "\n")
    try:
        os.chmod(script_path, 0o755)
    except OSError:
        pass
    return script_path


# ---------- CLI ----------

def main(argv=None):
    parser = argparse.ArgumentParser(description="视频小工具：信息查看 / 提取音频 / 批量转码命令")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="ffmpeg 路径（默认从 PATH 找）")
    parser.add_argument("--ffprobe", default="ffprobe", help="ffprobe 路径（默认从 PATH 找）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="查看视频信息")
    p_info.add_argument("path", help="视频文件或文件夹")

    p_ex = sub.add_parser("extract", help="提取音频")
    p_ex.add_argument("path", help="视频文件")
    p_ex.add_argument("-o", "--output", help="输出音频路径（默认同名 .m4a）")
    p_ex.add_argument("--dry-run", action="store_true", help="只打印命令不执行")

    p_cmds = sub.add_parser("cmds", help="批量生成转码命令脚本")
    p_cmds.add_argument("path", help="视频文件或文件夹")
    p_cmds.add_argument("--preset", default="mp4", choices=sorted(PRESETS),
                        help="转码预设：mp4 / mp4-small / webm / gif / mp3")
    p_cmds.add_argument("--out-dir", default="converted", help="输出目录")
    p_cmds.add_argument("-o", "--script", default="transcode.sh", help="脚本文件名")
    p_cmds.add_argument("--run", action="store_true", help="生成后直接执行（需 ffmpeg）")

    args = parser.parse_args(argv)

    if args.cmd == "info":
        videos = collect_videos(args.path)
        if not videos:
            print("没有找到视频文件。")
            return 1
        for v in videos:
            print(format_info(video_info(v, args.ffprobe)))
            print("-" * 40)
        return 0

    if args.cmd == "extract":
        ok, result = extract_audio(args.path, args.output, args.ffmpeg, run=not args.dry_run)
        print(result if not ok or args.dry_run else f"已提取：{result}")
        return 0 if ok else 2

    if args.cmd == "cmds":
        videos = collect_videos(args.path)
        if not videos:
            print("没有找到视频文件。")
            return 1
        commands = build_transcode_commands(videos, args.preset, args.out_dir, args.ffmpeg)
        write_command_script(commands, args.script, args.out_dir)
        print(f"已生成 {len(commands)} 条转码命令：{args.script}（预设 {args.preset}）")
        if args.run:
            exe = shutil.which(args.ffmpeg) if os.sep not in args.ffmpeg else args.ffmpeg
            if not exe or not os.path.exists(str(exe)):
                print("未检测到 ffmpeg，脚本已生成但未执行。装好后运行：bash " + args.script)
                return 2
            os.makedirs(args.out_dir, exist_ok=True)
            for c in commands:
                print("执行：" + c)
                subprocess.run(c, shell=True)
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
