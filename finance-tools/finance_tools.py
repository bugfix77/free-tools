#!/usr/bin/env python3
"""财务小工具：记账 CSV 汇总（按月/分类）、预算对比、发票金额大小写转换与校验。

纯标准库，金额用 Decimal 计算不丢精度。
用法：
    python finance_tools.py summary 记账.csv
    python finance_tools.py summary 记账.csv --month 2026-12 -o 汇总.md
    python finance_tools.py budget 记账.csv 预算.csv --month 2026-12
    python finance_tools.py amount 1234.56
    python finance_tools.py amount-check 1234.56 壹仟贰佰叁拾肆元伍角陆分
"""
import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation

DATE_KEYS = ["日期", "时间", "date", "Date"]
CAT_KEYS = ["分类", "类别", "科目", "category", "Category"]
AMT_KEYS = ["金额", "amount", "Amount", "金额(元)"]
TYPE_KEYS = ["类型", "收支", "type", "Type"]
NOTE_KEYS = ["备注", "说明", "note", "Note"]
BUDGET_KEYS = ["预算", "预算金额", "budget", "Budget"]


def pick(row, keys):
    for k in keys:
        if k in row and (row[k] or "").strip():
            return row[k].strip()
    return ""


def parse_amount(text):
    """解析金额：支持 ¥1,200 / (300) / -45.5 / 12.5元。返回 Decimal 或 None。"""
    if text is None:
        return None
    s = str(text).strip()
    if not s:
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1]
    s = s.replace(",", "").replace("，", "").replace("¥", "").replace("￥", "")
    s = re.sub(r"(元|CNY|RMB)$", "", s, flags=re.I).strip()
    try:
        val = Decimal(s)
    except InvalidOperation:
        return None
    return -val if neg else val


def parse_date(text):
    s = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日", "%Y-%m-%d %H:%M",
                "%Y/%m/%d %H:%M", "%Y%m%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    m = re.match(r"(\d{4})[-/](\d{1,2})", s)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), 1).date()
        except ValueError:
            return None
    return None


def load_ledger(path):
    """读记账 CSV，返回 (记录列表, 问题列表)。记录: dict(date, category, amount(带符号), note)。"""
    records, problems = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return records, ["文件没有表头"]
        for i, row in enumerate(reader, 2):
            if not row or all(not (v or "").strip() for v in row.values()):
                continue
            d = parse_date(pick(row, DATE_KEYS))
            amt = parse_amount(pick(row, AMT_KEYS))
            typ = pick(row, TYPE_KEYS)
            cat = pick(row, CAT_KEYS) or "未分类"
            if d is None:
                problems.append(f"第 {i} 行日期无法识别，已跳过：{pick(row, DATE_KEYS)}")
                continue
            if amt is None:
                problems.append(f"第 {i} 行金额无法识别，已跳过：{pick(row, AMT_KEYS)}")
                continue
            if typ in ("支出", "出", "expense", "Expense") and amt > 0:
                amt = -amt
            elif typ in ("收入", "入", "income", "Income") and amt < 0:
                amt = -amt
            records.append({"date": d, "category": cat, "amount": amt,
                            "note": pick(row, NOTE_KEYS), "line": i})
    return records, problems


def summarize(records):
    by_month = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0), "count": 0})
    by_cat = defaultdict(lambda: {"income": Decimal(0), "expense": Decimal(0), "count": 0})
    for r in records:
        m = r["date"].strftime("%Y-%m")
        for bucket in (by_month[m], by_cat[r["category"]]):
            bucket["count"] += 1
            if r["amount"] >= 0:
                bucket["income"] += r["amount"]
            else:
                bucket["expense"] += -r["amount"]
    return by_month, by_cat


def fmt_money(d):
    return f"{d:,.2f}"


