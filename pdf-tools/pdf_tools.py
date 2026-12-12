#!/usr/bin/env python3
"""77工作室免费小工具：PDF合并、拆分与文本提取。

功能：
- merge: 把多个PDF按顺序合并成一个
- split: 把PDF按页拆成多个单页PDF（或指定页码范围）
- extract-text: 提取PDF中的文字到txt
- info: 查看PDF页数与基本信息

依赖：优先使用 pypdf（pip install pypdf）。若未安装，自动降级到
内置的标准库引擎（支持经典xref结构的PDF，覆盖绝大多数日常文件；
加密PDF与对象流压缩的PDF请安装pypdf后重试）。

作者：77工作室 https://github.com/bugfix77/free-tools
"""

from __future__ import annotations

import argparse
import re
import sys
import zlib
from pathlib import Path

try:
    from pypdf import PdfReader, PdfWriter

    HAS_PYPDF = True
except ImportError:  # pragma: no cover - exercised only without pypdf
    HAS_PYPDF = False


# ---------------------------------------------------------------------------
# 标准库降级引擎（无 pypdf 时使用）
# 原理：解析经典 xref PDF 的间接对象，复制页面对象及其引用闭包，
# 重新编号后组装新PDF。支持 FlateDecode 文本提取。
# ---------------------------------------------------------------------------

_OBJ_RE = re.compile(rb"(\d+)\s+(\d+)\s+obj\b(.*?)\bendobj\b", re.DOTALL)
_REF_RE = re.compile(rb"(\d+)\s+(\d+)\s+R\b")


class _FallbackPdf:
    """Minimal classic-xref PDF reader/writer built on the standard library."""

    def __init__(self, data: bytes):
        self.data = data
        self.objects: dict[int, bytes] = {}
        for m in _OBJ_RE.finditer(data):
            self.objects[int(m.group(1))] = m.group(3).strip()
        if not self.objects:
            raise ValueError("无法解析该PDF（可能是对象流压缩或加密文件），请安装 pypdf 后重试：pip install pypdf")
        self.pages = self._find_pages()

    def _find_pages(self) -> list[int]:
        # 页面对象：字典中含 /Type /Page 且不含 /Pages
        pages = []
        for num, body in self.objects.items():
            head = body.split(b"stream")[0]
            if re.search(rb"/Type\s*/Page\b(?!s)", head):
                pages.append(num)
        if not pages:
            raise ValueError("未找到页面对象，请安装 pypdf 后重试：pip install pypdf")
        # 按 /Pages 的 /Kids 顺序排序（若可解析）
        for body in self.objects.values():
            head = body.split(b"stream")[0]
            if re.search(rb"/Type\s*/Pages\b", head):
                kids = [int(n) for n, _ in _REF_RE.findall(head.split(b"/Kids")[-1].split(b"]")[0])] if b"/Kids" in head else []
                ordered = [k for k in kids if k in pages]
                if ordered:
                    return ordered + [p for p in pages if p not in ordered]
        return sorted(pages)

    def _closure(self, roots: list[int]) -> dict[int, bytes]:
        """Collect objects reachable from roots (excluding the Pages tree)."""
        seen: dict[int, bytes] = {}
        stack = list(roots)
        page_set = set(self.pages)
        while stack:
            num = stack.pop()
            if num in seen or num not in self.objects:
                continue
            body = self.objects[num]
            seen[num] = body
            head = body.split(b"stream")[0]
            for ref_num, _ in _REF_RE.findall(head):
                ref = int(ref_num)
                # 不跟随 /Parent 指向的 Pages 树，避免把整棵树拖进来
                if ref in page_set and ref not in roots:
                    continue
                if ref not in seen:
                    stack.append(ref)
        return seen

    def extract_text(self) -> str:
        chunks: list[str] = []
        for num in self.pages:
            body = self.objects[num]
            for ref_num, _ in _REF_RE.findall(body.split(b"stream")[0]):
                ref_body = self.objects.get(int(ref_num), b"")
                if b"stream" not in ref_body:
                    continue
                raw = ref_body.split(b"stream", 1)[1].strip(b"\r\n")
                raw = raw.rsplit(b"endstream", 1)[0].strip(b"\r\n")
                if b"FlateDecode" in ref_body.split(b"stream")[0]:
                    try:
                        raw = zlib.decompress(raw)
                    except zlib.error:
                        continue
                chunks.append(_text_from_content_stream(raw))
        return "\n".join(c for c in chunks if c).strip()


