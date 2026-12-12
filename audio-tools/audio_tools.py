#!/usr/bin/env python3
"""音频小工具：查看信息、批量转 MP3、裁剪（77工作室免费工具）。

用法示例：
    python audio_tools.py info 录音.wav
    python audio_tools.py to-mp3 ./录音文件夹 -o mp3输出 --bitrate 192k
    python audio_tools.py trim 录音.mp3 --start 00:00:10 --end 00:01:30

说明：
- info 优先用 ffprobe 读全格式；没有 ffprobe 时自动降级：
  WAV 用标准库精确读取，MP3 解析帧头估算码率与时长，
  其他格式只报文件大小并提示安装 ffmpeg，不静默失败。
- to-mp3 / trim 默认只生成 ffmpeg 命令脚本（先看再跑），
  加 --run 才真正执行；原文件永远不动。
纯本地运行，不上传任何数据。
"""
import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import wave

AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".wma", ".opus", ".aiff"}


# ---------- 基础工具 ----------

def fmt_duration(seconds):
    if seconds is None:
        return "未知"
    seconds = float(seconds)
    m, s = divmod(int(round(seconds)), 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def fmt_size(nbytes):
    size = float(nbytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f}{unit}" if unit != "B" else f"{int(size)}B"
        size /= 1024


def sec_to_hms(sec):
    sec = float(sec)
    m, s = divmod(sec, 60)
    h, m = divmod(int(m), 60)
    return f"{h:02d}:{m:02d}:{s:05.2f}"


def parse_time(text):
    """把 '90' / '1:30' / '00:01:30' / '00:01:30.5' 解析成秒数。"""
    text = str(text).strip()
    parts = text.split(":")
    try:
        if len(parts) == 1:
            return float(parts[0])
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    except ValueError:
        pass
    raise ValueError(f"时间格式不对：{text}（可用 90、1:30、00:01:30）")


# ---------- info：ffprobe 优先，降级解析 ----------

def info_ffprobe(path):
    """用 ffprobe 读信息，失败返回 None。"""
    exe = shutil.which("ffprobe")
    if not exe:
        return None
    cmd = [exe, "-v", "quiet", "-print_format", "json",
           "-show_format", "-show_streams", path]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        data = json.loads(out.stdout)
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
        return None
    fmt = data.get("format", {})
    stream = next((s for s in data.get("streams", [])
                   if s.get("codec_type") == "audio"), {})
    if not fmt and not stream:
        return None
    bitrate = stream.get("bit_rate") or fmt.get("bit_rate")
    return {
        "引擎": "ffprobe",
        "格式": fmt.get("format_long_name") or fmt.get("format_name", "未知"),
        "编码": stream.get("codec_name", "未知"),
        "时长秒": float(fmt["duration"]) if fmt.get("duration") else None,
        "码率kbps": round(int(bitrate) / 1000) if bitrate else None,
        "采样率Hz": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
        "声道": stream.get("channels"),
    }


def info_wav(path):
    """标准库精确读 WAV。"""
    with wave.open(path, "rb") as w:
        frames = w.getnframes()
        rate = w.getframerate()
        channels = w.getnchannels()
        width = w.getsampwidth()
    duration = frames / rate if rate else None
    bitrate = rate * channels * width * 8 / 1000 if rate else None
    return {
        "引擎": "内置WAV解析",
        "格式": "WAV",
        "编码": "PCM",
        "时长秒": duration,
        "码率kbps": round(bitrate) if bitrate else None,
        "采样率Hz": rate,
        "声道": channels,
    }


# MP3 帧头：MPEG1 Layer III 码率表（kbps），索引 1..14
_MP3_BITRATES = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320]
_MP3_RATES = [44100, 48000, 32000]