def cmd_summary(args):
    records, problems = load_ledger(args.file)
    for p in problems:
        print(p, file=sys.stderr)
    if not records:
        print("没有可用记录。", file=sys.stderr)
        return 1
    if args.month:
        records = [r for r in records if r["date"].strftime("%Y-%m") == args.month]
        if not records:
            print(f"{args.month} 没有记录。", file=sys.stderr)
            return 1
    by_month, by_cat = summarize(records)
    total_in = sum(r["amount"] for r in records if r["amount"] >= 0)
    total_out = sum(-r["amount"] for r in records if r["amount"] < 0)
    lines = [f"# 记账汇总（共 {len(records)} 笔）", "",
             f"- 总收入：{fmt_money(total_in)} 元",
             f"- 总支出：{fmt_money(total_out)} 元",
             f"- 净额：{fmt_money(total_in - total_out)} 元", "",
             "## 按月", "",
             "| 月份 | 收入 | 支出 | 净额 | 笔数 |", "|---|---:|---:|---:|---:|"]
    for m in sorted(by_month):
        b = by_month[m]
        lines.append(f"| {m} | {fmt_money(b['income'])} | {fmt_money(b['expense'])} "
                     f"| {fmt_money(b['income'] - b['expense'])} | {b['count']} |")
    lines += ["", "## 按分类", "",
              "| 分类 | 收入 | 支出 | 笔数 |", "|---|---:|---:|---:|"]
    for c in sorted(by_cat, key=lambda c: -(by_cat[c]["income"] + by_cat[c]["expense"])):
        b = by_cat[c]
        lines.append(f"| {c} | {fmt_money(b['income'])} | {fmt_money(b['expense'])} | {b['count']} |")
    report = "\n".join(lines) + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"已写入 {args.output}")
    else:
        print(report)
    return 0


def load_budget(path):
    budget = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cat = pick(row, CAT_KEYS)
            amt = parse_amount(pick(row, BUDGET_KEYS))
            if cat and amt is not None:
                budget[cat] = amt
    return budget


def cmd_budget(args):
    records, problems = load_ledger(args.file)
    for p in problems:
        print(p, file=sys.stderr)
    month = args.month or datetime.now().strftime("%Y-%m")
    records = [r for r in records if r["date"].strftime("%Y-%m") == month]
    budget = load_budget(args.budget_file)
    if not budget:
        print("预算文件没有可用行（需要 分类/预算 两列）。", file=sys.stderr)
        return 1
    spent = defaultdict(Decimal)
    for r in records:
        if r["amount"] < 0:
            spent[r["category"]] += -r["amount"]
    print(f"# {month} 预算对比\n")
    print("| 分类 | 预算 | 已花 | 剩余 | 使用率 | 状态 |")
    print("|---|---:|---:|---:|---:|---|")
    over = 0
    for cat in sorted(budget):
        b, s = budget[cat], spent.get(cat, Decimal(0))
        left = b - s
        pct = (s / b * 100) if b else Decimal(0)
        status = "超支" if s > b else ("接近上限" if pct >= 80 else "正常")
        if s > b:
            over += 1
        print(f"| {cat} | {fmt_money(b)} | {fmt_money(s)} | {fmt_money(left)} "
              f"| {pct:.1f}% | {status} |")
    extra = [c for c in spent if c not in budget]
    if extra:
        print("\n未设预算但有支出的分类：" + "、".join(
            f"{c}（{fmt_money(spent[c])} 元）" for c in extra))
    return 1 if over else 0


DIGITS = "零壹贰叁肆伍陆柒捌玖"
UNITS = ["", "拾", "佰", "仟"]


def _section_to_cn(n):
    """0-9999 转中文（不带万/亿）。"""
    if n == 0:
        return "零"
    out, zero_pending = "", False
    digits = str(n).zfill(4)
    for i, ch in enumerate(digits):
        d, unit = int(ch), UNITS[3 - i]
        if d == 0:
            if out:
                zero_pending = True
            continue
        if zero_pending:
            out += "零"
            zero_pending = False
        out += DIGITS[d] + unit
    return out


def amount_to_cn(value):
    """金额转人民币大写，如 1234.56 -> 壹仟贰佰叁拾肆元伍角陆分。"""
    amt = Decimal(str(value)).quantize(Decimal("0.01"))
    if amt < 0:
        return "负" + amount_to_cn(-amt)
    if amt >= Decimal(10) ** 12:
        raise ValueError("金额过大（支持 1 万亿以内）")
    integer = int(amt)
    cents = int((amt - integer) * 100)
    jiao, fen = cents // 10, cents % 10
    if integer == 0:
        int_part = "零"
    else:
        yi, rem = divmod(integer, 100_000_000)
        wan, ge = divmod(rem, 10_000)
        parts = []
        if yi:
            parts.append(_section_to_cn(yi) + "亿")
        if wan:
            if yi and wan < 1000:
                parts.append("零")
            parts.append(_section_to_cn(wan) + "万")
        if ge:
            if (yi or wan) and ge < 1000:
                parts.append("零")
            parts.append(_section_to_cn(ge))
        int_part = "".join(parts)
    result = int_part + "元"
    if jiao == 0 and fen == 0:
        result += "整"
    else:
        if jiao:
            result += DIGITS[jiao] + "角"
        elif integer:
            result += "零"
        if fen:
            result += DIGITS[fen] + "分"
    return result


