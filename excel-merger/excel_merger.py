#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
excel_merger.py — Excel 多表合并工具（77工作室免费小工具）

把多个 Excel 文件、多个工作表合并成一张表：
- 按列名对齐：不同文件列顺序不同、缺列也没关系，自动对齐到统一列集合
- 可选去重：整行完全重复的行只保留一条
- 可选来源列：给每行加一列「来源文件 / 来源工作表」，方便追溯
- 输出合并报告（Markdown）：每个文件读了多少行、跳过多少空行、去重多少

用法：
    python excel_merger.py 1月.xlsx 2月.xlsx -o 合并.xlsx
    python excel_merger.py *.xlsx --dedupe --source-column -o 合并.xlsx
    python excel_merger.py 销售.xlsx --sheets 华东,华南 -o 华东华南.xlsx

依赖：openpyxl（pip install openpyxl）；也支持 .csv 输入（纯标准库）。
输出 .xlsx 需 openpyxl；输出 .csv 无需任何依赖。
"""
import argparse
import csv
import sys
from pathlib import Path


def _norm_header(value):
    """表头归一化：转字符串并去首尾空格；空表头返回 None。"""
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _norm_cell(value):
    """单元格归一化：None -> ''，其余转字符串去首尾空格（数字保留原值）。"""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    return value


def read_csv_table(path):
    """读 CSV，返回 (表头列表, 数据行列表[dict])。"""
    rows = []
    headers = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        raw = list(reader)
    if not raw:
        return [], []
    headers = [_norm_header(h) for h in raw[0]]
    for line in raw[1:]:
        row = {}
        for i, h in enumerate(headers):
            if h is None:
                continue
            row[h] = _norm_cell(line[i]) if i < len(line) else ""
        rows.append(row)
    return [h for h in headers if h is not None], rows


def read_excel_tables(path, sheets=None):
    """读 xlsx，返回 {工作表名: (表头列表, 数据行列表[dict])}。"""
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise SystemExit("读取 .xlsx 需要 openpyxl：pip install openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    result = {}
    names = sheets if sheets else wb.sheetnames
    for name in names:
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        raw = list(ws.iter_rows(values_only=True))
        if not raw:
            result[name] = ([], [])
            continue
        headers = [_norm_header(h) for h in raw[0]]
        rows = []
        for line in raw[1:]:
            row = {}
            for i, h in enumerate(headers):
                if h is None:
                    continue
                row[h] = _norm_cell(line[i]) if i < len(line) else ""
            rows.append(row)
        result[name] = ([h for h in headers if h is not None], rows)
    wb.close()
    return result


def merge_tables(inputs, sheets=None, dedupe=False, source_column=False):
    """
    合并多个输入文件。
    返回 (统一表头, 合并行列表[dict], 报告数据 dict)。
    """
    all_headers = []          # 统一表头（按首次出现顺序）
    seen_header = set()
    merged = []
    report = {"files": [], "total_in": 0, "skipped_empty": 0,
              "deduped": 0, "total_out": 0}

    def register_headers(headers):
        for h in headers:
            if h not in seen_header:
                seen_header.add(h)
                all_headers.append(h)

    def add_rows(rows, src_file, src_sheet):
        kept = 0
        skipped = 0
        for row in rows:
            if all(v == "" for v in row.values()):
                skipped += 1
                continue
            out = dict(row)
            if source_column:
                out["来源文件"] = src_file
                out["来源工作表"] = src_sheet
            merged.append(out)
            kept += 1
        return kept, skipped

    if source_column:
        register_headers(["来源文件", "来源工作表"])

    for path in inputs:
        p = Path(path)
        entry = {"file": p.name, "sheets": [], "rows_in": 0, "rows_kept": 0,
                 "skipped_empty": 0}
        if p.suffix.lower() == ".csv":
            headers, rows = read_csv_table(p)
            register_headers(headers)
            entry["sheets"].append("(CSV)")
            entry["rows_in"] += len(rows)
            kept, skipped = add_rows(rows, p.name, "(CSV)")
            entry["rows_kept"] += kept
            entry["skipped_empty"] += skipped
        elif p.suffix.lower() in (".xlsx", ".xlsm"):
            tables = read_excel_tables(p, sheets=sheets)
            for sheet_name, (headers, rows) in tables.items():
                register_headers(headers)
                entry["sheets"].append(sheet_name)
                entry["rows_in"] += len(rows)
                kept, skipped = add_rows(rows, p.name, sheet_name)
                entry["rows_kept"] += kept
                entry["skipped_empty"] += skipped
        else:
            raise SystemExit(f"不支持的文件类型：{p.name}（只支持 .xlsx / .xlsm / .csv）")
        report["files"].append(entry)
        report["total_in"] += entry["rows_in"]
        report["skipped_empty"] += entry["skipped_empty"]

    if dedupe:
        seen = set()
        unique = []
        for row in merged:
            key = tuple(str(row.get(h, "")) for h in all_headers)
            if key in seen:
                report["deduped"] += 1
                continue
            seen.add(key)
            unique.append(row)
        merged = unique

    # 缺列补空：保证每行都含统一表头的全部列
    for row in merged:
        for h in all_headers:
            row.setdefault(h, "")

    report["total_out"] = len(merged)
    report["headers"] = all_headers
    return all_headers, merged, report


def write_csv(headers, rows, out_path):
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            writer.writerow([row.get(h, "") for h in headers])


def write_xlsx(headers, rows, out_path):
    try:
        from openpyxl import Workbook
    except ImportError:
        raise SystemExit("输出 .xlsx 需要 openpyxl：pip install openpyxl（或改用 -o 输出.csv）")
    wb = Workbook()
    ws = wb.active
    ws.title = "合并结果"
    ws.append(headers)
    for row in rows:
        ws.append([row.get(h, "") for h in headers])
    wb.save(out_path)


def build_report(report):
    lines = ["# Excel 多表合并报告", ""]
    lines.append(f"- 统一列数：{len(report['headers'])}（{'、'.join(report['headers'])}）")
    lines.append(f"- 输入总行数：{report['total_in']}")
    lines.append(f"- 跳过空行：{report['skipped_empty']}")
    lines.append(f"- 去重删除：{report['deduped']}")
    lines.append(f"- 输出总行数：{report['total_out']}")
    lines.append("")
    lines.append("| 文件 | 工作表 | 输入行 | 保留行 | 跳过空行 |")
    lines.append("|---|---|---|---|---|")
    for e in report["files"]:
        lines.append(f"| {e['file']} | {'、'.join(e['sheets'])} | {e['rows_in']} "
                     f"| {e['rows_kept']} | {e['skipped_empty']} |")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Excel 多表合并：多文件多工作表按列名对齐合并")
    parser.add_argument("inputs", nargs="+", help="输入文件（.xlsx / .csv，可多个）")
    parser.add_argument("-o", "--output", default="merged.xlsx",
                        help="输出文件（.xlsx 或 .csv），默认 merged.xlsx")
    parser.add_argument("--sheets", default=None,
                        help="只合并指定工作表，逗号分隔，如 --sheets 华东,华南")
    parser.add_argument("--dedupe", action="store_true", help="整行去重")
    parser.add_argument("--source-column", action="store_true",
                        help="增加「来源文件 / 来源工作表」两列")
    parser.add_argument("--report", default=None, help="合并报告输出路径（Markdown）")
    args = parser.parse_args(argv)

    sheets = [s.strip() for s in args.sheets.split(",")] if args.sheets else None
    headers, rows, report = merge_tables(
        args.inputs, sheets=sheets, dedupe=args.dedupe,
        source_column=args.source_column)

    out = Path(args.output)
    if out.suffix.lower() == ".csv":
        write_csv(headers, rows, out)
    else:
        write_xlsx(headers, rows, out)

    report_text = build_report(report)
    if args.report:
        Path(args.report).write_text(report_text, encoding="utf-8")

    print(f"合并完成：{len(args.inputs)} 个文件 -> {out}")
    print(f"统一列 {len(headers)} 列，输出 {report['total_out']} 行"
          f"（跳过空行 {report['skipped_empty']}，去重 {report['deduped']}）")
    if args.report:
        print(f"报告已写入 {args.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
