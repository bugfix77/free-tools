#!/usr/bin/env python3
"""log_tools.py — 日志进阶工具（77工作室免费工具）

功能：
  merge   多日志文件合并分析：按时间排序合并成一份，附来源文件标记
  trend   错误趋势：按天统计总行数/错误数/错误率，输出 Markdown 表格
  rotate  日志轮转清理：按天数找出过期日志，默认只预览，--apply 才删除

纯标准库。用法见 README.md。
"""
import argparse
import fnmatch
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime

LEVELS = ("CRITICAL", "FATAL", "ERROR", "WARN", "WARNING", "INFO", "DEBUG")
ERROR_LEVELS = {"CRITICAL", "FATAL", "ERROR"}

_DT_PATTERNS = [
    re.compile(r"(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2}):(\d{2})"),
    re.compile(r"(\d{4})/(\d{2})/(\d{2})[ T](\d{2}):(\d{2}):(\d{2})"),
    re.compile(r"(\d{4})-(\d{2})-(\d{2})"),
    re.compile(r"(\d{4})/(\d{2})/(\d{2})"),
]
_LEVEL_RE = re.compile(r"\b(CRITICAL|FATAL|ERROR|WARNING|WARN|INFO|DEBUG)\b", re.I)


def parse_datetime(line):
    """从一行日志里提取时间，找不到返回 None。"""
    for pat in _DT_PATTERNS:
        m = pat.search(line)
        if m:
            g = [int(x) for x in m.groups()]
            try:
                if len(g) == 6:
                    return datetime(g[0], g[1], g[2], g[3], g[4], g[5])
                return datetime(g[0], g[1], g[2])
            except ValueError:
                continue
    return None


def parse_level(line):
    m = _LEVEL_RE.search(line)
    if not m:
        return None
    lv = m.group(1).upper()
    if lv == "WARN":
        lv = "WARNING"
    if lv == "FATAL":
        lv = "CRITICAL"
    return lv


def read_entries(paths):
    """读多个日志文件，返回条目列表：dict(dt, level, source, text, seq)。"""
    entries = []
    seq = 0
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as f:
            for raw in f:
                text = raw.rstrip("\n")
                if not text.strip():
                    continue
                entries.append({
                    "dt": parse_datetime(text),
                    "level": parse_level(text),
                    "source": os.path.basename(path),
                    "text": text,
                    "seq": seq,
                })
                seq += 1
    return entries


def sort_entries(entries):
    """有时间的按时间排（同时间保持原顺序），没时间的排最后保持原顺序。"""
    dated = sorted((e for e in entries if e["dt"] is not None),
                   key=lambda e: (e["dt"], e["seq"]))
    undated = [e for e in entries if e["dt"] is None]
    return dated + undated


def merge_logs(paths, out_path, tag_source=True):
    entries = sort_entries(read_entries(paths))
    lines = []
    for e in entries:
        lines.append(f"[{e['source']}] {e['text']}" if tag_source else e["text"])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + ("\n" if lines else ""))
    levels = Counter(e["level"] or "UNKNOWN" for e in entries)
    return {"total": len(entries), "levels": dict(levels),
            "undated": sum(1 for e in entries if e["dt"] is None)}


def trend_by_day(paths):
    """按天统计：返回 {date_str: {'total':n,'errors':n,'levels':Counter}}，无日期行归 '无日期'。"""
    days = defaultdict(lambda: {"total": 0, "errors": 0, "levels": Counter()})
    for e in read_entries(paths):
        key = e["dt"].strftime("%Y-%m-%d") if e["dt"] else "无日期"
        days[key]["total"] += 1
        lv = e["level"] or "UNKNOWN"
        days[key]["levels"][lv] += 1
        if lv in ERROR_LEVELS:
            days[key]["errors"] += 1
    return dict(days)


