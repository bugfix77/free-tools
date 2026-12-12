#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
csv_cleaner.py — CSV/Excel 数据清洗小工具（77工作室免费工具）

功能：
  1. 去除空行（整行空白或全为空值）
  2. 去除重复行（整行内容完全相同，只保留第一行）
  3. 去除单元格首尾空格
  4. 日期格式统一：把 2026/1/5、2026.01.05、2026年1月5日、01/05/2026 等
     统一成 YYYY-MM-DD
  5. 金额符号清洗：把 ¥1,234.50、$99、1 234 元 等清洗成纯数字 1234.50
  6. 输出清洗后文件 + 处理日志（每项操作改了多少行，一目了然）

用法：
  python csv_cleaner.py 输入.csv
  python csv_cleaner.py 输入.xlsx -o 清洗后.xlsx
  python csv_cleaner.py 输入.csv --date-cols 下单日期,发货日期 --amount-cols 金额,运费
  python csv_cleaner.py 输入.csv --no-dedupe        # 不去重

说明：
  - 不指定 --date-cols / --amount-cols 时，工具会自动抽样识别日期列和金额列。
  - CSV 只用 Python 标准库；Excel(.xlsx) 需要 openpyxl（pip install openpyxl）。
  - 原文件不会被修改，清洗结果写到新文件。

