#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
invoice_tools.py — 发票整理工具（77工作室免费小工具）

功能：
  1. scan     扫描发票文件夹，从文件名识别日期与金额，生成台账 CSV
              （文件名 / 日期 / 金额 / 备注），并打印按月汇总
  2. rename   按「日期_金额_序号」批量重命名发票文件（默认预览，--apply 才执行）
  3. summary  读台账 CSV，输出按月汇总（张数、金额合计）

日期识别：2026-12-01、20261201、2026年12月1日、2026.12.01、2026/12/01
金额识别：¥123.45、123.45元、1,234.56、_88.5_ 等；识别不到时台账留空并注明，
日期识别不到时用文件修改时间兜底并在备注里标明。

用法：
  python invoice_tools.py scan 发票文件夹
  python invoice_tools.py scan 发票文件夹 -o 台账.csv
  python invoice_tools.py rename 发票文件夹            # 预览
  python invoice_tools.py rename 发票文件夹 --apply    # 执行
  python invoice_tools.py summary 台账.csv

纯标准库，Python 3.8+。只改文件名与生成台账，不读取发票内容。
"""

import argparse
import csv
import os
import re
import sys
from collections import defaultdict
from datetime import date, datetime

DEFAULT_EXTS = {".pdf", ".jpg", ".jpeg", ".png", ".ofd", ".xml", ".tif", ".tiff"}

DATE_PATTERNS = [
    # 2026-12-01 / 2026/12/01 / 2026.12.01
    re.compile(r"(20\d{2})[-/.](\d{1,2})[-/.](\d{1,2})"),
    # 2026年12月1日
    re.compile(r"(20\d{2})年(\d{1,2})月(\d{1,2})日"),
    # 20261201
    re.compile(r"(20\d{2})(\d{2})(\d{2})"),
]

AMOUNT_PATTERNS = [
    # ¥123.45 / ￥1,234.56
    re.compile(r"[¥￥]\s*([\d,]+\.\d{1,2})"),
    # 123.45元
    re.compile(r"([\d,]+\.\d{1,2})\s*元"),
    # 66元（整数金额）
    re.compile(r"([\d,]+)\s*元"),
    # 裸金额：带小数点的数字（排除日期片段后匹配）
    re.compile(r"(?<![\d.])(\d[\d,]*\.\d{2})(?![\d])"),
    # 整数金额：_88_ / -88- 等分隔符包围的数字
    re.compile(r"[_\-\s](\d{1,7})[_\-\s]"),
]


def parse_date_from_name(name):
    """从文件名识别日期，返回 date 或 None。"""
    for pat in DATE_PATTERNS:
        m = pat.search(name)
        if m:
            y, mo, d = (int(x) for x in m.groups())
            try:
                return date(y, mo, d)
            except ValueError:
                continue
    return None


def parse_amount_from_name(name):
    """从文件名识别金额，返回 float 或 None。先剔除日期片段避免误读。"""
    cleaned = name
    for pat in DATE_PATTERNS:
        cleaned = pat.sub(" ", cleaned)
    for pat in AMOUNT_PATTERNS:
        m = pat.search(cleaned)
        if m:
            try:
                return float(m.group(1).replace(",", ""))
            except ValueError:
                continue
    return None


def collect_invoices(folder, exts=None, recursive=False):
    """收集发票文件，返回记录列表（dict：path/name/date/amount/notes）。"""
    exts = exts or DEFAULT_EXTS
    records = []
    if recursive:
        paths = []
        for root, _dirs, files in os.walk(folder):
            for f in files:
                paths.append(os.path.join(root, f))
    else:
        paths = [os.path.join(folder, f) for f in os.listdir(folder)
                 if os.path.isfile(os.path.join(folder, f))]
    for path in sorted(paths):
        name = os.path.basename(path)
        if os.path.splitext(name)[1].lower() not in exts:
            continue
        notes = []
        d = parse_date_from_name(name)
        if d is None:
            d = datetime.fromtimestamp(os.path.getmtime(path)).date()
            notes.append("日期按文件修改时间")
        amount = parse_amount_from_name(name)
        if amount is None:
            notes.append("未识别金额")
        records.append({
            "path": path, "name": name, "date": d,
            "amount": amount, "notes": "；".join(notes),
        })
    records.sort(key=lambda r: (r["date"], r["name"]))
    return records


def monthly_summary(records):
    """按月汇总：返回 [(YYYY-MM, 张数, 已识别金额合计, 未识别张数)]。"""
    buckets = defaultdict(lambda: {"count": 0, "total": 0.0, "unknown": 0})
    for r in records:
        key = r["date"].strftime("%Y-%m")
        b = buckets[key]
        b["count"] += 1
        if r["amount"] is None:
            b["unknown"] += 1
        else:
            b["total"] += r["amount"]
    return [(k, buckets[k]["count"], round(buckets[k]["total"], 2),
             buckets[k]["unknown"]) for k in sorted(buckets)]


def write_ledger(records, out_path):
    """写台账 CSV（utf-8-sig，Excel 直接打开不乱码）。"""
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["文件名", "日期", "金额", "备注"])
        for r in records:
            w.writerow([
                r["name"],
                r["date"].isoformat(),
                f"{r['amount']:.2f}" if r["amount"] is not None else "",
                r["notes"],
            ])


def read_ledger(path):
    """读台账 CSV（兼容中英表头），返回记录列表。"""
    aliases = {"文件名": "name", "filename": "name", "日期": "date", "date": "date",
               "金额": "amount", "amount": "amount", "备注": "notes", "note": "notes"}
    records = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldmap = {h: aliases.get(h.strip(), h.strip()) for h in (reader.fieldnames or [])}
        for row in reader:
            r = {fieldmap[k]: (v or "").strip() for k, v in row.items() if k}
            try:
                d = date.fromisoformat(r.get("date", ""))
            except ValueError:
                continue
            amount = None
            if r.get("amount"):
                try:
                    amount = float(r["amount"].replace(",", ""))
                except ValueError:
                    pass
            records.append({"name": r.get("name", ""), "date": d,
                            "amount": amount, "notes": r.get("notes", "")})
    return records


def plan_renames(records):
    """生成重命名计划：YYYY-MM-DD_金额_序号.ext，冲突自动加后缀。"""
    plan = []
    used = set()
    counters = defaultdict(int)
    for r in records:
        ext = os.path.splitext(r["name"])[1].lower()
        amount_part = f"{r['amount']:.2f}" if r["amount"] is not None else "未知金额"
        key = (r["date"].isoformat(), amount_part)
        counters[key] += 1
        base = f"{key[0]}_{amount_part}_{counters[key]:02d}"
        new_name = base + ext
        folder = os.path.dirname(r["path"])
        n = 1
        while os.path.join(folder, new_name) in used or (
                os.path.exists(os.path.join(folder, new_name))
                and os.path.join(folder, new_name) != r["path"]):
            n += 1
            new_name = f"{base}_{n}{ext}"
        used.add(os.path.join(folder, new_name))
        plan.append((r["path"], os.path.join(folder, new_name)))
    return plan


def apply_renames(plan):
    """执行重命名，返回实际改名数量（目标已存在则跳过，绝不覆盖）。"""
    done = 0
    for src, dst in plan:
        if src == dst:
            continue
        if os.path.exists(dst):
            print(f"跳过（目标已存在）：{os.path.basename(dst)}")
            continue
        os.rename(src, dst)
        done += 1
    return done


def print_summary(records):
    rows = monthly_summary(records)
    print("\n按月汇总：")
    print(f"{'月份':<10}{'张数':>6}{'金额合计':>14}{'未识别金额':>10}")
    total_count, total_amount = 0, 0.0
    for month, count, total, unknown in rows:
        print(f"{month:<10}{count:>6}{total:>14.2f}{unknown:>10}")
        total_count += count
        total_amount += total
    print(f"{'合计':<10}{total_count:>6}{total_amount:>14.2f}")
    unknown_total = sum(1 for r in records if r["amount"] is None)
    if unknown_total:
        print(f"\n注意：{unknown_total} 张发票未从文件名识别出金额，"
              "台账中金额留空，请手工补录后重新汇总。")


def cmd_scan(args):
    records = collect_invoices(args.folder, recursive=args.recursive)
    if not records:
        print("未找到发票文件（支持扩展名："
              + "、".join(sorted(DEFAULT_EXTS)) + "）")
        return 1
    out = args.output or os.path.join(args.folder, "发票台账.csv")
    write_ledger(records, out)
    print(f"共 {len(records)} 张发票，台账已生成：{out}")
    print_summary(records)
    return 0


def cmd_rename(args):
    records = collect_invoices(args.folder, recursive=args.recursive)
    if not records:
        print("未找到发票文件。")
        return 1
    plan = plan_renames(records)
    print("重命名计划（日期_金额_序号）：")
    for src, dst in plan:
        mark = "（不变）" if src == dst else ""
        print(f"  {os.path.basename(src)}  →  {os.path.basename(dst)}{mark}")
    if args.apply:
        done = apply_renames(plan)
        print(f"\n已完成 {done} 个文件重命名。")
    else:
        print("\n这是预览，未改动任何文件。确认无误后加 --apply 执行。")
    return 0


def cmd_summary(args):
    records = read_ledger(args.ledger)
    if not records:
        print("台账为空或格式不正确（需含 日期/金额 列）。")
        return 1
    print(f"台账共 {len(records)} 条记录。")
    print_summary(records)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="发票整理：台账生成、批量重命名、按月汇总")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="扫描文件夹生成台账 CSV 并汇总")
    s.add_argument("folder")
    s.add_argument("-o", "--output", help="台账输出路径（默认：文件夹内 发票台账.csv）")
    s.add_argument("-r", "--recursive", action="store_true", help="含子文件夹")
    s.set_defaults(func=cmd_scan)

    r = sub.add_parser("rename", help="按 日期_金额_序号 批量重命名（默认预览）")
    r.add_argument("folder")
    r.add_argument("--apply", action="store_true", help="真正执行（不加则只预览）")
    r.add_argument("-r", "--recursive", action="store_true", help="含子文件夹")
    r.set_defaults(func=cmd_rename)

    m = sub.add_parser("summary", help="读台账 CSV 输出按月汇总")
    m.add_argument("ledger")
    m.set_defaults(func=cmd_summary)

    args = p.parse_args(argv)
    if getattr(args, "folder", None) and not os.path.isdir(args.folder):
        print(f"文件夹不存在：{args.folder}", file=sys.stderr)
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