def _text_from_content_stream(raw: bytes) -> str:
    parts: list[str] = []
    for m in re.finditer(rb"\((?:\\.|[^\\()])*\)\s*Tj", raw):
        s = m.group(0)
        inner = s[s.index(b"(") + 1 : s.rindex(b")")]
        parts.append(inner.replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1"))
    for m in re.finditer(rb"\[(.*?)\]\s*TJ", raw, re.DOTALL):
        seg = "".join(
            t[1:-1].decode("latin-1") for t in re.findall(rb"\((?:\\.|[^\\()])*\)", m.group(1))
        )
        parts.append(seg)
    return "".join(parts)


def _build_pdf(page_sources: list[tuple[_FallbackPdf, int]]) -> bytes:
    """Assemble a new PDF from (source_pdf, page_object_number) pairs."""
    out_objects: dict[int, bytes] = {}
    next_num = 3  # 1=Catalog, 2=Pages
    page_nums: list[int] = []

    for src, page_num in page_sources:
        closure = src._closure([page_num])
        # 旧编号 -> 新编号
        mapping: dict[int, int] = {}
        for old in closure:
            mapping[old] = next_num
            next_num += 1
        for old, body in closure.items():
            head, sep, rest = body.partition(b"stream")

            def _renumber(m: re.Match) -> bytes:
                ref = int(m.group(1))
                return f"{mapping.get(ref, ref)} 0 R".encode()

            head = _REF_RE.sub(_renumber, head)
            # 页面 /Parent 统一指向新的 Pages 对象（2）
            head = re.sub(rb"/Parent\s+\d+\s+\d+\s+R", b"/Parent 2 0 R", head)
            out_objects[mapping[old]] = head + (sep + rest if sep else b"")
        page_nums.append(mapping[page_num])

    kids = " ".join(f"{n} 0 R" for n in page_nums)
    out_objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_nums)} >>".encode()
    out_objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"

    buf = bytearray(b"%PDF-1.4\n")
    offsets: dict[int, int] = {}
    for num in sorted(out_objects):
        offsets[num] = len(buf)
        buf += f"{num} 0 obj\n".encode() + out_objects[num] + b"\nendobj\n"
    xref_pos = len(buf)
    max_num = max(out_objects)
    buf += f"xref\n0 {max_num + 1}\n".encode()
    buf += b"0000000000 65535 f \n"
    for num in range(1, max_num + 1):
        buf += f"{offsets.get(num, 0):010d} 00000 n \n".encode()
    buf += f"trailer\n<< /Size {max_num + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode()
    return bytes(buf)


# ---------------------------------------------------------------------------
# 对外功能（pypdf 优先，降级引擎兜底）
# ---------------------------------------------------------------------------

def _parse_pages(spec: str | None, total: int) -> list[int]:
    """把 '1-3,5' 解析为 0 基页码列表；None 表示全部。"""
    if not spec:
        return list(range(total))
    pages: list[int] = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            pages.extend(range(int(start) - 1, int(end)))
        elif part:
            pages.append(int(part) - 1)
    bad = [p + 1 for p in pages if p < 0 or p >= total]
    if bad:
        raise ValueError(f"页码超出范围（共{total}页）：{bad}")
    return pages


def pdf_info(path: str | Path) -> dict:
    path = Path(path)
    if HAS_PYPDF:
        reader = PdfReader(str(path))
        return {"file": str(path), "pages": len(reader.pages), "backend": "pypdf"}
    doc = _FallbackPdf(path.read_bytes())
    return {"file": str(path), "pages": len(doc.pages), "backend": "stdlib-fallback"}


