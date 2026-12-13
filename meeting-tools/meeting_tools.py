#!/usr/bin/env python3
"""会议小工具：会议纪要模板生成、待办提取（行动项）、会议时长统计。纯标准库。

用法示例：
  python meeting_tools.py template --title 周会 --date 2026-12-14 --attendees 张三,李四 -o 纪要.md
  python meeting_tools.py actions 纪要.md
  python meeting_tools.py actions 纪要.md --format csv -o 待办.csv
  python meeting_tools.py stats 会议记录.csv

待办提取识别：复选框「- [ ]」、待办/行动项/TODO 段落下的条目、
含「负责/截止/ddl/@负责人」的行；自动解析负责人与截止日期。
时长统计输入 CSV 列：日期,标题,开始,结束,参会人数（或 时长分钟）。
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

DATE_RE = re.compile(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})")
CN_DATE_RE = re.compile(r"(?:(\d{4})年)?(\d{1,2})月(\d{1,2})日")
TIME_RE = re.compile(r"(\d{1,2}):(\d{2})")
CHECKBOX_RE = re.compile(r"^\s*[-*]\s*\[\s\]\s*(.+)$")
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+[.、)])\s*(.+)$")
OWNER_RES = [
    re.compile(r"负责人\s*[:：]?\s*([^\s,，;；。]+)"),
    re.compile(r"由\s*([^\s,，;；。]{1,12}?)\s*负责"),
    re.compile(r"([^\s,，;；。]{1,12}?)\s*负责"),
    re.compile(r"@([^\s,，;；。@]+)"),
]
DUE_HINT_RE = re.compile(r"截止|ddl|deadline|期限|之前|前完成|前提交|前交付", re.I)
ACTION_SECTION_RE = re.compile(r"待办|行动项|行动事项|TODO|跟进事项|下一步", re.I)
DONE_HINT_RE = re.compile(r"^\s*[-*]\s*\[[xX]\]|已完成|已办结")


def build_template(title="会议纪要", meeting_date=None, attendees=(), agenda=(),
                   organizer="", location=""):
    d = meeting_date or date.today().isoformat()
    lines = [f"# {title}", "",
             "## 会议信息", "",
             f"- 日期：{d}",
             f"- 主持：{organizer or '（填写）'}",
             f"- 地点/方式：{location or '（填写）'}",
             f"- 参会人：{', '.join(attendees) if attendees else '（填写）'}",
             "- 开始时间：",
             "- 结束时间：", "",
             "## 议程", ""]
    if agenda:
        lines += [f"{i}. {a}" for i, a in enumerate(agenda, 1)]
    else:
        lines += ["1. （议题一）", "2. （议题二）"]
    lines += ["", "## 讨论记录", "",
              "- （要点：结论先行，数据注明来源）", "",
              "## 决议", "",
              "- （决定了什么、为什么）", "",
              "## 待办事项", "",
              "| 事项 | 负责人 | 截止日期 | 状态 |",
              "|---|---|---|---|",
              "| （示例）整理会议数据并发出 |  |  | 待办 |", "",
              "## 下次会议", "",
              "- 时间：",
              "- 议题：", ""]
    return "\n".join(lines)


def _parse_due(text, default_year=None):
    m = DATE_RE.search(text)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            return None
    m = CN_DATE_RE.search(text)
    if m and DUE_HINT_RE.search(text):
        year = int(m.group(1)) if m.group(1) else (default_year or date.today().year)
        try:
            return date(year, int(m.group(2)), int(m.group(3))).isoformat()
        except ValueError:
            return None
    return None


def _parse_owner(text):
    for rx in OWNER_RES:
        m = rx.search(text)
        if m:
            return m.group(1).strip()
    return ""


def _clean_action(text):
    t = text.strip()
    t = re.sub(r"负责人\s*[:：]?\s*[^\s,，;；。]+", "", t)
    t = re.sub(r"^由\s*[^\s,，;；。]{1,12}?\s*负责", "", t)
    t = re.sub(r"^[^\s,，;；。]{1,12}?\s*负责", "", t)
    t = re.sub(r"@([^\s,，;；。@]+)", "", t)
    t = re.sub(r"(截止|ddl|deadline)\s*[:：]?\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}", "", t, flags=re.I)
    t = re.sub(r"(截止|ddl|deadline)\s*[:：]?\s*(?:\d{4}年)?\d{1,2}月\d{1,2}日", "", t, flags=re.I)
    t = re.sub(r"[，,]?\s*(?:\d{4}年)?\d{1,2}月\d{1,2}日前?(完成|提交|交付|搞定)?", "", t)
    t = re.sub(r"[，,]?\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}前?(完成|提交|交付|搞定)?", "", t)
    t = re.sub(r"\s+", " ", t).strip(" ，,;；。")
    return t


def extract_actions(text, default_year=None):
    """从纪要文本提取行动项：返回 [{事项, 负责人, 截止, 行号, 原文}]。

    命中规则（任一）：未勾选复选框；待办/行动项段落下的条目行；
    含负责人/截止提示的行。已勾选完成项与表头分隔行跳过。
    """
    actions = []
    in_action_section = False
    seen = set()
    for i, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        if re.match(r"^#{1,6}\s", line) or (len(line) <= 20 and ACTION_SECTION_RE.search(line)
                                            and not BULLET_RE.match(line)):
            in_action_section = bool(ACTION_SECTION_RE.search(line))
            continue
        if DONE_HINT_RE.search(line):
            continue
        if set(line) <= set("|-: "):
            continue
        content = None
        m = CHECKBOX_RE.match(raw)
        if m:
            content = m.group(1).strip()
        else:
            bm = BULLET_RE.match(raw)
            candidate = bm.group(1).strip() if bm else line
            if candidate.startswith("|"):
                cells = [c.strip() for c in candidate.strip("|").split("|")]
                if cells and cells[0] not in ("事项", "待办", ""):
                    owner = cells[1] if len(cells) > 1 else ""
                    due = _parse_due(cells[2], default_year) if len(cells) > 2 else None
                    key = (cells[0], i)
                    if key not in seen:
                        seen.add(key)
                        actions.append({"task": cells[0], "owner": owner,
                                        "due": due, "line": i, "raw": candidate})
                continue
            if in_action_section and bm:
                content = candidate
            elif ("负责" in candidate or "@" in candidate or
                  (DUE_HINT_RE.search(candidate) and _parse_due(candidate, default_year))):
                content = candidate
        if content:
            task = _clean_action(content)
            if not task:
                continue
            key = (task, i)
            if key in seen:
                continue
            seen.add(key)
            actions.append({"task": task, "owner": _parse_owner(content),
                            "due": _parse_due(content, default_year),
                            "line": i, "raw": content})
    return actions


def parse_duration_text(text):
    """从纪要文本解析时长分钟：优先「时长：X分钟/小时」，其次开始-结束时间差。"""
    m = re.search(r"时长\s*[:：]?\s*(\d+(?:\.\d+)?)\s*(分钟|分|小时|h)", text, re.I)
    if m:
        v = float(m.group(1))
        return int(round(v * 60)) if m.group(2) in ("小时", "h") else int(round(v))
    start = re.search(r"(?:开始(?:时间)?|start)\s*[:：]?\s*(\d{1,2}):(\d{2})", text, re.I)
    end = re.search(r"(?:结束(?:时间)?|end)\s*[:：]?\s*(\d{1,2}):(\d{2})", text, re.I)
    if start and end:
        s = int(start.group(1)) * 60 + int(start.group(2))
        e = int(end.group(1)) * 60 + int(end.group(2))
        if e < s:
            e += 24 * 60
        return e - s
    return None


def _row_minutes(row):
    dur = row.get("时长分钟") or row.get("duration") or row.get("时长") or ""
    dur = str(dur).strip()
    if dur:
        try:
            return int(round(float(dur)))
        except ValueError:
            pass
    start = str(row.get("开始") or row.get("start") or "")
    end = str(row.get("结束") or row.get("end") or "")
    sm, em = TIME_RE.search(start), TIME_RE.search(end)
    if sm and em:
        s = int(sm.group(1)) * 60 + int(sm.group(2))
        e = int(em.group(1)) * 60 + int(em.group(2))
        if e < s:
            e += 24 * 60
        return e - s
    return None


def meeting_stats(rows):
    """会议时长统计：rows 为字典列表（日期/标题/开始/结束或时长分钟/参会人数）。"""
    meetings = []
    skipped = 0
    for r in rows:
        minutes = _row_minutes(r)
        if minutes is None:
            skipped += 1
            continue
        try:
            people = int(float(str(r.get("参会人数") or r.get("attendees") or 1).strip() or 1))
        except ValueError:
            people = 1
        d = str(r.get("日期") or r.get("date") or "")[:7]
        meetings.append({"date": str(r.get("日期") or r.get("date") or ""),
                         "month": d, "title": str(r.get("标题") or r.get("title") or ""),
                         "minutes": minutes, "people": people})
    if not meetings:
        return None
    total = sum(m["minutes"] for m in meetings)
    by_month = defaultdict(lambda: {"count": 0, "minutes": 0})
    for m in meetings:
        by_month[m["month"]]["count"] += 1
        by_month[m["month"]]["minutes"] += m["minutes"]
    longest = max(meetings, key=lambda m: m["minutes"])
    return {
        "count": len(meetings), "skipped": skipped,
        "total_minutes": total,
        "avg_minutes": round(total / len(meetings), 1),
        "person_minutes": sum(m["minutes"] * m["people"] for m in meetings),
        "longest": longest,
        "by_month": dict(sorted(by_month.items())),
    }


def build_stats_report(stats):
    lines = ["# 会议时长统计", "",
             f"- 会议数：{stats['count']}" + (f"（跳过无时长记录 {stats['skipped']}）" if stats["skipped"] else ""),
             f"- 总时长：{stats['total_minutes']} 分钟（{stats['total_minutes'] / 60:.1f} 小时）",
             f"- 平均时长：{stats['avg_minutes']} 分钟",
             f"- 人时成本：{stats['person_minutes']} 人·分钟（{stats['person_minutes'] / 60:.1f} 人·小时）",
             f"- 最长会议：{stats['longest']['title']}（{stats['longest']['date']}，{stats['longest']['minutes']} 分钟）",
             "", "## 按月", "",
             "| 月份 | 会议数 | 总分钟 |", "|---|---|---|"]
    for month, v in stats["by_month"].items():
        lines.append(f"| {month or '未知'} | {v['count']} | {v['minutes']} |")
    return "\n".join(lines) + "\n"


def cmd_template(args):
    agenda = [x.strip() for x in (args.agenda or "").split(",") if x.strip()]
    attendees = [x.strip() for x in (args.attendees or "").split(",") if x.strip()]
    text = build_template(args.title, args.date, attendees, agenda,
                          args.organizer, args.location)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"模板已写入 {args.output}")
    print(text)
    return 0


def cmd_actions(args):
    text = Path(args.input).read_text(encoding="utf-8-sig")
    actions = extract_actions(text, default_year=args.year)
    if not actions:
        print("未提取到待办事项（识别规则：复选框/待办段落/含负责人或截止提示的行）")
        return 1
    if args.format == "csv":
        out_lines = ["事项,负责人,截止日期,原文行号"]
        for a in actions:
            out_lines.append(f"{a['task']},{a['owner']},{a['due'] or ''},{a['line']}")
        out = "\n".join(out_lines) + "\n"
    else:
        lines = [f"# 待办事项（共 {len(actions)} 项）", "",
                 "| 事项 | 负责人 | 截止日期 |", "|---|---|---|"]
        for a in actions:
            lines.append(f"| {a['task']} | {a['owner'] or '（未指定）'} | {a['due'] or '（未指定）'} |")
        out = "\n".join(lines) + "\n"
    if args.output:
        Path(args.output).write_text(out, encoding="utf-8")
        print(f"已提取 {len(actions)} 项待办 → {args.output}")
    print(out)
    return 0


def cmd_stats(args):
    p = Path(args.input)
    if p.suffix.lower() == ".csv":
        with open(p, encoding="utf-8-sig", newline="") as f:
            rows = [{k.strip(): (v or "") for k, v in r.items() if k}
                    for r in csv.DictReader(f)]
        stats = meeting_stats(rows)
        if stats is None:
            print("没有可统计的会议记录（需 开始/结束 或 时长分钟 列）", file=sys.stderr)
            return 2
        report = build_stats_report(stats)
    else:
        minutes = parse_duration_text(p.read_text(encoding="utf-8-sig"))
        if minutes is None:
            print("纪要里没找到时长（需「时长：X分钟」或开始/结束时间）", file=sys.stderr)
            return 2
        report = f"# 会议时长\n\n- 本场时长：{minutes} 分钟（{minutes / 60:.1f} 小时）\n"
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"统计已写入 {args.output}")
    print(report)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="会议小工具：纪要模板/待办提取/时长统计")
    sub = p.add_subparsers(dest="cmd", required=True)

    pt = sub.add_parser("template", help="生成会议纪要模板")
    pt.add_argument("--title", default="会议纪要")
    pt.add_argument("--date", help="YYYY-MM-DD（默认今天）")
    pt.add_argument("--attendees", help="参会人，逗号分隔")
    pt.add_argument("--agenda", help="议程，逗号分隔")
    pt.add_argument("--organizer", default="")
    pt.add_argument("--location", default="")
    pt.add_argument("-o", "--output")
    pt.set_defaults(func=cmd_template)

    pa = sub.add_parser("actions", help="从纪要提取待办事项")
    pa.add_argument("input")
    pa.add_argument("--format", choices=["md", "csv"], default="md")
    pa.add_argument("--year", type=int, help="「M月D日」截止日期的默认年份")
    pa.add_argument("-o", "--output")
    pa.set_defaults(func=cmd_actions)

    ps = sub.add_parser("stats", help="会议时长统计（CSV 多场 / 纪要文本单场）")
    ps.add_argument("input")
    ps.add_argument("-o", "--output")
    ps.set_defaults(func=cmd_stats)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