77工作室：Python/JS Bug修复、Excel数据处理、脚本自动化，交付含测试与根因说明。
GitHub 作品集：https://github.com/bugfix77
"""

import argparse
import csv
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# 日期解析
# ---------------------------------------------------------------------------

_DATE_PATTERNS = [
    # (正则, strptime格式) —— 按从具体到宽松的顺序尝试
    (r"^\d{4}-\d{1,2}-\d{1,2}$", "%Y-%m-%d"),
    (r"^\d{4}/\d{1,2}/\d{1,2}$", "%Y/%m/%d"),
    (r"^\d{4}\.\d{1,2}\.\d{1,2}$", "%Y.%m.%d"),
    (r"^\d{4}年\d{1,2}月\d{1,2}日$", "%Y年%m月%d日"),
    (r"^\d{4}-\d{1,2}-\d{1,2}[ T]\d{1,2}:\d{2}(:\d{2})?$", None),  # 带时间，单独处理
    (r"^\d{1,2}/\d{1,2}/\d{4}$", "%m/%d/%Y"),
    (r"^\d{1,2}-\d{1,2}-\d{4}$", "%m-%d-%Y"),
    (r"^\d{8}$", "%Y%m%d"),
]

_DATETIME_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"]


def parse_date(value):
    """把常见日期字符串解析成 date 对象；解析不了返回 None。"""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    # 带时间的格式
    for fmt in _DATETIME_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    for pattern, fmt in _DATE_PATTERNS:
        if fmt and re.match(pattern, s):
            try:
                return datetime.strptime(s, fmt).date()
            except ValueError:
                return None
    return None


def looks_like_date(value):
    """粗略判断一个值是否像日期（用于自动识别日期列）。"""
    return parse_date(value) is not None


# ---------------------------------------------------------------------------
# 金额清洗
# ---------------------------------------------------------------------------

_AMOUNT_STRIP_RE = re.compile(r"[¥￥$€£,\s元块]")
_AMOUNT_NUM_RE = re.compile(r"^-?\d+(\.\d+)?$")


def clean_amount(value):
    """把 '¥1,234.50'、'$99'、'1 234 元' 等清洗成纯数字字符串。

    返回 (清洗后的字符串, 是否发生了变化)。
    不是数字的值原样返回，变化标记为 False。
    """
    if value is None:
        return value, False
    s = str(value).strip()
    if not s:
        return s, False
    if _AMOUNT_NUM_RE.match(s):
        return s, False  # 已经是纯数字，不动它（保留 88.00 这种写法）
    # 括号负数，如 (1,234.00)
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative = True
        s = s[1:-1]
    cleaned = _AMOUNT_STRIP_RE.sub("", s)
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1]
    if _AMOUNT_NUM_RE.match(cleaned):
        num = float(cleaned)
        if negative:
            num = -num
        # 整数不带小数点，非整数保留两位
        out = str(int(num)) if num == int(num) else f"{num:.2f}"
        return out, out != str(value).strip()
    return value, False


def looks_like_amount(value):
    """粗略判断一个值是否像金额（含货币符号/千分位，或纯数字）。"""
    if value is None:
        return False
    s = str(value).strip()
    if not s:
        return False
    if any(sym in s for sym in "¥￥$€£"):
        return clean_amount(s)[1] or _AMOUNT_NUM_RE.match(_AMOUNT_STRIP_RE.sub("", s)) is not None
    cleaned = _AMOUNT_STRIP_RE.sub("", s)
    return bool(_AMOUNT_NUM_RE.match(cleaned)) and ("," in s or s.endswith("元"))


# ---------------------------------------------------------------------------
# 核心清洗逻辑
# ---------------------------------------------------------------------------

class CleanStats:
    """统计每项操作影响了多少行/单元格。"""

    def __init__(self):
        self.rows_in = 0
        self.empty_rows_removed = 0
        self.duplicate_rows_removed = 0
        self.cells_trimmed = 0
        self.dates_unified = 0
        self.amounts_cleaned = 0
        self.rows_out = 0

    def to_lines(self):
        return [
            f"输入行数（不含表头）: {self.rows_in}",
            f"去除空行: {self.empty_rows_removed} 行",
            f"去除重复行: {self.duplicate_rows_removed} 行",
            f"去除首尾空格: {self.cells_trimmed} 个单元格",
            f"日期格式统一: {self.dates_unified} 个单元格",
            f"金额符号清洗: {self.amounts_cleaned} 个单元格",
            f"输出行数（不含表头）: {self.rows_out}",
        ]


def _is_empty_row(row):
    return all(v is None or str(v).strip() == "" for v in row)


def detect_columns(header, rows, kind, sample_size=50):
    """抽样识别日期列或金额列，返回列下标集合。

    判定：抽样行中该列非空值里，>=60% 符合对应格式即认为是该类列。
    """
    checker = looks_like_date if kind == "date" else looks_like_amount
    found = set()
    sample = rows[:sample_size]
    for idx in range(len(header)):
        values = [r[idx] for r in sample if idx < len(r) and str(r[idx]).strip() != ""]
        if not values:
            continue
        hits = sum(1 for v in values if checker(v))
        if hits / len(values) >= 0.6:
            found.add(idx)
    return found


def clean_rows(header, rows, date_cols=None, amount_cols=None, dedupe=True):
    """清洗二维数据（header + rows），返回 (新rows, CleanStats)。

    date_cols / amount_cols: 列名列表；为 None 时自动识别。
    """
    stats = CleanStats()
    stats.rows_in = len(rows)

    # 1) 去空行
    kept = []
    for r in rows:
        if _is_empty_row(r):
            stats.empty_rows_removed += 1
        else:
            kept.append(list(r))

    # 2) 去首尾空格
    for r in kept:
        for i, v in enumerate(r):
            if isinstance(v, str):
                nv = v.strip()
                if nv != v:
                    stats.cells_trimmed += 1
                    r[i] = nv

    # 3) 去重（整行相同，保留第一次出现）
    if dedupe:
        seen = set()
        uniq = []
        for r in kept:
            key = tuple("" if v is None else str(v) for v in r)
            if key in seen:
                stats.duplicate_rows_removed += 1
            else:
                seen.add(key)
                uniq.append(r)
        kept = uniq

    # 4) 确定要处理的列
    def resolve(cols, kind):
        if cols is None:
            return detect_columns(header, kept, kind)
        idxs = set()
        for name in cols:
            if name in header:
                idxs.add(header.index(name))
        return idxs

    date_idx = resolve(date_cols, "date")
    amount_idx = resolve(amount_cols, "amount")

    # 5) 日期统一 + 金额清洗
    for r in kept:
        for i in date_idx:
            if i < len(r):
                d = parse_date(r[i])
                if d is not None:
                    nv = d.isoformat()
                    if nv != str(r[i]).strip():
                        stats.dates_unified += 1
                        r[i] = nv
        for i in amount_idx:
            if i < len(r):
                nv, changed = clean_amount(r[i])
                if changed:
                    stats.amounts_cleaned += 1
                    r[i] = nv

    stats.rows_out = len(kept)
    return kept, stats


# ---------------------------------------------------------------------------
# 文件读写
# ---------------------------------------------------------------------------

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        all_rows = list(reader)
    if not all_rows:
        return [], []
    return all_rows[0], all_rows[1:]


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def read_xlsx(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise SystemExit("读取 Excel 需要 openpyxl，请先运行：pip install openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    all_rows = []
    for row in ws.iter_rows(values_only=True):
        all_rows.append(["" if v is None else str(v) for v in row])
    wb.close()
    if not all_rows:
        return [], []
    return all_rows[0], all_rows[1:]


def write_xlsx(path, header, rows):
    try:
        from openpyxl import Workbook
    except ImportError:
        raise SystemExit("写入 Excel 需要 openpyxl，请先运行：pip install openpyxl")
    wb = Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    wb.save(path)


def clean_file(in_path, out_path, date_cols=None, amount_cols=None, dedupe=True):
    """清洗一个文件，返回 CleanStats。"""
    in_path = Path(in_path)
    out_path = Path(out_path)
    suffix = in_path.suffix.lower()
    if suffix == ".csv":
        header, rows = read_csv(in_path)
    elif suffix in (".xlsx", ".xlsm"):
        header, rows = read_xlsx(in_path)
    else:
        raise SystemExit(f"不支持的文件格式：{suffix}（只支持 .csv / .xlsx）")

    cleaned, stats = clean_rows(header, rows, date_cols, amount_cols, dedupe)

    if out_path.suffix.lower() == ".csv":
        write_csv(out_path, header, cleaned)
    elif out_path.suffix.lower() in (".xlsx", ".xlsm"):
        write_xlsx(out_path, header, cleaned)
    else:
        raise SystemExit(f"不支持的输出格式：{out_path.suffix}（只支持 .csv / .xlsx）")
    return stats


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="CSV/Excel 数据清洗：去重、去空行、日期统一、金额清洗，并输出处理日志。"
    )
    parser.add_argument("input", help="输入文件（.csv 或 .xlsx）")
    parser.add_argument("-o", "--output", help="输出文件（默认：原名_cleaned.扩展名）")
    parser.add_argument("--date-cols", help="要统一日期的列名，逗号分隔（默认自动识别）")
    parser.add_argument("--amount-cols", help="要清洗金额的列名，逗号分隔（默认自动识别）")
    parser.add_argument("--no-dedupe", action="store_true", help="不去除重复行")
    parser.add_argument("--log", help="处理日志输出路径（默认：输出文件同目录的 *_log.txt）")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    if not in_path.exists():
        print(f"文件不存在：{in_path}", file=sys.stderr)
        return 1
    out_path = Path(args.output) if args.output else in_path.with_name(
        f"{in_path.stem}_cleaned{in_path.suffix}"
    )
    date_cols = args.date_cols.split(",") if args.date_cols else None
    amount_cols = args.amount_cols.split(",") if args.amount_cols else None

    stats = clean_file(in_path, out_path, date_cols, amount_cols, dedupe=not args.no_dedupe)

    log_path = Path(args.log) if args.log else out_path.with_name(f"{out_path.stem}_log.txt")
    lines = [
        "CSV/Excel 数据清洗 — 处理日志",
        f"输入文件: {in_path}",
        f"输出文件: {out_path}",
        f"处理时间: {datetime.now():%Y-%m-%d %H:%M:%S}",
        "-" * 40,
        *stats.to_lines(),
        "-" * 40,
        "由 77工作室 免费工具 csv_cleaner.py 生成",
        "需要定制数据处理/自动化脚本？GitHub: https://github.com/bugfix77",
    ]
    log_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"清洗完成 → {out_path}")
    for line in stats.to_lines():
        print(f"  {line}")
    print(f"处理日志 → {log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