def trend_markdown(days):
    rows = ["| 日期 | 总行数 | 错误数 | 错误率 | INFO | WARNING | ERROR | CRITICAL |",
            "|---|---|---|---|---|---|---|---|"]
    keys = sorted(k for k in days if k != "无日期")
    if "无日期" in days:
        keys.append("无日期")
    for k in keys:
        d = days[k]
        rate = f"{d['errors'] / d['total'] * 100:.1f}%" if d["total"] else "-"
        lv = d["levels"]
        rows.append(f"| {k} | {d['total']} | {d['errors']} | {rate} | "
                    f"{lv.get('INFO', 0)} | {lv.get('WARNING', 0)} | "
                    f"{lv.get('ERROR', 0)} | {lv.get('CRITICAL', 0)} |")
    return "\n".join(rows)


def find_old_logs(directory, days, pattern="*.log*", now=None):
    """找出修改时间早于 days 天前、匹配 pattern 的文件（只看目录第一层）。"""
    now = time.time() if now is None else now
    cutoff = now - days * 86400
    old = []
    for name in sorted(os.listdir(directory)):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            continue
        if not fnmatch.fnmatch(name, pattern):
            continue
        mtime = os.path.getmtime(path)
        if mtime < cutoff:
            old.append({"path": path, "name": name,
                        "mtime": mtime, "size": os.path.getsize(path)})
    return old


def rotate_logs(directory, days, pattern="*.log*", apply=False, now=None):
    old = find_old_logs(directory, days, pattern, now=now)
    deleted = []
    if apply:
        for item in old:
            os.remove(item["path"])
            deleted.append(item["path"])
    return {"candidates": old, "deleted": deleted,
            "total_bytes": sum(i["size"] for i in old)}


def fmt_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def main(argv=None):
    p = argparse.ArgumentParser(description="日志进阶工具：合并分析 / 错误趋势 / 轮转清理")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("merge", help="多日志按时间合并")
    m.add_argument("files", nargs="+")
    m.add_argument("-o", "--out", required=True, help="合并输出文件")
    m.add_argument("--no-tag", action="store_true", help="不加来源文件标记")

    t = sub.add_parser("trend", help="按天错误趋势")
    t.add_argument("files", nargs="+")
    t.add_argument("-o", "--out", help="把 Markdown 表格写入文件（默认只打印）")

    r = sub.add_parser("rotate", help="清理过期日志（默认预览）")
    r.add_argument("directory")
    r.add_argument("--days", type=int, default=30, help="保留天数（默认30）")
    r.add_argument("--pattern", default="*.log*", help="文件名匹配（默认 *.log*）")
    r.add_argument("--apply", action="store_true", help="真正删除（不加只预览）")

    args = p.parse_args(argv)

    if args.cmd == "merge":
        for f in args.files:
            if not os.path.isfile(f):
                print(f"文件不存在：{f}", file=sys.stderr)
                return 1
        s = merge_logs(args.files, args.out, tag_source=not args.no_tag)
        print(f"已合并 {len(args.files)} 个文件、{s['total']} 行 → {args.out}")
        print("级别分布：" + "，".join(f"{k} {v}" for k, v in sorted(s["levels"].items())))
        if s["undated"]:
            print(f"其中 {s['undated']} 行无可识别日期，已排在文件末尾。")
        return 0

    if args.cmd == "trend":
        for f in args.files:
            if not os.path.isfile(f):
                print(f"文件不存在：{f}", file=sys.stderr)
                return 1
        md = trend_markdown(trend_by_day(args.files))
        print(md)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write("# 日志错误趋势（按天）\n\n" + md + "\n")
            print(f"\n已写入 {args.out}")
        return 0

    if args.cmd == "rotate":
        if not os.path.isdir(args.directory):
            print(f"目录不存在：{args.directory}", file=sys.stderr)
            return 1
        res = rotate_logs(args.directory, args.days, args.pattern, apply=args.apply)
        if not res["candidates"]:
            print(f"没有超过 {args.days} 天的日志（匹配 {args.pattern}），无需清理。")
            return 0
        verb = "已删除" if args.apply else "将删除（预览，未删）"
        print(f"{verb} {len(res['candidates'])} 个文件，共 {fmt_size(res['total_bytes'])}：")
        for i in res["candidates"]:
            print(f"  {i['name']}  {fmt_size(i['size'])}  "
                  f"修改于 {datetime.fromtimestamp(i['mtime']).strftime('%Y-%m-%d %H:%M')}")
        if not args.apply:
            print("确认无误后加 --apply 执行删除。")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
