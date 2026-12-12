#!/usr/bin/env python3
"""77工作室免费小工具：日志分析。

功能：
- 统计日志级别分布（DEBUG/INFO/WARNING/ERROR/CRITICAL）
- Top错误信息排行（自动归一化：去掉数字、ID、IP等可变部分再聚合）
- 按小时统计日志流量与错误量
- 输出Markdown分析报告

支持常见日志格式：ISO时间、2026-12-13 05:00:00、05:00:00 等；
级别识别不区分大小写，WARN 计入 WARNING，FATAL 计入 CRITICAL。

作者：77工作室 https://github.com/bugfix77/free-tools
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

LEVEL_ALIASES = {
    "DEBUG": "DEBUG",
    "INFO": "INFO",
    "WARN": "WARNING",
    "WARNING": "WARNING",
    "ERROR": "ERROR",
    "ERR": "ERROR",
    "CRITICAL": "CRITICAL",
    "FATAL": "CRITICAL",
}
LEVEL_ORDER = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
ERROR_LEVELS = {"ERROR", "CRITICAL"}

_LEVEL_RE = re.compile(
    r"\b(DEBUG|INFO|WARN|WARNING|ERROR|ERR|CRITICAL|FATAL)\b", re.IGNORECASE
)
# 时间：优先匹配完整日期时间，其次纯时间
_DATETIME_RE = re.compile(
    r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?"
)
_TIME_RE = re.compile(r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?\b")
# 归一化：把可变部分替换为占位符，让同类错误能聚合
_NORM_RULES = [
    (re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b"), "<IP>"),
    (re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,}\b"), "<UUID>"),
    (re.compile(r"\b0x[0-9a-fA-F]+\b"), "<HEX>"),
    (re.compile(r"'[^']*'|\"[^\"]*\""), "<STR>"),
    (re.compile(r"\b\d+(?:\.\d+)?(?:ms|s|m|h|KB|MB|GB|%)?\b"), "<NUM>"),
    (re.compile(r"\s+"), " "),
]


def normalize_message(message: str) -> str:
    text = message.strip()
    for pattern, repl in _NORM_RULES:
        text = pattern.sub(repl, text)
    return text.strip(" :-|[]()")


def parse_line(line: str) -> dict:
    """Parse one log line into {level, hour, message, raw}."""
    level_match = _LEVEL_RE.search(line)
    level = LEVEL_ALIASES[level_match.group(1).upper()] if level_match else "UNKNOWN"

    hour = None
    dt_match = _DATETIME_RE.search(line)
    if dt_match:
        hour = int(dt_match.group(4))
    else:
        time_match = _TIME_RE.search(line)
        if time_match:
            hour = int(time_match.group(1))

    # 消息部分：级别词之后的内容；没有级别词则整行
    if level_match:
        message = line[level_match.end() :].lstrip(" :-|[]()")
    else:
        message = line.strip()
    return {"level": level, "hour": hour, "message": message, "raw": line.rstrip("\n")}


def analyze_log(path: str | Path, top_n: int = 10) -> dict:
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"日志文件不存在：{path}")

    level_counts: Counter = Counter()
    error_messages: Counter = Counter()
    hourly_total: Counter = Counter()
    hourly_errors: Counter = Counter()
    total_lines = 0
    unknown_lines = 0
    examples: dict[str, str] = {}

    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip():
                continue
            total_lines += 1
            entry = parse_line(line)
            level_counts[entry["level"]] += 1
            if entry["level"] == "UNKNOWN":
                unknown_lines += 1
            if entry["hour"] is not None:
                hourly_total[entry["hour"]] += 1
                if entry["level"] in ERROR_LEVELS:
                    hourly_errors[entry["hour"]] += 1
            if entry["level"] in ERROR_LEVELS and entry["message"]:
                key = normalize_message(entry["message"])
                if key:
                    error_messages[key] += 1
                    examples.setdefault(key, entry["raw"])

    return {
        "file": str(path),
        "total_lines": total_lines,
        "unknown_lines": unknown_lines,
        "level_counts": dict(level_counts),
        "top_errors": [
            {"message": msg, "count": count, "example": examples.get(msg, "")}
            for msg, count in error_messages.most_common(top_n)
        ],
        "hourly_total": dict(sorted(hourly_total.items())),
        "hourly_errors": dict(sorted(hourly_errors.items())),
        "error_total": sum(level_counts.get(l, 0) for l in ERROR_LEVELS),
    }


def render_report(result: dict) -> str:
    total = result["total_lines"] or 1
    lines = [
        "# 日志分析报告",
        "",
        f"- 文件：{result['file']}",
        f"- 总行数：{result['total_lines']}（未识别级别：{result['unknown_lines']}）",
        f"- 错误总数（ERROR+CRITICAL）：{result['error_total']}（{result['error_total'] / total:.1%}）",
        "",
        "## 级别分布",
        "",
        "| 级别 | 数量 | 占比 |",
        "|---|---|---|",
    ]
    for level in LEVEL_ORDER + (["UNKNOWN"] if result["unknown_lines"] else []):
        count = result["level_counts"].get(level, 0)
        lines.append(f"| {level} | {count} | {count / total:.1%} |")

    lines += ["", f"## Top错误信息（前{len(result['top_errors'])}）", ""]
    if result["top_errors"]:
        lines += ["| 排名 | 次数 | 错误信息（已归一化） |", "|---|---|---|"]
        for i, item in enumerate(result["top_errors"], 1):
            msg = item["message"].replace("|", "\\|")
            lines.append(f"| {i} | {item['count']} | {msg} |")
        lines += ["", "示例原文：", ""]
        for i, item in enumerate(result["top_errors"][:3], 1):
            lines.append(f"{i}. `{item['example']}`")
    else:
        lines.append("未发现ERROR/CRITICAL日志。")

    lines += ["", "## 按小时流量", ""]
    if result["hourly_total"]:
        lines += ["| 小时 | 日志量 | 错误量 | 错误率 |", "|---|---|---|---|"]
        for hour, count in result["hourly_total"].items():
            errors = result["hourly_errors"].get(hour, 0)
            rate = f"{errors / count:.1%}" if count else "-"
            lines.append(f"| {hour:02d}:00 | {count} | {errors} | {rate} |")
    else:
        lines.append("日志中未解析到时间信息。")

    lines += ["", "---", "由77工作室日志分析工具生成 · https://github.com/bugfix77/free-tools"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="77工作室 日志分析工具")
    parser.add_argument("input", help="日志文件路径")
    parser.add_argument("--top", type=int, default=10, help="Top错误显示条数（默认10）")
    parser.add_argument("-o", "--output", default=None, help="把Markdown报告写入该文件")
    args = parser.parse_args(argv)
    try:
        result = analyze_log(args.input, top_n=args.top)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    report = render_report(result)
    print(report)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"\n报告已写入 {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
