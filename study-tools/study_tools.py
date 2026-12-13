#!/usr/bin/env python3
"""学习小工具：闪卡生成（问答 CSV 转复习卡）、复习计划（艾宾浩斯间隔）、学习时长统计。

纯标准库。复习间隔为常用艾宾浩斯简化版（1/2/4/7/15/30 天），可按 --intervals 调整。
"""
import argparse
import csv
import random
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

DEFAULT_INTERVALS = [1, 2, 4, 7, 15, 30]


def read_csv_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_cards(path):
    """读取问答 CSV：列名支持 问题/答案、front/back、question/answer、正面/背面。"""
    rows = read_csv_rows(path)
    cards, skipped = [], 0
    for r in rows:
        front = next((r[k] for k in r if k and k.strip() in ("问题", "front", "question", "正面", "题目")), "")
        back = next((r[k] for k in r if k and k.strip() in ("答案", "back", "answer", "背面", "解析")), "")
        front, back = (front or "").strip(), (back or "").strip()
        if front and back:
            cards.append({"front": front, "back": back})
        else:
            skipped += 1
    return cards, skipped


def build_flashcards(cards, shuffle=False, seed=42):
    """生成 Markdown 复习卡（答案折叠，先自测再展开）。"""
    cards = list(cards)
    if shuffle:
        random.Random(seed).shuffle(cards)
    out = [f"# 复习卡（共 {len(cards)} 张）", "",
           "> 先默想答案，再点开核对。", ""]
    for i, c in enumerate(cards, 1):
        out.append(f"## 卡 {i}：{c['front']}")
        out.append("")
        out.append("<details><summary>展开答案</summary>")
        out.append("")
        out.append(c["back"])
        out.append("")
        out.append("</details>")
        out.append("")
    return "\n".join(out)


def build_plan(topics, start, intervals=None):
    """艾宾浩斯复习计划：每个主题按间隔生成复习日期表。"""
    intervals = intervals or DEFAULT_INTERVALS
    out = ["# 复习计划（艾宾浩斯间隔）", "",
           f"起始日：{start.isoformat()}　间隔（天）：{', '.join(map(str, intervals))}", ""]
    by_day = defaultdict(list)
    for t in topics:
        for iv in intervals:
            by_day[start + timedelta(days=iv)].append(t)
    out.append("| 日期 | 复习内容 |")
    out.append("|---|---|")
    for d in sorted(by_day):
        out.append(f"| {d.isoformat()} 周{'一二三四五六日'[d.weekday()]} | {'、'.join(by_day[d])} |")
    out.append("")
    out.append("> 间隔为简化版遗忘曲线节奏，复习时先自测、答错的主题可缩短间隔重排。")
    return "\n".join(out)


def study_stats(rows):
    """学习时长统计：总时长/按科目/按周/连续天数。rows: date, minutes, subject。"""
    total = 0
    by_subject = Counter()
    by_week = Counter()
    days = set()
    bad = 0
    for r in rows:
        try:
            d = date.fromisoformat((r.get("date") or r.get("日期") or "").strip())
            minutes = float(r.get("minutes") or r.get("分钟") or r.get("时长") or 0)
        except (ValueError, TypeError):
            bad += 1
            continue
        subject = (r.get("subject") or r.get("科目") or "未分类").strip() or "未分类"
        total += minutes
        by_subject[subject] += minutes
        iso = d.isocalendar()
        by_week[f"{iso[0]}-W{iso[1]:02d}"] += minutes
        days.add(d)
    streak = 0
    if days:
        cur = max(days)
        while cur in days:
            streak += 1
            cur -= timedelta(days=1)
    return {
        "total_minutes": total,
        "study_days": len(days),
        "avg_per_day": round(total / len(days), 1) if days else 0,
        "by_subject": dict(by_subject.most_common()),
        "by_week": dict(sorted(by_week.items())),
        "current_streak": streak,
        "bad_rows": bad,
    }


def format_stats(s):
    out = ["# 学习时长统计", "",
           f"- 总时长：{s['total_minutes']:.0f} 分钟（{s['total_minutes'] / 60:.1f} 小时）",
           f"- 学习天数：{s['study_days']} 天，日均 {s['avg_per_day']} 分钟",
           f"- 当前连续学习：{s['current_streak']} 天"]
    if s["bad_rows"]:
        out.append(f"- 跳过坏行：{s['bad_rows']} 行（日期/分钟解析失败）")
    out.append("")
    out.append("## 按科目")
    out.extend(f"- {k}：{v:.0f} 分钟" for k, v in s["by_subject"].items())
    out.append("")
    out.append("## 按周")
    out.extend(f"- {k}：{v:.0f} 分钟" for k, v in s["by_week"].items())
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="学习小工具：闪卡 / 复习计划 / 时长统计")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("cards", help="问答 CSV 生成复习卡")
    p.add_argument("csv")
    p.add_argument("--shuffle", action="store_true")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("-o", "--output")

    p = sub.add_parser("plan", help="艾宾浩斯复习计划")
    p.add_argument("--topics", required=True, help="主题，逗号分隔")
    p.add_argument("--start", help="起始日期 YYYY-MM-DD（默认今天）")
    p.add_argument("--intervals", help="间隔天数，逗号分隔（默认 1,2,4,7,15,30）")
    p.add_argument("-o", "--output")

    p = sub.add_parser("stats", help="学习时长统计（CSV: date,minutes,subject）")
    p.add_argument("csv")
    p.add_argument("-o", "--output")

    args = ap.parse_args(argv)

    if args.cmd == "cards":
        cards, skipped = load_cards(args.csv)
        if not cards:
            print("未读到有效问答行（需 问题/答案 列）", file=sys.stderr)
            return 2
        text = build_flashcards(cards, args.shuffle, args.seed)
        if skipped:
            text += f"\n> 跳过 {skipped} 行（问题或答案为空）。\n"
    elif args.cmd == "plan":
        topics = [t.strip() for t in args.topics.split(",") if t.strip()]
        start = date.fromisoformat(args.start) if args.start else date.today()
        intervals = [int(x) for x in args.intervals.split(",")] if args.intervals else None
        text = build_plan(topics, start, intervals)
    else:
        text = format_stats(study_stats(read_csv_rows(args.csv)))
    print(text)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
