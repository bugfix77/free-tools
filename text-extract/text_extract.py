#!/usr/bin/env python3
"""text_extract.py — 文本提取工具（77工作室免费工具）

功能：
  extract  批量从 PDF/Word/Excel/文本文件提取文本，汇总成一份带文件头的文本
  search   在多个文档里搜关键词，定位到文件与行（上下文各1行）

支持格式：.pdf .docx .xlsx .csv .txt .md
PDF 优先 pypdf，未安装降级标准库引擎（FlateDecode 内容流提取）；
docx/xlsx 用标准库 XML 解析（xlsx 有 openpyxl 时优先用它，效果更全）。
加密或对象流 PDF 降级引擎提取不到时会明确报错提示装 pypdf，不静默失败。
"""
import argparse
import os
import re
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

SUPPORTED = {".pdf", ".docx", ".xlsx", ".csv", ".txt", ".md"}


# ---------- PDF ----------
def _pdf_text_from_stream(raw: bytes) -> str:
    parts = []
    for m in re.finditer(rb"\((?:\\.|[^\\()])*\)\s*Tj", raw):
        s = m.group(0)
        inner = s[s.index(b"(") + 1:s.rindex(b")")]
        parts.append(inner.replace(rb"\(", b"(").replace(rb"\)", b")")
                     .replace(rb"\\", b"\\").decode("latin-1"))
    for m in re.finditer(rb"\[(.*?)\]\s*TJ", raw, re.DOTALL):
        seg = "".join(t[1:-1].decode("latin-1")
                      for t in re.findall(rb"\((?:\\.|[^\\()])*\)", m.group(1)))
        parts.append(seg)
    for m in re.finditer(rb"<([0-9A-Fa-f\s]+)>\s*Tj", raw):
        hexs = re.sub(rb"\s+", b"", m.group(1))
        if len(hexs) % 2:
            hexs += b"0"
        try:
            b = bytes.fromhex(hexs.decode("ascii"))
            parts.append(b.decode("utf-16-be") if b.startswith(b"\xfe\xff")
                         else b.decode("latin-1"))
        except (ValueError, UnicodeDecodeError):
            continue
    return "".join(parts)


def extract_pdf(path):
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        pages = [(p.extract_text() or "") for p in reader.pages]
        return "\n".join(pages).strip(), "pypdf"
    except ImportError:
        pass
    data = open(path, "rb").read()
    if b"/ObjStm" in data or b"/Encrypt" in data:
        raise RuntimeError("该 PDF 使用对象流或加密，降级引擎无法提取，请安装 pypdf：pip install pypdf")
    chunks = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.DOTALL):
        raw = m.group(1).strip(b"\r\n")
        head = data[max(0, m.start() - 200):m.start()]
        if b"FlateDecode" in head:
            try:
                raw = zlib.decompress(raw)
            except zlib.error:
                continue
        text = _pdf_text_from_stream(raw)
        if text:
            chunks.append(text)
    if not chunks:
        raise RuntimeError("降级引擎未提取到文本（可能是扫描版 PDF），请安装 pypdf 或先 OCR：pip install pypdf")
    return "\n".join(chunks).strip(), "stdlib"


# ---------- DOCX ----------
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def extract_docx(path):
    try:
        from docx import Document
        doc = Document(path)
        lines = [p.text for p in doc.paragraphs]
        for t in doc.tables:
            for row in t.rows:
                lines.append("\t".join(c.text for c in row.cells))
        return "\n".join(lines).strip(), "python-docx"
    except ImportError:
        pass
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    lines = []
    for p in root.iter(f"{W_NS}p"):
        lines.append("".join(t.text or "" for t in p.iter(f"{W_NS}t")))
    return "\n".join(lines).strip(), "stdlib"


