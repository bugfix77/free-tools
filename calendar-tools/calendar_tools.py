#!/usr/bin/env python3
"""日历工具：日程冲突检查、ICS 日历文件生成、纪念日倒计时批量。

纯标准库，零依赖。
用法：
    python calendar_tools.py conflicts 日程.csv
    python calendar_tools.py ics 日程.csv -o 日历.ics
    python calendar_tools.py countdown 纪念日.csv
"""
import argparse
import csv
import hashlib
import re
import sys
from datetime import date, datetime, time, timedelta, timezone

TITLE_KEYS = ["标题", "事项", "名称", "title", "Title", "name", "Name"]
START_KEYS = ["开始", "开始时间", "start", "Start"]
END_KEYS = ["结束", "结束时间", "end", "End"]
LOC_KEYS = ["地点", "location", "Location"]
NOTE_KEYS = ["备注", "说明", "note", "Note", "description"]
DATE_KEYS = ["日期", "纪念日", "date", "Date"]
TYPE_KEYS = ["类型", "type", "Type"]


def pick(row, keys):
    for k in keys:
        if k in row and (row[k] or "").strip():
            return row[k].strip()
    return ""


def parse_dt(text):
    """解析日期时间，返回 (datetime, 是否全天) 或 (None, False)。"""
    s = (text or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M",
                "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(s, fmt), False
        except ValueError:
            continue
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日", "%Y%m%d"):
        try:
            d = datetime.strptime(s, fmt).date()
            return datetime.combine(d, time.min), True
        except ValueError:
            continue
    return None, False


def load_events(path):
    """读日程 CSV，返回 (事件列表, 问题列表)。全天事件结束自动 +1 天（ICS 规则）。"""
    events, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return events, ["文件没有表头"]
        for i, row in enumerate(reader, 2):
            if not row or all(not (v or "").strip() for v in row.values()):
                continue
            title = pick(row, TITLE_KEYS) or "（无标题）"
            start, all_day = parse_dt(pick(row, START_KEYS))
            end_text = pick(row, END_KEYS)
            end, _ = parse_dt(end_text) if end_text else (None, False)
            if start is None:
                problems.append(f"第 {i} 行开始时间无法识别，已跳过：{pick(row, START_KEYS)}")
                continue
            if end is None:
                end = start + (timedelta(days=1) if all_day else timedelta(hours=1))
            elif all_day:
                end = end + timedelta(days=1)  # ICS 全天事件 DTEND 为次日
            if end <= start:
                problems.append(f"第 {i} 行结束不晚于开始（{title}），已跳过")
                continue
            events.append({"title": title, "start": start, "end": end,
                           "all_day": all_day, "location": pick(row, LOC_KEYS),
                           "note": pick(row, NOTE_KEYS), "line": i})
    events.sort(key=lambda e: e["start"])
    return events, problems


def find_conflicts(events):
    """返回冲突对 [(事件A, 事件B, 重叠分钟数)]。"""
    pairs = []
    for i, a in enumerate(events):
        for b in events[i + 1:]:
            if b["start"] >= a["end"]:
                break
            overlap = (min(a["end"], b["end"]) - max(a["start"], b["start"]))
            pairs.append((a, b, int(overlap.total_seconds() // 60)))
    return pairs


def fmt_dt(e, which):
    dt = e[which]
    if e["all_day"]:
        d = dt.date() - (timedelta(days=1) if which == "end" else timedelta(0))
        return d.isoformat() + "（全天）"
    return dt.strftime("%Y-%m-%d %H:%M")


def cmd_conflicts(args):
    events, problems = load_events(args.file)
    for p in problems:
        print(p, file=sys.stderr)
    print(f"共 {len(events)} 个日程。")
    pairs = find_conflicts(events)
    if not pairs:
        print("没有时间冲突。")
        return 0
    print(f"发现 {len(pairs)} 处冲突：")
    for a, b, minutes in pairs:
        print(f"  「{a['title']}」{fmt_dt(a, 'start')} ~ {fmt_dt(a, 'end')}")
        print(f"  「{b['title']}」{fmt_dt(b, 'start')} ~ {fmt_dt(b, 'end')}")
        print(f"    重叠 {minutes} 分钟\n")
    return 1


def ics_escape(text):
    return (text.replace("\\", "\\\\").replace(";", "\\;")
            .replace(",", "\\,").replace("\n", "\\n"))


def fold_line(line):
    """按 ICS 规范把长行折行（75 字节，续行以空格开头）。"""
    encoded = line.encode("utf-8")
    if len(encoded) <= 75:
        return line
    parts, cur = [], ""
    for ch in line:
        if len((cur + ch).encode("utf-8")) > 74:
            parts.append(cur)
            cur = " " + ch
        else:
            cur += ch
    parts.append(cur)
    return "\r\n".join(parts)


def build_ics(events, now=None, cal_name="77工作室日历"):
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//77 Studio//calendar-tools//CN",
             f"X-WR-CALNAME:{ics_escape(cal_name)}"]
    for e in events:
        uid_src = f"{e['title']}|{e['start'].isoformat()}|{e['end'].isoformat()}"
        uid = hashlib.md5(uid_src.encode("utf-8")).hexdigest() + "@77studio"
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{uid}")
        lines.append(f"DTSTAMP:{stamp}")
        if e["all_day"]:
            lines.append(f"DTSTART;VALUE=DATE:{e['start'].strftime('%Y%m%d')}")
            lines.append(f"DTEND;VALUE=DATE:{e['end'].strftime('%Y%m%d')}")
        else:
            lines.append(f"DTSTART:{e['start'].strftime('%Y%m%dT%H%M%S')}")
            lines.append(f"DTEND:{e['end'].strftime('%Y%m%dT%H%M%S')}")
        lines.append(f"SUMMARY:{ics_escape(e['title'])}")
        if e["location"]:
            lines.append(f"LOCATION:{ics_escape(e['location'])}")
        if e["note"]:
            lines.append(f"DESCRIPTION:{ics_escape(e['note'])}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold_line(l) for l in lines) + "\r\n"


def cmd_ics(args):
    events, problems = load_events(args.file)
    for p in problems:
        print(p, file=sys.stderr)
    if not events:
        print("没有可用日程。", file=sys.stderr)
        return 1
    now = None
    if args.now:
        parsed, _ = parse_dt(args.now)
        if parsed is None:
            print(f"--now 无法识别：{args.now}", file=sys.stderr)
            return 1
        now = parsed.replace(tzinfo=timezone.utc)
    out = args.output or "calendar.ics"
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(build_ics(events, now=now, cal_name=args.name))
    print(f"已生成 {out}，共 {len(events)} 个日程。")
    print("导入方法：手机/电脑日历 App 里选「导入日历文件」选中它即可。")
    return 0


def next_occurrence(month, day, today):
    """下一次月-日到来的日期（2月29日非闰年按2月28日算）。"""
    def safe(year):
        try:
            return date(year, month, day)
        except ValueError:
            return date(year, month, 28)
    cand = safe(today.year)
    if cand < today:
        cand = safe(today.year + 1)
    return cand


def load_anniversaries(path):
    items, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return items, ["文件没有表头"]
        for i, row in enumerate(reader, 2):
            if not row or all(not (v or "").strip() for v in row.values()):
                continue
            name = pick(row, TITLE_KEYS) or "（无名称）"
            raw = pick(row, DATE_KEYS)
            m = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", raw)
            if m:
                year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
            else:
                m2 = re.match(r"(\d{1,2})[-/](\d{1,2})", raw)
                if not m2:
                    problems.append(f"第 {i} 行日期无法识别，已跳过：{raw}")
                    continue
                year, month, day = None, int(m2.group(1)), int(m2.group(2))
            try:
                date(2024, month, day)
            except ValueError:
                problems.append(f"第 {i} 行日期不存在，已跳过：{raw}")
                continue
            items.append({"name": name, "year": year, "month": month, "day": day,
                          "type": pick(row, TYPE_KEYS), "line": i})
    return items, problems


def cmd_countdown(args):
    items, problems = load_anniversaries(args.file)
    for p in problems:
        print(p, file=sys.stderr)
    if not items:
        print("没有可用纪念日。", file=sys.stderr)
        return 1
    today = date.today()
    if args.today:
        parsed, _ = parse_dt(args.today)
        if parsed is None:
            print(f"--today 无法识别：{args.today}", file=sys.stderr)
            return 1
        today = parsed.date()
    rows = []
    for it in items:
        nxt = next_occurrence(it["month"], it["day"], today)
        days = (nxt - today).days
        years = nxt.year - it["year"] if it["year"] else None
        rows.append((days, nxt, years, it))
    rows.sort(key=lambda r: r[0])
    print(f"今天：{today.isoformat()}，共 {len(rows)} 个纪念日（按临近排序）\n")
    print("| 名称 | 类型 | 下次日期 | 还有 | 周年 |")
    print("|---|---|---|---:|---:|")
    for days, nxt, years, it in rows:
        left = "就是今天" if days == 0 else f"{days} 天"
        yrs = f"第 {years} 年" if years else "-"
        print(f"| {it['name']} | {it['type'] or '-'} | {nxt.isoformat()} | {left} | {yrs} |")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="日历工具：冲突检查 / ICS 生成 / 纪念日倒计时")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("conflicts", help="检查日程时间冲突")
    p.add_argument("file", help="日程 CSV（标题/开始/结束，可带地点/备注）")
    p.set_defaults(func=cmd_conflicts)

    p = sub.add_parser("ics", help="由日程 CSV 生成 ICS 日历文件")
    p.add_argument("file", help="日程 CSV")
    p.add_argument("-o", "--output", help="输出文件（默认 calendar.ics）")
    p.add_argument("--name", default="77工作室日历", help="日历名称")
    p.add_argument("--now", help="生成时间（测试/复现用，如 2026-12-13 08:00）")
    p.set_defaults(func=cmd_ics)

    p = sub.add_parser("countdown", help="纪念日倒计时批量")
    p.add_argument("file", help="纪念日 CSV（名称/日期，可带类型；日期支持 YYYY-MM-DD 或 MM-DD）")
    p.add_argument("--today", help="以哪天为今天（默认系统日期）")
    p.set_defaults(func=cmd_countdown)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
