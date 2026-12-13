#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""csv_tools.py — CSV 进阶工具（77工作室免费小工具）

功能：多文件合并（按列名对齐）、按列筛选、排序、去重、转 Excel、快速体检。
纯标准库实现，转 Excel 用内置的最小 xlsx 写入器，不需要 openpyxl。

用法：
    python csv_tools.py merge 1月.csv 2月.csv -o 合并.csv [--dedupe] [--source]
    python csv_tools.py filter 订单.csv --where "城市=上海" --where "金额>100" -o 筛选.csv
    python csv_tools.py sort 订单.csv --by 金额 --numeric --desc -o 排序.csv
    python csv_tools.py dedupe 名单.csv [--key 手机号] -o 去重.csv
    python csv_tools.py to-excel 订单.csv -o 订单.xlsx
    python csv_tools.py info 订单.csv
"""

import argparse
import csv
import io
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


# ---------- 基础读写 ----------

def read_csv(path):
    """读取 CSV，返回 (表头列表, 行字典列表)。自动处理 utf-8-sig 与 gb18030。"""
    raw = Path(path).read_bytes()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip() for h in (reader.fieldnames or []) if h is not None]
    rows = []
    for row in reader:
        clean = {}
        for h in headers:
            v = row.get(h)
            clean[h] = "" if v is None else str(v)
        rows.append(clean)
    return headers, rows


def write_csv(path, headers, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=headers)
        w.writeheader()
        for r in rows:
            w.writerow({h: r.get(h, "") for h in headers})


def to_number(s):
    """把 '¥1,200.50' / '12.5%' / '300' 解析成 float；失败返回 None。"""
    if s is None:
        return None
    t = str(s).strip().replace(",", "").replace("¥", "").replace("￥", "")
    if t.endswith("%"):
        t = t[:-1]
    try:
        return float(t)
    except ValueError:
        return None


# ---------- merge ----------

def merge_files(paths, dedupe=False, source=False):
    headers = []
    all_rows = []
    for p in paths:
        hs, rows = read_csv(p)
        for h in hs:
            if h not in headers:
                headers.append(h)
        for r in rows:
            nr = {h: r.get(h, "") for h in headers}
            if source:
                nr["来源文件"] = Path(p).name
            all_rows.append(nr)
    if source and "来源文件" not in headers:
        headers.append("来源文件")
    # 后读文件可能带来新列：把先读的行统一补齐所有列
    all_rows = [{h: r.get(h, "") for h in headers} for r in all_rows]
    removed = 0
    if dedupe:
        seen = set()
        uniq = []
        for r in all_rows:
            key = tuple(r.get(h, "") for h in headers if h != "来源文件")
            if key in seen:
                removed += 1
                continue
            seen.add(key)
            uniq.append(r)
        all_rows = uniq
    return headers, all_rows, removed


# ---------- filter ----------

OPERATORS = ["!=", ">=", "<=", "=", ">", "<"]


def parse_condition(cond):
    """解析 '城市=上海' / '金额>100' / '备注 contains 加急'。返回 (列, 操作, 值)。"""
    cond = cond.strip()
    if " contains " in cond:
        col, val = cond.split(" contains ", 1)
        return col.strip(), "contains", val.strip()
    for op in OPERATORS:
        if op in cond:
            col, val = cond.split(op, 1)
            return col.strip(), op, val.strip()
    raise ValueError(f"无法解析筛选条件：{cond}（支持 = != > < >= <= contains）")


def row_matches(row, col, op, val):
    cell = row.get(col, "")
    if op == "contains":
        return val in cell
    cn, vn = to_number(cell), to_number(val)
    if cn is not None and vn is not None:
        a, b = cn, vn
    else:
        a, b = cell.strip(), val
    if op == "=":
        return a == b
    if op == "!=":
        return a != b
    if op == ">":
        return a > b
    if op == "<":
        return a < b
    if op == ">=":
        return a >= b
    if op == "<=":
        return a <= b
    return False


def filter_rows(headers, rows, conditions):
    parsed = [parse_condition(c) for c in conditions]
    for col, _op, _v in parsed:
        if col not in headers:
            raise ValueError(f"列「{col}」不存在。可用列：{', '.join(headers)}")
    return [r for r in rows if all(row_matches(r, c, o, v) for c, o, v in parsed)]


# ---------- sort / dedupe ----------

def sort_rows(headers, rows, by, numeric=False, desc=False):
    if by not in headers:
        raise ValueError(f"列「{by}」不存在。可用列：{', '.join(headers)}")
    def key_fn(r):
        v = r.get(by, "")
        if numeric:
            n = to_number(v)
            return (0, n) if n is not None else (1, 0.0)
        return (0, v)
    return sorted(rows, key=key_fn, reverse=desc)


def dedupe_rows(headers, rows, keys=None):
    seen = set()
    uniq = []
    removed = 0
    for r in rows:
        if keys:
            k = tuple(r.get(c, "") for c in keys)
        else:
            k = tuple(r.get(h, "") for h in headers)
        if k in seen:
            removed += 1
            continue
        seen.add(k)
        uniq.append(r)
    return uniq, removed


# ---------- to-excel（内置最小 xlsx 写入器） ----------

def _col_letter(i):
    s = ""
    i += 1
    while i:
        i, rem = divmod(i - 1, 26)
        s = chr(65 + rem) + s
    return s


def write_xlsx(path, headers, rows, sheet_name="Sheet1"):
    """用标准库写一个最小可用的 .xlsx（inlineStr 单元格，数字自动识别）。"""
    def cell_xml(r_idx, c_idx, value):
        ref = f"{_col_letter(c_idx)}{r_idx + 1}"
        n = to_number(value) if value != "" else None
        # 形如 00123 的编号保持文本，避免丢前导零
        if n is not None and not (len(str(value)) > 1 and str(value).startswith("0") and "." not in str(value)):
            return f'<c r="{ref}"><v>{n}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t>{xml_escape(str(value))}</t></is></c>'

    rows_xml = []
    rows_xml.append('<row r="1">' + "".join(cell_xml(0, i, h) for i, h in enumerate(headers)) + "</row>")
    for ri, r in enumerate(rows, start=1):
        rows_xml.append(f'<row r="{ri + 1}">' + "".join(cell_xml(ri, ci, r.get(h, "")) for ci, h in enumerate(headers)) + "</row>")
    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetData>" + "".join(rows_xml) + "</sheetData></worksheet>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{xml_escape(sheet_name)}" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/worksheets/sheet1.xml", sheet)


# ---------- info ----------

def info_report(headers, rows):
    lines = [f"行数：{len(rows)}（不含表头）", f"列数：{len(headers)}"]
    for h in headers:
        vals = [r.get(h, "") for r in rows]
        empty = sum(1 for v in vals if v.strip() == "")
        distinct = len(set(vals))
        nums = [n for n in (to_number(v) for v in vals if v.strip() != "") if n is not None]
        extra = ""
        if nums and len(nums) == len(vals) - empty:
            extra = f"，数值列：最小 {min(nums):g} / 最大 {max(nums):g} / 合计 {sum(nums):g}"
        lines.append(f"- {h}：空值 {empty}，不同值 {distinct}{extra}")
    return "\n".join(lines)


# ---------- CLI ----------

def main(argv=None):
    p = argparse.ArgumentParser(description="CSV 进阶工具：合并/筛选/排序/去重/转Excel/体检")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("merge", help="多文件合并（按列名对齐）")
    m.add_argument("files", nargs="+")
    m.add_argument("-o", "--output", required=True)
    m.add_argument("--dedupe", action="store_true", help="合并后整行去重")
    m.add_argument("--source", action="store_true", help="加一列「来源文件」")

    f = sub.add_parser("filter", help="按列筛选")
    f.add_argument("file")
    f.add_argument("--where", action="append", required=True, help='条件，如 "城市=上海" "金额>100"，可重复（AND）')
    f.add_argument("-o", "--output", required=True)

    s = sub.add_parser("sort", help="按列排序")
    s.add_argument("file")
    s.add_argument("--by", required=True)
    s.add_argument("--numeric", action="store_true")
    s.add_argument("--desc", action="store_true")
    s.add_argument("-o", "--output", required=True)

    d = sub.add_parser("dedupe", help="去重")
    d.add_argument("file")
    d.add_argument("--key", action="append", help="按这些列判重（可重复）；不给则整行判重")
    d.add_argument("-o", "--output", required=True)

    t = sub.add_parser("to-excel", help="转 .xlsx")
    t.add_argument("file")
    t.add_argument("-o", "--output", required=True)

    i = sub.add_parser("info", help="快速体检")
    i.add_argument("file")

    args = p.parse_args(argv)
    try:
        if args.cmd == "merge":
            headers, rows, removed = merge_files(args.files, dedupe=args.dedupe, source=args.source)
            write_csv(args.output, headers, rows)
            print(f"已合并 {len(args.files)} 个文件 → {args.output}：{len(rows)} 行"
                  + (f"，去重删除 {removed} 行" if args.dedupe else ""))
        elif args.cmd == "filter":
            headers, rows = read_csv(args.file)
            out = filter_rows(headers, rows, args.where)
            write_csv(args.output, headers, out)
            print(f"筛选完成：{len(rows)} 行 → {len(out)} 行，已写入 {args.output}")
        elif args.cmd == "sort":
            headers, rows = read_csv(args.file)
            out = sort_rows(headers, rows, args.by, numeric=args.numeric, desc=args.desc)
            write_csv(args.output, headers, out)
            print(f"已按「{args.by}」{'降序' if args.desc else '升序'}排序 {len(out)} 行 → {args.output}")
        elif args.cmd == "dedupe":
            headers, rows = read_csv(args.file)
            for k in (args.key or []):
                if k not in headers:
                    raise ValueError(f"列「{k}」不存在。可用列：{', '.join(headers)}")
            out, removed = dedupe_rows(headers, rows, keys=args.key)
            write_csv(args.output, headers, out)
            print(f"去重完成：删除 {removed} 行，剩 {len(out)} 行 → {args.output}")
        elif args.cmd == "to-excel":
            headers, rows = read_csv(args.file)
            write_xlsx(args.output, headers, rows)
            print(f"已转换 {len(rows)} 行 → {args.output}")
        elif args.cmd == "info":
            headers, rows = read_csv(args.file)
            print(info_report(headers, rows))
    except (ValueError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
