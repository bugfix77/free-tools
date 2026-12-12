#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data_validator.py — CSV 数据质量校验工具（77工作室免费工具）

检查项：
- 每列空值率、去重后 distinct 数、推断类型（整数/小数/日期/布尔/文本）
- 格式异常：类型混杂行、邮箱列里的坏邮箱、日期列里的坏日期
- 数值列：最小/最大/均值/中位数 + IQR 离群值
- 整行重复数；可选 --key 指定主键列查重复键
- 可选 --required 必填列、--range 列:最小:最大 范围校验

输出 Markdown 质量报告 + 0-100 质量分。纯标准库，Python 3.8+。
"""

import argparse
import csv
import re
import statistics
import sys
from collections import Counter
from datetime import datetime

DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M",
                "%d/%m/%Y", "%m/%d/%Y", "%Y年%m月%d日")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_int(s):
    try:
        int(s)
        return True
    except ValueError:
        return False


def is_float(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def parse_date(s):
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def classify_value(s):
    s = s.strip()
    if s == "":
        return "empty"
    if s.lower() in ("true", "false", "yes", "no", "是", "否"):
        return "bool"
    if is_int(s):
        return "int"
    if is_float(s):
        return "float"
    if parse_date(s):
        return "date"
    return "text"


def infer_column_type(values):
    """按非空值多数类型推断列类型；返回 (类型, 类型计数)。"""
    kinds = Counter(classify_value(v) for v in values if v.strip() != "")
    if not kinds:
        return "empty", kinds
    numeric = kinds.get("int", 0) + kinds.get("float", 0)
    total = sum(kinds.values())
    if numeric == total:
        return ("int" if kinds.get("float", 0) == 0 else "float"), kinds
    top, count = kinds.most_common(1)[0]
    if count / total >= 0.8:
        return top, kinds
    return "text", kinds


def looks_like_email_column(name):
    return any(k in name.lower() for k in ("email", "mail", "邮箱", "邮件"))


def numeric_stats(nums):
    if not nums:
        return None
    stats = {"min": min(nums), "max": max(nums),
             "mean": statistics.mean(nums), "median": statistics.median(nums)}
    if len(nums) >= 4:
        q = statistics.quantiles(nums, n=4)
        q1, q3 = q[0], q[2]
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        stats["outliers"] = [n for n in nums if n < lo or n > hi]
    else:
        stats["outliers"] = []
    return stats


def analyze(rows, header, key=None, required=None, ranges=None):
    """rows: list[dict]。返回分析结果 dict。"""
    required = required or []
    ranges = ranges or {}
    total = len(rows)
    columns = {}
    issues = []

    seen = Counter(tuple(r.get(h, "") for h in header) for r in rows)
    dup_rows = sum(c - 1 for c in seen.values() if c > 1)
    if dup_rows:
        issues.append(("warn", f"整行重复 {dup_rows} 行（完全相同的行出现多次）"))

    if key and key in header:
        keys = Counter(r[key].strip() for r in rows if r[key].strip() != "")
        dup_keys = {k: c for k, c in keys.items() if c > 1}
        if dup_keys:
            sample = "、".join(list(dup_keys)[:5])
            issues.append(("error", f"主键列「{key}」有 {len(dup_keys)} 个重复值（如 {sample}）"))
        empty_key = sum(1 for r in rows if r[key].strip() == "")
        if empty_key:
            issues.append(("error", f"主键列「{key}」有 {empty_key} 行为空"))

    for col in header:
        values = [r.get(col, "") for r in rows]
        empties = sum(1 for v in values if v.strip() == "")
        null_rate = empties / total if total else 0
        distinct = len(set(v.strip() for v in values if v.strip() != ""))
        ctype, kinds = infer_column_type(values)
        col_info = {"nulls": empties, "null_rate": null_rate,
                    "distinct": distinct, "type": ctype, "kinds": dict(kinds)}

        if col in required and empties:
            issues.append(("error", f"必填列「{col}」有 {empties} 个空值"))
        if null_rate > 0.3 and col not in required:
            issues.append(("warn", f"列「{col}」空值率 {null_rate:.0%} 偏高"))

        if ctype in ("int", "float", "date"):
            allowed = (ctype, "int") if ctype == "float" else (ctype,)
            bad = [(i + 2, v) for i, v in enumerate(values)
                   if v.strip() != "" and classify_value(v) not in allowed]
            if bad:
                sample = "、".join(f"第{i}行「{v}」" for i, v in bad[:3])
                issues.append(("error", f"列「{col}」应为{ctype}，有 {len(bad)} 行格式异常（{sample}）"))
            col_info["bad_format"] = len(bad)

        if looks_like_email_column(col):
            bad_mail = [(i + 2, v) for i, v in enumerate(values)
                        if v.strip() != "" and not EMAIL_RE.match(v.strip())]
            if bad_mail:
                sample = "、".join(f"第{i}行「{v}」" for i, v in bad_mail[:3])
                issues.append(("error", f"邮箱列「{col}」有 {len(bad_mail)} 个格式异常（{sample}）"))
            col_info["bad_format"] = len(bad_mail)

        if ctype in ("int", "float"):
            nums = [float(v) for v in values if v.strip() != "" and is_float(v.strip())]
            stats = numeric_stats(nums)
            col_info["stats"] = stats
            if stats and stats["outliers"]:
                issues.append(("warn", f"列「{col}」有 {len(stats['outliers'])} 个数值离群点"
                                       f"（最小 {stats['min']:g}，最大 {stats['max']:g}，请人工确认是否录入错误）"))
            if col in ranges:
                lo, hi = ranges[col]
                out = [(i + 2, v) for i, v in enumerate(values)
                       if v.strip() != "" and is_float(v.strip())
                       and not (lo <= float(v) <= hi)]
                if out:
                    sample = "、".join(f"第{i}行「{v}」" for i, v in out[:3])
                    issues.append(("error", f"列「{col}」有 {len(out)} 行超出范围 [{lo:g}, {hi:g}]（{sample}）"))

        columns[col] = col_info

    score = 100
    for level, _msg in issues:
        score -= 8 if level == "error" else 3
    avg_null = (sum(c["null_rate"] for c in columns.values()) / len(columns)) if columns else 0
    score -= int(avg_null * 20)
    score = max(0, min(100, score))

    return {"total": total, "columns": columns, "dup_rows": dup_rows,
            "issues": issues, "score": score}


def build_report(result, filename):
    lines = ["# 数据质量校验报告", "",
             f"文件：{filename}　数据行：{result['total']}　质量分：**{result['score']}/100**", "",
             "## 列概览", "",
             "| 列 | 类型 | 空值 | 空值率 | 不同值数 | 数值范围 |",
             "|---|---|---|---|---|---|"]
    for col, info in result["columns"].items():
        rng = "-"
        if info.get("stats"):
            rng = f"{info['stats']['min']:g} ~ {info['stats']['max']:g}"
        lines.append(f"| {col} | {info['type']} | {info['nulls']} | "
                     f"{info['null_rate']:.0%} | {info['distinct']} | {rng} |")
    lines += ["", "## 问题清单", ""]
    if not result["issues"]:
        lines.append("未发现问题，数据干净。")
    else:
        for level, msg in result["issues"]:
            tag = "【错误】" if level == "error" else "【提醒】"
            lines.append(f"- {tag}{msg}")
    lines += ["", "## 数值列明细", ""]
    any_stats = False
    for col, info in result["columns"].items():
        if info.get("stats"):
            any_stats = True
            s = info["stats"]
            lines.append(f"- {col}：最小 {s['min']:g}，最大 {s['max']:g}，"
                         f"均值 {s['mean']:.2f}，中位数 {s['median']:g}，离群点 {len(s['outliers'])} 个")
    if not any_stats:
        lines.append("无数值列。")
    return "\n".join(lines)


def parse_range(text):
    parts = text.split(":")
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("范围格式应为 列名:最小:最大，如 金额:0:100000")
    return parts[0], float(parts[1]), float(parts[2])


def main(argv=None):
    parser = argparse.ArgumentParser(description="CSV 数据质量校验")
    parser.add_argument("csv_file")
    parser.add_argument("-o", "--output", help="报告输出路径（默认 <文件名>_quality.md）")
    parser.add_argument("--key", help="主键列名，检查重复与空值")
    parser.add_argument("--required", help="必填列，逗号分隔，如 姓名,电话")
    parser.add_argument("--range", action="append", default=[],
                        help="数值范围校验，可多次：--range 金额:0:100000")
    parser.add_argument("--encoding", default="utf-8-sig")
    args = parser.parse_args(argv)

    with open(args.csv_file, newline="", encoding=args.encoding) as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        rows = list(reader)
    if not header:
        print("CSV 没有表头，无法校验。")
        return 1

    ranges = {}
    for item in args.range:
        col, lo, hi = parse_range(item)
        ranges[col] = (lo, hi)
    required = [c.strip() for c in args.required.split(",")] if args.required else []

    result = analyze(rows, header, key=args.key, required=required, ranges=ranges)
    report = build_report(result, args.csv_file)
    out = args.output or (args.csv_file.rsplit(".", 1)[0] + "_quality.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write(report)
    errors = sum(1 for lv, _ in result["issues"] if lv == "error")
    warns = sum(1 for lv, _ in result["issues"] if lv == "warn")
    print(f"校验完成：质量分 {result['score']}/100，错误 {errors} 条，提醒 {warns} 条，报告：{out}")
    return 0 if errors == 0 else 3


if __name__ == "__main__":
    sys.exit(main())
