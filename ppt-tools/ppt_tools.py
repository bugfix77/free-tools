#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ppt_tools.py — PPT 工具（77工作室免费工具）

提取 PPT 文字大纲、批量替换文本、幻灯片清单。
优先用 python-pptx（pip install python-pptx）；未安装时自动降级为
标准库 XML 解析（.pptx 本质是 zip 包，直接解析幻灯片 XML）。

用法：
    python ppt_tools.py outline 汇报.pptx            # 提取文字大纲（Markdown）
    python ppt_tools.py list 汇报.pptx               # 幻灯片清单
    python ppt_tools.py replace 汇报.pptx 旧词=新词 -o 新汇报.pptx

降级引擎说明：大纲/清单效果与 python-pptx 一致；替换按文本节点进行，
跨格式拆分的词（如一半加粗）可能替换不完整，会如实统计替换次数。
"""

import argparse
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _slide_order(zf):
    """按 presentation.xml 的 sldIdLst 顺序返回幻灯片路径列表。"""
    try:
        pres = ET.fromstring(zf.read("ppt/presentation.xml"))
        rels = ET.fromstring(zf.read("ppt/_rels/presentation.xml.rels"))
    except KeyError:
        # 兜底：按文件名数字排序
        names = [n for n in zf.namelist()
                 if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        return sorted(names, key=lambda n: int(re.search(r"(\d+)", n).group(1)))
    relmap = {}
    for rel in rels.findall(f"{{{REL_NS}}}Relationship"):
        target = rel.get("Target", "")
        if not target.startswith("ppt/"):
            target = "ppt/" + target.lstrip("/")
        relmap[rel.get("Id")] = target
    order = []
    for sld in pres.iter(f"{{{NS['p']}}}sldId"):
        rid = sld.get(f"{{{NS['r']}}}id")
        if rid in relmap:
            order.append(relmap[rid])
    return order


def _slide_texts_xml(zf, slide_path):
    """解析一页幻灯片：返回 (标题, [段落文本...], 备注文本)。"""
    root = ET.fromstring(zf.read(slide_path))
    title = ""
    paragraphs = []
    for sp in root.iter(f"{{{NS['p']}}}sp"):
        ph = sp.find(f".//{{{NS['p']}}}ph")
        ph_type = ph.get("type", "") if ph is not None else ""
        for para in sp.iter(f"{{{NS['a']}}}p"):
            text = "".join(t.text or "" for t in para.iter(f"{{{NS['a']}}}t"))
            text = text.strip()
            if not text:
                continue
            if ph_type in ("title", "ctrTitle") and not title:
                title = text
            else:
                paragraphs.append(text)
    if not title and paragraphs:
        title = paragraphs.pop(0)
    # 备注
    notes = ""
    rels_path = slide_path.replace("ppt/slides/", "ppt/slides/_rels/") + ".rels"
    if rels_path in zf.namelist():
        rels = ET.fromstring(zf.read(rels_path))
        for rel in rels.findall(f"{{{REL_NS}}}Relationship"):
            if rel.get("Type", "").endswith("/notesSlide"):
                target = rel.get("Target", "")
                notes_path = "ppt/" + target.replace("../", "").lstrip("/")
                if notes_path in zf.namelist():
                    nroot = ET.fromstring(zf.read(notes_path))
                    notes = " ".join(
                        (t.text or "") for t in nroot.iter(f"{{{NS['a']}}}t")
                    ).strip()
    return title, paragraphs, notes


def read_slides_xml(path):
    with zipfile.ZipFile(path) as zf:
        slides = []
        for i, spath in enumerate(_slide_order(zf), 1):
            title, paras, notes = _slide_texts_xml(zf, spath)
            slides.append({"page": i, "title": title,
                           "paragraphs": paras, "notes": notes})
        return slides


def read_slides_pptx(path):
    from pptx import Presentation
    prs = Presentation(str(path))
    slides = []
    for i, slide in enumerate(prs.slides, 1):
        title = ""
        paras = []
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            is_title = shape == slide.shapes.title
            for para in shape.text_frame.paragraphs:
                text = "".join(run.text for run in para.runs).strip()
                if not text:
                    continue
                if is_title and not title:
                    title = text
                else:
                    paras.append(text)
        if not title and paras:
            title = paras.pop(0)
        notes = ""
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
        slides.append({"page": i, "title": title,
                       "paragraphs": paras, "notes": notes})
    return slides


def read_slides(path):
    """优先 python-pptx，未安装降级 XML。返回 (slides, engine_name)。"""
    try:
        return read_slides_pptx(path), "python-pptx"
    except ImportError:
        return read_slides_xml(path), "xml（降级）"


def cmd_outline(args):
    slides, engine = read_slides(args.file)
    lines = [f"# {Path(args.file).stem} — 文字大纲", "",
             f"共 {len(slides)} 页（引擎：{engine}）", ""]
    for s in slides:
        lines.append(f"## 第{s['page']}页 {s['title'] or '（无标题）'}")
        for p in s["paragraphs"]:
            lines.append(f"- {p}")
        if s["notes"]:
            lines.append(f"> 备注：{s['notes']}")
        lines.append("")
    text = "\n".join(lines)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"大纲已写入 {args.output}（{len(slides)} 页）")
    else:
        print(text)
    return 0


def cmd_list(args):
    slides, engine = read_slides(args.file)
    print(f"{Path(args.file).name}：共 {len(slides)} 页（引擎：{engine}）")
    print(f"{'页':<4}{'标题':<30}{'段落':<6}{'字符':<6}备注")
    for s in slides:
        chars = len(s["title"]) + sum(len(p) for p in s["paragraphs"])
        title = s["title"][:28] or "（无标题）"
        print(f"{s['page']:<4}{title:<30}{len(s['paragraphs']):<6}{chars:<6}"
              f"{'有' if s['notes'] else '—'}")
    return 0


def replace_xml(path, pairs, output):
    count = 0
    with zipfile.ZipFile(path) as zin:
        slide_paths = set(_slide_order(zin))
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename in slide_paths:
                    root = ET.fromstring(data)
                    for t in root.iter(f"{{{NS['a']}}}t"):
                        if t.text:
                            new = t.text
                            for old, new_text in pairs:
                                if old in new:
                                    count += new.count(old)
                                    new = new.replace(old, new_text)
                            t.text = new
                    data = ET.tostring(root, encoding="UTF-8",
                                       xml_declaration=True)
                zout.writestr(item, data)
    return count


def replace_pptx(path, pairs, output):
    from pptx import Presentation
    prs = Presentation(str(path))
    count = 0
    for slide in prs.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            for para in shape.text_frame.paragraphs:
                for run in para.runs:
                    for old, new_text in pairs:
                        if old in run.text:
                            count += run.text.count(old)
                            run.text = run.text.replace(old, new_text)
    prs.save(str(output))
    return count


def cmd_replace(args):
    pairs = []
    for item in args.pairs:
        if "=" not in item:
            print(f"替换对格式应为 旧=新：{item}", file=sys.stderr)
            return 1
        old, new = item.split("=", 1)
        pairs.append((old, new))
    output = args.output or str(Path(args.file).with_name(
        Path(args.file).stem + "_替换后.pptx"))
    try:
        count = replace_pptx(args.file, pairs, output)
        engine = "python-pptx"
    except ImportError:
        count = replace_xml(args.file, pairs, output)
        engine = "xml（降级）"
    print(f"替换完成：共 {count} 处（引擎：{engine}）→ {output}")
    if count == 0:
        print("提示：0 处命中，可能词被拆在不同格式节点里，"
              "装 python-pptx 后重试效果更完整。")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="PPT 工具：大纲/清单/批量替换")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("outline", help="提取文字大纲（Markdown）")
    p.add_argument("file")
    p.add_argument("-o", "--output", help="输出 md 路径（不填直接打印）")
    p.set_defaults(func=cmd_outline)

    p = sub.add_parser("list", help="幻灯片清单")
    p.add_argument("file")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("replace", help="批量替换文本（旧=新，可多个）")
    p.add_argument("file")
    p.add_argument("pairs", nargs="+")
    p.add_argument("-o", "--output", help="输出 pptx 路径")
    p.set_defaults(func=cmd_replace)

    args = parser.parse_args(argv)
    if not Path(args.file).exists():
        print(f"文件不存在：{args.file}", file=sys.stderr)
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
