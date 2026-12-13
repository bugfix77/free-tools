#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
excel_tools.py — Excel 进阶工具（77工作室免费小工具）

excel_merger 负责「多表合并」，这个工具负责反方向的活：
- split-sheets：一个工作簿多个工作表，拆成多个文件（一表一文件）
- split-by：按某一列的值拆表（如按城市/部门拆），每个值一个文件
- pivot：透视汇总——按列分组，对数值列求和/计数/平均/最大/最小

用法：
    python excel_tools.py split-sheets 汇总.xlsx -o 拆分结果
    python excel_tools.py split-by 订单.xlsx --column 城市 -o 按城市
    python excel_tools.py pivot 订单.xlsx --group 城市 --value 金额 --agg sum
    python excel_tools.py pivot 订单.csv --group 城市,品类 --value 金额 -o 透视.csv

依赖：读写 .xlsx 需 openpyxl（pip install openpyxl）；.csv 纯标准库。
"""
import argparse
import csv
import datetime
import re
import sys
from pathlib import Path

AGGS = ("sum", "count", "avg", "min", "max")


def _norm_header(value):
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _norm_cell(value):
    """单元格归一化：None->''；日期转 YYYY-MM-DD；字符串去首尾空格；数字保留原值。"""
    if value is None:
        return ""
    if isinstance(value, datetime.datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S") if value.time() != datetime.time() else value.strftime("%Y-%m-%d")
    if isinstance(value, datetime.date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, str):
        return value.strip()
    return value


def read_csv_table(path):
    """读 CSV，返回 (表头列表, 数据行列表[dict])。"""
    with open(path, newline="", encoding="utf-8-sig") as f:
        raw = list(csv.reader(f))
    if not raw:
        return [], []
    headers = [_norm_header(h) for h in raw[0]]
    rows = []
    for line in raw[1:]:
        if not any(str(c).strip() for c in line):
            continue
        row = {}
        for i, h in enumerate(headers):
            if h is None:
                continue
            row[h] = _norm_cell(line[i]) if i < len(line) else ""
        rows.append(row)
    return [h for h in headers if h is not None], rows


def list_sheets(path):
    """返回工作簿的工作表名列表；CSV 返回空列表。"""
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return []
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise RuntimeError("读写 Excel 需要 openpyxl，请先运行：pip install openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        return list(wb.sheetnames)
    finally:
        wb.close()


def read_xlsx_table(path, sheet=None):
    """读 xlsx 指定工作表（默认第一个），返回 (表头, 数据行)。"""
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise RuntimeError("读写 Excel 需要 openpyxl，请先运行：pip install openpyxl")
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet is None:
            ws = wb[wb.sheetnames[0]]
        elif sheet in wb.sheetnames:
            ws = wb[sheet]
        else:
            raise ValueError(f"工作表不存在：{sheet}（可用：{', '.join(wb.sheetnames)}）")
        raw = list(ws.iter_rows(values_only=True))
    finally:
        wb.close()
    if not raw:
        return [], []
    headers = [_norm_header(h) for h in raw[0]]
    rows = []
    for line in raw[1:]:
        if all(c is None or str(c).strip() == "" for c in line):
            continue
        row = {}
        for i, h in enumerate(headers):
            if h is None:
                continue
            row[h] = _norm_cell(line[i]) if i < len(line) else ""
        rows.append(row)
    return [h for h in headers if h is not None], rows


def read_table(path, sheet=None):
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        return read_csv_table(path)
    if suffix in (".xlsx", ".xlsm"):
        return read_xlsx_table(path, sheet)
    raise ValueError(f"不支持的文件类型：{suffix}（支持 .xlsx / .xlsm / .csv）")


def write_table(path, headers, rows, sheet_name="Sheet1"):
    """按扩展名写 CSV 或 XLSX。rows 为 dict 列表。"""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in rows:
                writer.writerow([row.get(h, "") for h in headers])
    elif suffix in (".xlsx", ".xlsm"):
        try:
            from openpyxl import Workbook
        except ImportError:
            raise RuntimeError("写 Excel 需要 openpyxl，请先运行：pip install openpyxl")
        wb = Workbook()
        ws = wb.active
        ws.title = (sheet_name or "Sheet1")[:31]
        ws.append(list(headers))
        for row in rows:
            ws.append([row.get(h, "") for h in headers])
        wb.save(path)
    else:
        raise ValueError(f"不支持的输出类型：{suffix}（支持 .xlsx / .csv）")


_INVALID_FILENAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def sanitize_filename(name, fallback="未命名"):
    """把任意值变成安全文件名：非法字符替换为下划线，截断到 50 字。"""
    text = _INVALID_FILENAME.sub("_", str(name)).strip().strip(".")
    text = re.sub(r"\s+", " ", text)
    if len(text) > 50:
        text = text[:50].rstrip()
    return text or fallback


def _unique_path(outdir, base, ext):
    candidate = outdir / f"{base}{ext}"
    n = 1
    while candidate.exists():
        candidate = outdir / f"{base} ({n}){ext}"
        n += 1
    return candidate


def split_sheets(input_path, outdir, fmt="xlsx"):
    """把工作簿的每个工作表拆成一个文件。返回 [(工作表名, 输出路径, 行数)]。"""
    input_path = Path(input_path)
    outdir = Path(outdir)
    sheets = list_sheets(input_path)
    if not sheets:
        raise ValueError("输入不是多工作表文件（CSV 没有工作表可拆），请用 .xlsx 工作簿")
    outdir.mkdir(parents=True, exist_ok=True)
    ext = ".csv" if fmt == "csv" else ".xlsx"
    results = []
    for sheet in sheets:
        headers, rows = read_xlsx_table(input_path, sheet)
        base = sanitize_filename(f"{input_path.stem}_{sheet}")
        out_path = _unique_path(outdir, base, ext)
        write_table(out_path, headers, rows, sheet_name=sheet)
        results.append((sheet, out_path, len(rows)))
    return results


def split_by_column(input_path, column, outdir, fmt="xlsx", sheet=None):
    """按列值拆表：每个不同的列值生成一个文件。返回 [(列值, 输出路径, 行数)]。"""
    input_path = Path(input_path)
    outdir = Path(outdir)
    headers, rows = read_table(input_path, sheet)
    if column not in headers:
        raise ValueError(f"列不存在：{column}（可用列：{', '.join(headers)}）")
    groups = {}
    order = []
    for row in rows:
        value = row.get(column, "")
        key = "" if value is None else str(value).strip()
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(row)
    outdir.mkdir(parents=True, exist_ok=True)
    ext = ".csv" if fmt == "csv" else ".xlsx"
    results = []
    for key in order:
        label = key if key else "未分类"
        base = sanitize_filename(f"{input_path.stem}_{label}")
        out_path = _unique_path(outdir, base, ext)
        write_table(out_path, headers, groups[key], sheet_name=label)
        results.append((label, out_path, len(groups[key])))
    return results


def parse_number(value):
    """把单元格值解析成数字：处理千分位、货币符号、百分号。失败返回 None。"""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    is_percent = text.endswith("%")
    text = text.replace(",", "").replace("，", "").replace("¥", "").replace("￥", "").replace("$", "").replace("%", "").strip()
    try:
        number = float(text)
    except ValueError:
        return None
    return number / 100.0 if is_percent else number


def _format_number(number):
    """整数值显示为整数，其余保留两位小数（去掉末尾零）。"""
    if number is None:
        return ""
    if float(number).is_integer():
        return int(number)
    return round(float(number), 2)


def pivot(rows, group_cols, value_col=None, agg="sum"):
    """
    透视汇总。返回 (输出表头, 输出行列表[dict])。
    - group_cols：分组列名列表（1~3 列）
    - value_col：数值列（agg=count 时可省略，按行数计数）
    - agg：sum/count/avg/min/max
    非数值单元格在 sum/avg/min/max 时跳过；avg 分母为成功解析的个数。
    """
    if agg not in AGGS:
        raise ValueError(f"不支持的聚合方式：{agg}（可用：{', '.join(AGGS)}）")
    if not group_cols:
        raise ValueError("至少需要一个分组列")
    if agg != "count" and not value_col:
        raise ValueError(f"agg={agg} 需要指定数值列 --value")
    groups = {}
    order = []
    for row in rows:
        key = tuple("" if row.get(c, "") is None else str(row.get(c, "")).strip() for c in group_cols)
        if key not in groups:
            groups[key] = {"count": 0, "nums": []}
            order.append(key)
        groups[key]["count"] += 1
        if value_col:
            number = parse_number(row.get(value_col, ""))
            if number is not None:
                groups[key]["nums"].append(number)
    value_label = {"sum": "求和", "count": "计数", "avg": "平均", "min": "最小", "max": "最大"}[agg]
    result_header = f"{value_col}_{value_label}" if value_col else "计数"
    out_headers = list(group_cols) + [result_header]
    out_rows = []
    for key in order:
        info = groups[key]
        nums = info["nums"]
        if agg == "count":
            result = len(nums) if value_col else info["count"]
        elif not nums:
            result = ""
        elif agg == "sum":
            result = _format_number(sum(nums))
        elif agg == "avg":
            result = _format_number(sum(nums) / len(nums))
        elif agg == "min":
            result = _format_number(min(nums))
        else:
            result = _format_number(max(nums))
        out = {col: key[i] for i, col in enumerate(group_cols)}
        out[result_header] = result
        out_rows.append(out)
    return out_headers, out_rows


def _print_table(headers, rows):
    widths = []
    for h in headers:
        width = len(str(h))
        for row in rows:
            width = max(width, len(str(row.get(h, ""))))
        widths.append(width)
    def fmt(values):
        return " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(values))
    print(fmt(headers))
    print("-+-".join("-" * w for w in widths))
    for row in rows:
        print(fmt([row.get(h, "") for h in headers]))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Excel 进阶工具：拆表（按工作表/按列值）与透视汇总")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("split-sheets", help="每个工作表拆成一个文件")
    p.add_argument("input", help="输入 .xlsx 工作簿")
    p.add_argument("-o", "--outdir", default="拆分结果", help="输出目录（默认：拆分结果）")
    p.add_argument("--format", choices=("xlsx", "csv"), default="xlsx", help="输出格式（默认 xlsx）")

    p = sub.add_parser("split-by", help="按某一列的值拆表")
    p.add_argument("input", help="输入文件（.xlsx / .csv）")
    p.add_argument("--column", required=True, help="按哪一列的值拆分")
    p.add_argument("-o", "--outdir", default="拆分结果", help="输出目录（默认：拆分结果）")
    p.add_argument("--format", choices=("xlsx", "csv"), default="xlsx", help="输出格式（默认 xlsx）")
    p.add_argument("--sheet", default=None, help="工作表名（默认第一个）")

    p = sub.add_parser("pivot", help="透视汇总：分组求和/计数/平均/最大/最小")
    p.add_argument("input", help="输入文件（.xlsx / .csv）")
    p.add_argument("--group", required=True, help="分组列，多个用逗号分隔，如 城市,品类")
    p.add_argument("--value", default=None, help="数值列（agg=count 时可省略）")
    p.add_argument("--agg", choices=AGGS, default="sum", help="聚合方式（默认 sum）")
    p.add_argument("--sheet", default=None, help="工作表名（默认第一个）")
    p.add_argument("-o", "--output", default=None, help="输出文件（.xlsx/.csv），不填则打印到屏幕")

    args = parser.parse_args(argv)
    try:
        if args.command == "split-sheets":
            results = split_sheets(args.input, args.outdir, args.format)
            for sheet, out_path, n in results:
                print(f"工作表「{sheet}」-> {out_path}（{n} 行）")
            print(f"完成：共拆出 {len(results)} 个文件，在目录 {args.outdir}/")
        elif args.command == "split-by":
            results = split_by_column(args.input, args.column, args.outdir, args.format, args.sheet)
            for label, out_path, n in results:
                print(f"「{args.column}={label}」-> {out_path}（{n} 行）")
            print(f"完成：共拆出 {len(results)} 个文件，在目录 {args.outdir}/")
        elif args.command == "pivot":
            headers, rows = read_table(args.input, args.sheet)
            group_cols = [c.strip() for c in args.group.split(",") if c.strip()]
            for col in group_cols + ([args.value] if args.value else []):
                if col not in headers:
                    raise ValueError(f"列不存在：{col}（可用列：{', '.join(headers)}）")
            out_headers, out_rows = pivot(rows, group_cols, args.value, args.agg)
            if args.output:
                write_table(args.output, out_headers, out_rows, sheet_name="透视汇总")
                print(f"透视结果已写入 {args.output}（{len(out_rows)} 组）")
            else:
                _print_table(out_headers, out_rows)
                print(f"（共 {len(out_rows)} 组，源数据 {len(rows)} 行）")
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
