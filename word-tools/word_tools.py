#!/usr/bin/env python3
"""77工作室 Word 文档工具：docx 转 txt、批量替换文本、提取表格到 CSV。

优先用 python-docx；未安装时降级为标准库引擎（直接解析 docx 的 XML），
只支持纯文本与表格提取，替换功能降级引擎同样可用（段落级替换）。
"""
import argparse
import csv
import io
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def _load_docx_stdlib(path):
    """标准库引擎：返回 (段落列表, 表格列表[行[单元格]])"""
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml")
    root = ET.fromstring(xml)
    paras = []
    for p in root.iter(f"{{{NS['w']}}}p"):
        text = "".join(t.text or "" for t in p.iter(f"{{{NS['w']}}}t"))
        paras.append(text)
    tables = []
    for tbl in root.iter(f"{{{NS['w']}}}tbl"):
        rows = []
        for tr in tbl.findall("w:tr", NS):
            cells = []
            for tc in tr.findall("w:tc", NS):
                cells.append("".join(t.text or "" for t in tc.iter(f"{{{NS['w']}}}t")))
            rows.append(cells)
        tables.append(rows)
    return paras, tables


def load_docx(path):
    try:
        from docx import Document
        doc = Document(path)
        paras = [p.text for p in doc.paragraphs]
        tables = [[[c.text for c in row.cells] for row in t.rows] for t in doc.tables]
        return paras, tables, "python-docx"
    except ImportError:
        paras, tables = _load_docx_stdlib(path)
        return paras, tables, "stdlib"


def cmd_to_txt(args):
    paras, tables, engine = load_docx(args.input)
    out = "\n".join(paras)
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"已写出 {args.out}（{len(paras)} 段，引擎 {engine}）")
    else:
        print(out)
    return 0


def cmd_replace(args):
    pairs = []
    for item in args.pairs:
        if "=" not in item:
            print(f"替换对格式应为 旧=新：{item}", file=sys.stderr)
            return 2
        old, new = item.split("=", 1)
        pairs.append((old, new))
    count = 0
    try:
        from docx import Document
        doc = Document(args.input)
        targets = list(doc.paragraphs)
        for t in doc.tables:
            for row in t.rows:
                for c in row.cells:
                    targets.extend(c.paragraphs)
        for p in targets:
            for old, new in pairs:
                if old in p.text:
                    count += p.text.count(old)
                    for run in p.runs:
                        if old in run.text:
                            run.text = run.text.replace(old, new)
                    if old in p.text:  # 跨 run 的情况整体替换
                        p.text = p.text.replace(old, new)
        doc.save(args.out)
        engine = "python-docx"
    except ImportError:
        # 标准库降级：替换 document.xml 中的文本节点（跨节点替换可能不完整，如实提示）
        with zipfile.ZipFile(args.input) as z:
            items = {n: z.read(n) for n in z.namelist()}
        xml = items["word/document.xml"].decode("utf-8")
        for old, new in pairs:
            count += xml.count(old)
            xml = xml.replace(old, new)
        items["word/document.xml"] = xml.encode("utf-8")
        with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
            for n, data in items.items():
                z.writestr(n, data)
        engine = "stdlib（跨格式节点替换可能不完整，建议 pip install python-docx）"
    print(f"替换完成：{count} 处 → {args.out}（引擎 {engine}）")
    return 0


def cmd_tables(args):
    _, tables, engine = load_docx(args.input)
    if not tables:
        print("文档中没有表格。")
        return 0
    base = Path(args.out_prefix) if args.out_prefix else Path(args.input).with_suffix("")
    for i, rows in enumerate(tables, 1):
        out = f"{base}_table{i}.csv"
        with open(out, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(rows)
        print(f"表格{i}：{len(rows)} 行 → {out}")
    print(f"共提取 {len(tables)} 个表格（引擎 {engine}）")
    return 0


def cmd_info(args):
    paras, tables, engine = load_docx(args.input)
    chars = sum(len(p) for p in paras)
    print(f"段落：{len(paras)}  表格：{len(tables)}  正文字数：{chars}  引擎：{engine}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Word 文档工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("to-txt", help="docx 转纯文本")
    p.add_argument("input"); p.add_argument("-o", "--out")
    p.set_defaults(func=cmd_to_txt)
    p = sub.add_parser("replace", help="批量替换文本（旧=新，可多个）")
    p.add_argument("input"); p.add_argument("pairs", nargs="+")
    p.add_argument("-o", "--out", required=True)
    p.set_defaults(func=cmd_replace)
    p = sub.add_parser("tables", help="提取所有表格到 CSV")
    p.add_argument("input"); p.add_argument("--out-prefix")
    p.set_defaults(func=cmd_tables)
    p = sub.add_parser("info", help="查看段落/表格/字数")
    p.add_argument("input")
    p.set_defaults(func=cmd_info)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