def info_mp3(path):
    """解析 MP3 第一帧帧头估算码率/采样率，再按文件大小估算时长。

    CBR 估算准确；VBR 为近似值，报告里会注明「估算」。
    """
    with open(path, "rb") as f:
        head = f.read(10)
        offset = 0
        if head[:3] == b"ID3" and len(head) == 10:
            # ID3v2 标签大小：4 字节 syncsafe 整数
            size = ((head[6] & 0x7F) << 21 | (head[7] & 0x7F) << 14
                    | (head[8] & 0x7F) << 7 | (head[9] & 0x7F))
            offset = 10 + size
            f.seek(offset)
        data = f.read(4096)
    # 找帧同步头 0xFFEx
    for i in range(len(data) - 4):
        if data[i] == 0xFF and (data[i + 1] & 0xE0) == 0xE0:
            b1, b2 = data[i + 1], data[i + 2]
            version = (b1 >> 3) & 0x03      # 3=MPEG1
            layer = (b1 >> 1) & 0x03        # 1=Layer III
            br_idx = (b2 >> 4) & 0x0F
            sr_idx = (b2 >> 2) & 0x03
            if version != 3 or layer != 1 or br_idx in (0, 15) or sr_idx == 3:
                continue
            bitrate = _MP3_BITRATES[br_idx]
            rate = _MP3_RATES[sr_idx]
            audio_bytes = os.path.getsize(path) - offset - i
            duration = audio_bytes * 8 / (bitrate * 1000) if bitrate else None
            return {
                "引擎": "内置MP3帧头解析（时长为估算）",
                "格式": "MP3",
                "编码": "MPEG1 Layer III",
                "时长秒": duration,
                "码率kbps": bitrate,
                "采样率Hz": rate,
                "声道": None,
            }
    raise ValueError("没找到 MP3 帧头，文件可能损坏或不是标准 MP3")


def audio_info(path):
    """返回音频信息 dict（含文件大小）。"""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"文件不存在：{path}")
    info = info_ffprobe(path)
    if info is None:
        ext = os.path.splitext(path)[1].lower()
        if ext == ".wav":
            info = info_wav(path)
        elif ext == ".mp3":
            info = info_mp3(path)
        else:
            info = {
                "引擎": "无ffprobe降级",
                "格式": ext.lstrip(".").upper() or "未知",
                "编码": "未知",
                "时长秒": None,
                "码率kbps": None,
                "采样率Hz": None,
                "声道": None,
                "提示": "未检测到 ffprobe，该格式无法降级解析；安装 ffmpeg 后可读全格式（https://ffmpeg.org/download.html）",
            }
    info["文件"] = path
    info["大小"] = fmt_size(os.path.getsize(path))
    info["时长"] = fmt_duration(info.get("时长秒"))
    return info


def cmd_info(args):
    for path in args.files:
        try:
            info = audio_info(path)
        except (FileNotFoundError, ValueError, wave.Error, struct.error) as e:
            print(f"✗ {path}：{e}", file=sys.stderr)
            continue
        print(f"文件：{info['文件']}（{info['大小']}）")
        print(f"  格式：{info['格式']} / 编码：{info['编码']} / 引擎：{info['引擎']}")
        br = f"{info['码率kbps']}kbps" if info.get("码率kbps") else "未知"
        sr = f"{info['采样率Hz']}Hz" if info.get("采样率Hz") else "未知"
        ch = info.get("声道") or "未知"
        print(f"  时长：{info['时长']} / 码率：{br} / 采样率：{sr} / 声道：{ch}")
        if info.get("提示"):
            print(f"  提示：{info['提示']}")
    return 0


# ---------- 命令生成 ----------

def collect_audio(inputs):
    """把文件/文件夹输入展开成音频文件列表。"""
    files = []
    for item in inputs:
        if os.path.isdir(item):
            for name in sorted(os.listdir(item)):
                p = os.path.join(item, name)
                if os.path.isfile(p) and os.path.splitext(name)[1].lower() in AUDIO_EXTS:
                    files.append(p)
        elif os.path.isfile(item):
            files.append(item)
        else:
            print(f"跳过不存在的路径：{item}", file=sys.stderr)
    return files


def build_mp3_command(src, out_dir, bitrate="192k"):
    base = os.path.splitext(os.path.basename(src))[0]
    dst = os.path.join(out_dir, base + ".mp3")
    return ["ffmpeg", "-y", "-i", src, "-vn", "-codec:a", "libmp3lame",
            "-b:a", bitrate, dst]


def build_trim_command(src, dst, start=None, end=None, duration=None):
    cmd = ["ffmpeg", "-y"]
    if start is not None:
        cmd += ["-ss", sec_to_hms(start)]
    cmd += ["-i", src]
    if end is not None:
        cmd += ["-to", sec_to_hms(end)]
    if duration is not None:
        cmd += ["-t", sec_to_hms(duration)]
    cmd += ["-codec:a", "libmp3lame", "-q:a", "2", dst]
    return cmd