# ---------- XLSX ----------
S_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _xlsx_stdlib(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.iter(f"{S_NS}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{S_NS}t")))
        lines = []
        sheets = sorted(n for n in names
                        if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        for sn in sheets:
            root = ET.fromstring(z.read(sn))
            for row in root.iter(f"{S_NS}row"):
                cells = []
                for c in row.findall(f"{S_NS}c"):
                    v = c.find(f"{S_NS}v")
                    if v is None:
                        is_elem = c.find(f"{S_NS}is")
                        cells.append("".join(t.text or "" for t in is_elem.iter(f"{S_NS}t"))
                                     if is_elem is not None else "")
                        continue
                    if c.get("t") == "s":
                        idx = int(v.text or 0)
                        cells.append(shared[idx] if idx < len(shared) else "")
                    else:
                        cells.append(v.text or "")
                lines.append("\t".join(cells))
    return "\n".join(lines).strip()


def extract_xlsx(path):
    try:
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        lines = []
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                lines.append("\t".join("" if v is None else str(v) for v in row))
        wb.close()
        return "\n".join(lines).strip(), "openpyxl"
    except ImportError:
        return _xlsx_stdlib(path), "stdlib"


# ---------- 通用 ----------
def extract_file(path):
    """返回 (文本, 引擎名)。不支持的格式抛 ValueError。"""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return extract_pdf(path)
    if ext == ".docx":
        return extract_docx(path)
    if ext == ".xlsx":
        return extract_xlsx(path)
    if ext in (".txt", ".md", ".csv"):
        return open(path, encoding="utf-8", errors="replace").read().strip(), "text"
    raise ValueError(f"不支持的格式：{ext}（支持 pdf/docx/xlsx/csv/txt/md）")


def collect_files(paths, recursive=False):
    files = []
    for p in paths:
        if os.path.isfile(p):
            if os.path.splitext(p)[1].lower() in SUPPORTED:
                files.append(p)
        elif os.path.isdir(p):
            if recursive:
                for root, _d, names in os.walk(p):
                    for n in sorted(names):
                        if os.path.splitext(n)[1].lower() in SUPPORTED:
                            files.append(os.path.join(root, n))
            else:
                for n in sorted(os.listdir(p)):
                    fp = os.path.join(p, n)
                    if os.path.isfile(fp) and os.path.splitext(n)[1].lower() in SUPPORTED:
                        files.append(fp)
    return files


def extract_all(paths, out_path, recursive=False):
    files = collect_files(paths, recursive)
    blocks, report = [], []
    for fp in files:
        try:
            text, engine = extract_file(fp)
            blocks.append(f"===== {os.path.basename(fp)}（{len(text)} 字，引擎 {engine}）=====\n{text}")
            report.append({"file": fp, "chars": len(text), "engine": engine, "error": None})
        except Exception as e:  # 单文件失败不拖垮整批，如实记录
            blocks.append(f"===== {os.path.basename(fp)}（提取失败）=====\n{e}")
            report.append({"file": fp, "chars": 0, "engine": None, "error": str(e)})
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(blocks) + "\n")
    return report


def search_keyword(paths, keyword, recursive=False, ignore_case=False):
    files = collect_files(paths, recursive)
    hits = []
    kw = keyword.lower() if ignore_case else keyword
    for fp in files:
        try:
            text, _ = extract_file(fp)
        except Exception as e:
            hits.append({"file": fp, "line": None, "text": f"提取失败：{e}", "error": True})
            continue
        lines = text.split("\n")
        for i, line in enumerate(lines):
            hay = line.lower() if ignore_case else line
            if kw in hay:
                ctx_before = lines[i - 1] if i > 0 else ""
                ctx_after = lines[i + 1] if i + 1 < len(lines) else ""
                hits.append({"file": fp, "line": i + 1, "text": line,
                             "before": ctx_before, "after": ctx_after,
                             "error": False})
    return hits


def main(argv=None):
    p = argparse.ArgumentParser(description="文本提取工具：批量提取汇总 / 关键词定位")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("extract", help="批量提取文本汇总")
    e.add_argument("paths", nargs="+", help="文件或文件夹")
    e.add_argument("-o", "--out", default="extracted.txt")
    e.add_argument("--recursive", action="store_true")

    s = sub.add_parser("search", help="关键词搜索定位")
    s.add_argument("keyword")
    s.add_argument("paths", nargs="+")
    s.add_argument("-i", "--ignore-case", action="store_true")
    s.add_argument("--recursive", action="store_true")

    args = p.parse_args(argv)

    if args.cmd == "extract":
        report = extract_all(args.paths, args.out, args.recursive)
        if not report:
            print("没有找到支持的文件（pdf/docx/xlsx/csv/txt/md）。", file=sys.stderr)
            return 1
        ok = 0
        for r in report:
            if r["error"]:
                print(f"✗ {os.path.basename(r['file'])}：{r['error']}")
            else:
                ok += 1
                print(f"✓ {os.path.basename(r['file'])}：{r['chars']} 字（{r['engine']}）")
        print(f"共 {len(report)} 个文件，成功 {ok} 个，汇总 → {args.out}")
        return 0 if ok else 1

    if args.cmd == "search":
        hits = search_keyword(args.paths, args.keyword, args.recursive, args.ignore_case)
        real = [h for h in hits if not h["error"]]
        for h in hits:
            if h["error"]:
                print(f"✗ {os.path.basename(h['file'])}：{h['text']}")
        for h in real:
            print(f"{os.path.basename(h['file'])} 第{h['line']}行：{h['text']}")
            if h["before"]:
                print(f"    上文：{h['before']}")
            if h["after"]:
                print(f"    下文：{h['after']}")
        print(f"共命中 {len(real)} 处（关键词：{args.keyword}）")
        return 0 if real else 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