CN_DIGIT = {c: i for i, c in enumerate(DIGITS)}


def cn_to_amount(text):
    """人民币大写转回数字（校验用）。解析失败抛 ValueError。"""
    s = text.strip().replace("圆", "元")
    neg = s.startswith("负")
    s = s.lstrip("负")
    m = re.match(r"^(.*?)元(.*)$", s)
    if not m:
        raise ValueError("缺少「元」")
    int_text, frac_text = m.group(1), m.group(2)
    total = 0
    section, number = 0, 0
    unit_map = {"拾": 10, "佰": 100, "仟": 1000}
    for ch in int_text:
        if ch in CN_DIGIT:
            number = CN_DIGIT[ch]
        elif ch in unit_map:
            section += (number or 1) * unit_map[ch]
            number = 0
        elif ch == "万":
            total += (section + number) * 10_000
            section, number = 0, 0
        elif ch == "亿":
            total += (section + number) * 100_000_000
            section, number = 0, 0
        else:
            raise ValueError(f"无法识别的字符：{ch}")
    total += section + number
    cents = 0
    fm = re.search(r"([壹贰叁肆伍陆柒捌玖])角", frac_text)
    if fm:
        cents += CN_DIGIT[fm.group(1)] * 10
    fm = re.search(r"([壹贰叁肆伍陆柒捌玖])分", frac_text)
    if fm:
        cents += CN_DIGIT[fm.group(1)]
    val = Decimal(total) + Decimal(cents) / 100
    return -val if neg else val


def cmd_amount(args):
    amt = parse_amount(args.value)
    if amt is None:
        print(f"金额无法识别：{args.value}", file=sys.stderr)
        return 1
    try:
        print(amount_to_cn(amt))
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


def cmd_amount_check(args):
    amt = parse_amount(args.value)
    if amt is None:
        print(f"金额无法识别：{args.value}", file=sys.stderr)
        return 1
    expected = amount_to_cn(amt)
    given = args.cn.strip()
    ok = given == expected
    try:
        back = cn_to_amount(given)
        back_ok = back == amt.quantize(Decimal("0.01"))
    except ValueError as e:
        back, back_ok = None, False
        print(f"大写解析失败：{e}")
    print(f"数字金额：{fmt_money(amt)} 元")
    print(f"正确大写：{expected}")
    print(f"给定大写：{given}")
    if ok and back_ok:
        print("校验通过：大小写一致。")
        return 0
    print("校验不通过：请按「正确大写」改。")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="财务小工具：记账汇总 / 预算对比 / 金额大写转换校验")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("summary", help="记账 CSV 按月/分类汇总")
    p.add_argument("file", help="记账 CSV（日期/分类/金额，可带类型/备注列）")
    p.add_argument("--month", help="只汇总某月，如 2026-12")
    p.add_argument("-o", "--output", help="把报告写入文件")
    p.set_defaults(func=cmd_summary)

    p = sub.add_parser("budget", help="预算对比（某月各分类花了多少）")
    p.add_argument("file", help="记账 CSV")
    p.add_argument("budget_file", help="预算 CSV（分类/预算 两列，月预算）")
    p.add_argument("--month", help="月份（默认本月）")
    p.set_defaults(func=cmd_budget)

    p = sub.add_parser("amount", help="金额转人民币大写")
    p.add_argument("value", help="金额，如 1234.56")
    p.set_defaults(func=cmd_amount)

    p = sub.add_parser("amount-check", help="校验发票大小写金额是否一致")
    p.add_argument("value", help="数字金额")
    p.add_argument("cn", help="大写金额，如 壹仟贰佰叁拾肆元伍角陆分")
    p.set_defaults(func=cmd_amount_check)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