def merge_pdfs(inputs: list[str | Path], output: str | Path) -> dict:
    if not inputs:
        raise ValueError("至少需要一个输入PDF")
    output = Path(output)
    total = 0
    if HAS_PYPDF:
        writer = PdfWriter()
        for item in inputs:
            reader = PdfReader(str(item))
            for page in reader.pages:
                writer.add_page(page)
                total += 1
        with open(output, "wb") as fh:
            writer.write(fh)
    else:
        sources: list[tuple[_FallbackPdf, int]] = []
        for item in inputs:
            doc = _FallbackPdf(Path(item).read_bytes())
            sources.extend((doc, p) for p in doc.pages)
            total += len(doc.pages)
        output.write_bytes(_build_pdf(sources))
    return {"output": str(output), "inputs": [str(i) for i in inputs], "pages": total}


def split_pdf(input_path: str | Path, out_dir: str | Path, pages: str | None = None) -> dict:
    input_path = Path(input_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = input_path.stem
    outputs: list[str] = []
    if HAS_PYPDF:
        reader = PdfReader(str(input_path))
        wanted = _parse_pages(pages, len(reader.pages))
        for idx in wanted:
            writer = PdfWriter()
            writer.add_page(reader.pages[idx])
            out = out_dir / f"{stem}-p{idx + 1}.pdf"
            with open(out, "wb") as fh:
                writer.write(fh)
            outputs.append(str(out))
    else:
        doc = _FallbackPdf(input_path.read_bytes())
        wanted = _parse_pages(pages, len(doc.pages))
        for idx in wanted:
            out = out_dir / f"{stem}-p{idx + 1}.pdf"
            out.write_bytes(_build_pdf([(doc, doc.pages[idx])]))
            outputs.append(str(out))
    return {"input": str(input_path), "outputs": outputs, "pages": len(outputs)}


def extract_text(input_path: str | Path, output: str | Path | None = None) -> str:
    input_path = Path(input_path)
    if HAS_PYPDF:
        reader = PdfReader(str(input_path))
        text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    else:
        text = _FallbackPdf(input_path.read_bytes()).extract_text()
    if output:
        Path(output).write_text(text, encoding="utf-8")
    return text


# ---------------------------------------------------------------------------
# 命令行
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="77工作室 PDF工具：合并、拆分、提取文本")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_merge = sub.add_parser("merge", help="合并多个PDF")
    p_merge.add_argument("inputs", nargs="+", help="输入PDF（按顺序合并）")
    p_merge.add_argument("-o", "--output", required=True, help="输出PDF路径")

    p_split = sub.add_parser("split", help="按页拆分PDF")
    p_split.add_argument("input", help="输入PDF")
    p_split.add_argument("-d", "--out-dir", default="split-output", help="输出目录（默认 split-output）")
    p_split.add_argument("--pages", default=None, help="只拆指定页，如 1-3,5（默认全部）")

    p_text = sub.add_parser("extract-text", help="提取PDF文本")
    p_text.add_argument("input", help="输入PDF")
    p_text.add_argument("-o", "--output", default=None, help="输出txt路径（默认打印到屏幕）")

    p_info = sub.add_parser("info", help="查看PDF信息")
    p_info.add_argument("input", help="输入PDF")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "merge":
            result = merge_pdfs(args.inputs, args.output)
            print(f"合并完成：{len(result['inputs'])} 个文件 -> {result['output']}（共 {result['pages']} 页）")
        elif args.cmd == "split":
            result = split_pdf(args.input, args.out_dir, args.pages)
            print(f"拆分完成：共 {result['pages']} 个文件，输出到 {args.out_dir}")
            for out in result["outputs"]:
                print(f"  {out}")
        elif args.cmd == "extract-text":
            text = extract_text(args.input, args.output)
            if args.output:
                print(f"文本已提取到 {args.output}（{len(text)} 字符）")
            else:
                print(text)
        elif args.cmd == "info":
            info = pdf_info(args.input)
            print(f"文件：{info['file']}\n页数：{info['pages']}\n引擎：{info['backend']}")
    except (ValueError, FileNotFoundError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