def run_or_script(commands, run, script_name):
    """--run 直接执行；否则把命令写成脚本文件供检查后手动跑。"""
    lines = [" ".join(_quote(c) for c in cmd) for cmd in commands]
    if run:
        exe = shutil.which("ffmpeg")
        if not exe:
            print("未检测到 ffmpeg，无法执行。等价命令如下，装好 ffmpeg 后可直接跑：",
                  file=sys.stderr)
            for line in lines:
                print(line)
            return 1
        ok = 0
        for cmd in commands:
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0:
                ok += 1
                print(f"✓ {cmd[-1]}")
            else:
                print(f"✗ {cmd[-1]}：{r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '失败'}",
                      file=sys.stderr)
        print(f"完成 {ok}/{len(commands)}")
        return 0 if ok == len(commands) else 1
    with open(script_name, "w", encoding="utf-8") as f:
        f.write("# 由 audio_tools.py 生成，检查无误后运行：bash " + script_name + "\n")
        f.write("\n".join(lines) + "\n")
    print(f"已生成 {len(lines)} 条命令到 {script_name}（默认不执行，先看再跑；加 --run 直接执行）")
    for line in lines:
        print(" ", line)
    return 0


def _quote(text):
    if any(c in text for c in ' \t"\'$`\\'):
        return '"' + text.replace('"', '\\"') + '"'
    return text


def cmd_to_mp3(args):
    files = collect_audio(args.inputs)
    if not files:
        print("没找到音频文件", file=sys.stderr)
        return 1
    commands = [build_mp3_command(f, args.out, args.bitrate) for f in files]
    if args.run:
        os.makedirs(args.out, exist_ok=True)
    return run_or_script(commands, args.run, "to_mp3.sh")


def cmd_trim(args):
    if not os.path.isfile(args.file):
        print(f"文件不存在：{args.file}", file=sys.stderr)
        return 1
    try:
        start = parse_time(args.start) if args.start else None
        end = parse_time(args.end) if args.end else None
        duration = parse_time(args.duration) if args.duration else None
    except ValueError as e:
        print(e, file=sys.stderr)
        return 1
    if end is not None and start is not None and end <= start:
        print("结束时间必须晚于开始时间", file=sys.stderr)
        return 1
    dst = args.output
    if not dst:
        base, ext = os.path.splitext(args.file)
        dst = base + "_trim" + (ext if ext.lower() == ".mp3" else ".mp3")
    cmd = build_trim_command(args.file, dst, start, end, duration)
    return run_or_script([cmd], args.run, "trim.sh")


def main(argv=None):
    p = argparse.ArgumentParser(description="音频小工具：信息查看 / 批量转MP3 / 裁剪（77工作室免费工具）")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="查看音频信息（时长/码率/采样率）")
    p_info.add_argument("files", nargs="+", help="音频文件，可多个")
    p_info.set_defaults(func=cmd_info)

    p_mp3 = sub.add_parser("to-mp3", help="批量生成转 MP3 命令（默认只生成脚本）")
    p_mp3.add_argument("inputs", nargs="+", help="音频文件或文件夹")
    p_mp3.add_argument("-o", "--out", default="mp3_out", help="输出文件夹，默认 mp3_out")
    p_mp3.add_argument("--bitrate", default="192k", help="MP3 码率，默认 192k")
    p_mp3.add_argument("--run", action="store_true", help="直接执行（需要 ffmpeg）")
    p_mp3.set_defaults(func=cmd_to_mp3)

    p_trim = sub.add_parser("trim", help="生成裁剪命令（默认只生成脚本）")
    p_trim.add_argument("file", help="音频文件")
    p_trim.add_argument("--start", help="开始时间，如 00:00:10 或 10")
    p_trim.add_argument("--end", help="结束时间，如 00:01:30")
    p_trim.add_argument("--duration", help="裁剪时长（与 --end 二选一）")
    p_trim.add_argument("-o", "--output", help="输出文件，默认 <原名>_trim.mp3")
    p_trim.add_argument("--run", action="store_true", help="直接执行（需要 ffmpeg）")
    p_trim.set_defaults(func=cmd_trim)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
