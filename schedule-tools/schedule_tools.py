#!/usr/bin/env python3
"""77工作室 排班工具：按规则生成排班表（轮班/避开休息日/连班上限），导出 CSV 与打印版。"""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import date, timedelta


def parse_date(s):
    return date.fromisoformat(s)


def build_schedule(staff, start, days, shifts_per_day=1, rest_weekdays=(), max_consecutive=5, unavailable=None):
    """轮班排班：每天 shifts_per_day 人，避开 rest_weekdays（0=周一），
    每人连续上班不超过 max_consecutive 天，unavailable={姓名: {日期}} 请假。
    返回 (rows, warnings)：rows=[(日期, 星期, [当班人])]"""
    unavailable = unavailable or {}
    rest = set(rest_weekdays)
    counts = defaultdict(int)
    streak = defaultdict(int)
    last_idx = -1
    rows, warnings = [], []
    for d in range(days):
        day = start + timedelta(days=d)
        if day.weekday() in rest:
            rows.append((day, []))
            for name in staff:
                streak[name] = 0
            continue
        # 候选排序：班次少优先、连班少优先、轮转顺序
        candidates = [n for n in staff if day not in unavailable.get(n, set()) and streak[n] < max_consecutive]
        candidates.sort(key=lambda n: (counts[n], streak[n], staff.index(n)))
        chosen = candidates[:shifts_per_day]
        if len(chosen) < shifts_per_day:
            warnings.append(f"{day} 可排人数不足：需要 {shifts_per_day}，实际 {len(chosen)}（其余连班上限或请假）")
            # 放宽连班上限补人（请假仍避开）
            extra = [n for n in staff if n not in chosen and day not in unavailable.get(n, set())]
            extra.sort(key=lambda n: (counts[n], staff.index(n)))
            chosen += extra[:shifts_per_day - len(chosen)]
        for name in staff:
            if name in chosen:
                counts[name] += 1
                streak[name] += 1
            else:
                streak[name] = 0
        rows.append((day, chosen))
    return rows, warnings, dict(counts)


WEEK = "一二三四五六日"


def render(rows, counts, title="排班表"):
    lines = [f"# {title}", "", "| 日期 | 星期 | 当班 |", "|---|---|---|"]
    for day, chosen in rows:
        lines.append(f"| {day} | 周{WEEK[day.weekday()]} | {'、'.join(chosen) if chosen else '休息'} |")
    lines += ["", "## 班次统计", ""]
    for name, c in sorted(counts.items(), key=lambda x: -x[1]):
        lines.append(f"- {name}：{c} 班")
    return "\n".join(lines)


def cmd_make(args):
    staff = [s.strip() for s in args.staff.split(",") if s.strip()]
    if not staff:
        print("至少需要 1 名员工", file=sys.stderr)
        return 2
    start = parse_date(args.start)
    rest = [int(x) for x in args.rest.split(",")] if args.rest else []
    unavailable = {}
    for item in args.off or []:
        name, _, ds = item.partition(":")
        unavailable.setdefault(name.strip(), set()).add(parse_date(ds.strip()))
    rows, warnings, counts = build_schedule(
        staff, start, args.days, shifts_per_day=args.per_day,
        rest_weekdays=rest, max_consecutive=args.max_consecutive, unavailable=unavailable)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["日期", "星期", "当班"])
            for day, chosen in rows:
                w.writerow([day, f"周{WEEK[day.weekday()]}", "、".join(chosen) if chosen else "休息"])
        print(f"CSV 已写出 {args.csv}")
    print(render(rows, counts, title=args.title))
    for w in warnings:
        print(f"⚠ {w}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="排班工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("make", help="生成排班表")
    p.add_argument("--staff", required=True, help="员工名单，逗号分隔")
    p.add_argument("--start", required=True, help="起始日期 YYYY-MM-DD")
    p.add_argument("--days", type=int, default=7)
    p.add_argument("--per-day", type=int, default=1, help="每天当班人数")
    p.add_argument("--rest", default="", help="休息星期（0=周一…6=周日，逗号分隔，如 5,6 周末休）")
    p.add_argument("--max-consecutive", type=int, default=5, help="连班上限")
    p.add_argument("--off", action="append", help="请假：姓名:YYYY-MM-DD（可多个）")
    p.add_argument("--csv", help="导出 CSV 路径")
    p.add_argument("--title", default="排班表")
    p.set_defaults(func=cmd_make)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
