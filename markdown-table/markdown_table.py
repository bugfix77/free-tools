#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
markdown_table.py — Markdown 表格工具（77工作室免费小工具）

- CSV / Excel 转 Markdown 表格：贴进文档、周报、GitHub README 直接能看
- Markdown 表格转 CSV：从文档里抠出表格变回数据
- 对齐美化：按列宽对齐（中文按双宽计算）、支持左/中/右对齐
- 自动转义：单元格里的 | 和换行会被处理，不会把表格撑破

用法：
    python markdown_table.py to-md 销售.csv                # CSV -> Markdown
    python markdown_table.py to-md 报表.xlsx --sheet 汇总   # Excel -> Markdown
    python markdown_table.py to-csv 文档.md -o 数据.csv     # Markdown -> CSV
    python markdown_table.py to-md 数据.csv --align center  # 居中对齐

依赖：CSV 转换纯标准库；读 .xlsx 需 openpyxl（pip install openpyxl）。
"""
import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path


def display_width(text):
    """显示宽度：东亚宽字符（中文等）按 2 计算。"""
    width = 0
    for ch in str(text):
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width


def pad(text, width, align="left"):
    """按显示宽度补空格对齐。"""
    text = str(text)
    gap = width - display_width(text)
    if gap <= 0:
        return text
    if align == "right":
        return " " * gap + text
    if align == "center":
        left = gap // 2
        return " " * left + text + " " * (gap - left)
    return text + " " * gap


def escape_cell(value):
    """转义单元格：| -> \\|，换行 -> <br>。"""
    text = "" if value is None else str(value)
    text = text.replace("\r\n", "\n").replace("\n", "<br>")
    return text.replace("|", "\\|")


def rows_to_markdown(headers, rows, align="left"):
    """表头+数据行 -> Markdown 表格文本（列宽对齐美化）。"""
    headers = [escape_cell(h) for h in headers]
    body = [[escape_cell(r[i]) if i < len(r) else "" for i in range(len(headers))]
            for r in rows]
    widths = []
    for i, h in enumerate(headers):
        w = display_width(h)
        for r in body:
            w = max(w, display_width(r[i]))
        widths.append(max(w, 3))
    sep_map = {"left": lambda w: "-" * w,
               "center": lambda w: ":" + "-" * max(w - 2, 1) + ":",
               "right": lambda w: "-" * max(w - 1, 1) + ":"}
    sep_fn = sep_map.get(align, sep_map["left"])
    lines = []
    lines.append("| " + " | ".join(pad(h, widths[i], align)
                                    for i, h in enumerate(headers)) + " |")
    lines.append("| " + " | ".join(sep_fn(w) for w in widths) + " |")
    for r in body:
        lines.append("| " + " | ".join(pad(c, widths[i], align)
                                        for i, c in enumerate(r)) + " |")
    return "\n".join(lines) + "\n"


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        raw = list(csv.reader(f))
    if not raw:
        return [], []
    return raw[0], raw[1:]


def read_excel_rows(path, sheet=None):
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise SystemExit("读取 .xlsx 需要 openpyxl：pip install openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb[sheet] if sheet else wb.active
    raw = [[("" if c is None else c) for c in row]
           for row in ws.iter_rows(values_only=True)]
    wb.close()
    if not raw:
        return [], []
    return [str(c) for c in raw[0]], [[str(c) for c in r] for r in raw[1:]]


def split_md_row(line):
    """拆一行 Markdown 表格：处理 \\| 转义。"""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    cells = []
    current = ""
    i = 0
    while i < len(line):
        if line[i] == "\\" and i + 1 < len(line) and line[i + 1] == "|":
            current += "|"
            i += 2
        elif line[i] == "|":
            cells.append(current.strip())
            current = ""
            i += 1
        else:
            current += line[i]
            i += 1
    cells.append(current.strip())
    return [c.replace("<br>", "\n") for c in cells]


def is_separator_row(cells):
    return all(re.fullmatch(r":?-{1,}:?", c.replace(" ", "")) for c in cells if c != "") \
        and any("-" in c for c in cells)


def parse_markdown_tables(text):
    """从 Markdown 文本中提取全部表格，返回 [(表头, 数据行), ...]。"""
    tables = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if "|" in lines[i] and i + 1 < len(lines) and "|" in lines[i + 1]:
            header = split_md_row(lines[i])
            sep = split_md_row(lines[i + 1])
            if is_separator_row(sep):
                rows = []
                j = i + 2
                while j < len(lines) and "|" in lines[j] and lines[j].strip():
                    row = split_md_row(lines[j])
                    row += [""] * (len(header) - len(row))
                    rows.append(row[:len(header)])
                    j += 1
                tables.append((header, rows))
                i = j
                continue
        i += 1
    return tables


def write_csv(headers, rows, out_path):
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Markdown 表格工具：CSV/Excel 与 Markdown 互转")
    sub = parser.add_subparsers(dest="command", required=True)

    t = sub.add_parser("to-md", help="CSV/Excel 转 Markdown 表格")
    t.add_argument("input", help="输入文件（.csv / .xlsx）")
    t.add_argument("-o", "--output", default=None, help="输出 .md 文件（默认打印到终端）")
    t.add_argument("--align", choices=["left", "center", "right"], default="left",
                   help="对齐方式，默认 left")
    t.add_argument("--sheet", default=None, help="Excel 工作表名（默认第一个）")

    c = sub.add_parser("to-csv", help="Markdown 表格转 CSV")
    c.add_argument("input", help="输入 .md 文件")
    c.add_argument("-o", "--output", default=None, help="输出 .csv 文件（默认打印到终端）")
    c.add_argument("--table", type=int, default=1,
                   help="提取第几个表格（从 1 开始），默认第 1 个")

    args = parser.parse_args(argv)

    if args.command == "to-md":
        p = Path(args.input)
        if p.suffix.lower() == ".csv":
            headers, rows = read_csv_rows(p)
        elif p.suffix.lower() in (".xlsx", ".xlsm"):
            headers, rows = read_excel_rows(p, sheet=args.sheet)
        else:
            raise SystemExit(f"不支持的输入类型：{p.name}（只支持 .csv / .xlsx）")
        md = rows_to_markdown(headers, rows, align=args.align)
        if args.output:
            Path(args.output).write_text(md, encoding="utf-8")
            print(f"已写入 {args.output}（{len(rows)} 行数据）")
        else:
            print(md, end="")
        return 0

    if args.command == "to-csv":
        text = Path(args.input).read_text(encoding="utf-8")
        tables = parse_markdown_tables(text)
        if not tables:
            raise SystemExit("没有在文件中找到 Markdown 表格")
        idx = args.table - 1
        if idx < 0 or idx >= len(tables):
            raise SystemExit(f"文件里只有 {len(tables)} 个表格，没有第 {args.table} 个")
        headers, rows = tables[idx]
        if args.output:
            write_csv(headers, rows, args.output)
            print(f"已写入 {args.output}（第 {args.table} 个表格，{len(rows)} 行数据）")
        else:
            out = [",".join(headers)] + [",".join(r) for r in rows]
            print("\n".join(out))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
