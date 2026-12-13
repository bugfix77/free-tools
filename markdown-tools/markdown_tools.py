#!/usr/bin/env python3
"""Markdown 工具：转 HTML、目录生成（TOC）、本地链接检查、字数统计。纯标准库。

用法示例：
  python markdown_tools.py to-html 文章.md -o 文章.html
  python markdown_tools.py toc 文章.md
  python markdown_tools.py check-links 文章.md
  python markdown_tools.py count 文章.md
"""
import argparse
import html
import re
import sys
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LINK_RE = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"^```(\w*)\s*$")


def slugify(text, seen):
    """GitHub 风格锚点：小写、空格转连字符、去掉标点；重名加 -1、-2。"""
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s, flags=re.UNICODE)
    s = s.replace(" ", "-")
    base = s
    i = 1
    while s in seen:
        s = f"{base}-{i}"
        i += 1
    seen.add(s)
    return s


def iter_lines_outside_fence(text):
    """逐行产出 (行号, 行, 是否在代码块内)。"""
    in_fence = False
    for no, line in enumerate(text.splitlines(), 1):
        if FENCE_RE.match(line):
            yield no, line, True
            in_fence = not in_fence
            continue
        yield no, line, in_fence


def extract_headings(text):
    headings = []
    seen = set()
    for no, line, in_fence in iter_lines_outside_fence(text):
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            title = re.sub(r"[*_`]", "", m.group(2)).strip()
            headings.append({"line": no, "level": level, "title": title,
                             "slug": slugify(title, seen)})
    return headings


def build_toc(text, max_level=3):
    headings = [h for h in extract_headings(text) if h["level"] <= max_level]
    if not headings:
        return "（没有标题，无法生成目录）"
    min_level = min(h["level"] for h in headings)
    lines = []
    for h in headings:
        indent = "  " * (h["level"] - min_level)
        lines.append(f"{indent}- [{h['title']}](#{h['slug']})")
    return "\n".join(lines)


def inline_md(s):
    """行内格式：图片、链接、粗体、斜体、行内代码（代码内容不转义格式）。"""
    parts = re.split(r"(`[^`]+`)", s)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) >= 2:
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
            continue
        part = html.escape(part)
        part = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)",
                      r'<img src="\2" alt="\1">', part)
        part = re.sub(r"\[([^\]]+)\]\(([^)]+)\)",
                      r'<a href="\2">\1</a>', part)
        part = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", part)
        part = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", part)
        out.append(part)
    return "".join(out)


def _is_table_sep(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", c) for c in cells)


def _table_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def md_to_html(text, title=None):
    """Markdown 子集转 HTML：标题/段落/列表/引用/代码块/表格/分隔线/行内格式。"""
    lines = text.splitlines()
    seen = set()
    body = []
    i = 0
    n = len(lines)
    doc_title = title
    while i < n:
        line = lines[i]
        fence = FENCE_RE.match(line)
        if fence:
            lang = fence.group(1)
            code = []
            i += 1
            while i < n and not FENCE_RE.match(lines[i]):
                code.append(lines[i])
                i += 1
            i += 1  # 跳过结束围栏
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            body.append(f"<pre><code{cls}>{html.escape(chr(10).join(code))}\n</code></pre>")
            continue
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            raw = m.group(2)
            plain = re.sub(r"[*_`]", "", raw).strip()
            if doc_title is None and level == 1:
                doc_title = plain
            slug = slugify(plain, seen)
            body.append(f'<h{level} id="{slug}">{inline_md(raw)}</h{level}>')
            i += 1
            continue
        if re.fullmatch(r"\s*(-{3,}|\*{3,}|_{3,})\s*", line):
            body.append("<hr>")
            i += 1
            continue
        if "|" in line and i + 1 < n and _is_table_sep(lines[i + 1]):
            head = _table_row(line)
            i += 2
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                rows.append(_table_row(lines[i]))
                i += 1
            thead = "".join(f"<th>{inline_md(c)}</th>" for c in head)
            trs = []
            for r in rows:
                r = (r + [""] * len(head))[:len(head)]
                trs.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r) + "</tr>")
            body.append(f"<table><thead><tr>{thead}</tr></thead>"
                        f"<tbody>{''.join(trs)}</tbody></table>")
            continue
        if re.match(r"^\s*[-*+]\s+", line):
            items = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]))
                i += 1
            body.append("<ul>" + "".join(f"<li>{inline_md(x)}</li>" for x in items) + "</ul>")
            continue
        if re.match(r"^\s*\d+[.)]\s+", line):
            items = []
            while i < n and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+[.)]\s+", "", lines[i]))
                i += 1
            body.append("<ol>" + "".join(f"<li>{inline_md(x)}</li>" for x in items) + "</ol>")
            continue
        if line.lstrip().startswith(">"):
            quote = []
            while i < n and lines[i].lstrip().startswith(">"):
                quote.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            body.append(f"<blockquote>{inline_md(' '.join(quote))}</blockquote>")
            continue
        if not line.strip():
            i += 1
            continue
        para = [line.strip()]
        i += 1
        while i < n and lines[i].strip() and not HEADING_RE.match(lines[i]) \
                and not FENCE_RE.match(lines[i]) \
                and not re.match(r"^\s*[-*+]\s+", lines[i]) \
                and not re.match(r"^\s*\d+[.)]\s+", lines[i]) \
                and not lines[i].lstrip().startswith(">"):
            para.append(lines[i].strip())
            i += 1
        body.append(f"<p>{inline_md(' '.join(para))}</p>")
    if doc_title is None:
        doc_title = "文档"
    return ("<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
            f"<title>{html.escape(doc_title)}</title>\n</head>\n<body>\n"
            + "\n".join(body) + "\n</body>\n</html>\n")


def check_links(text, base_dir):
    """检查本地链接：相对文件是否存在、锚点是否对得上标题。返回问题清单。"""
    base = Path(base_dir)
    own_slugs = {h["slug"] for h in extract_headings(text)}
    problems = []
    checked = 0
    slug_cache = {}
    for no, line, in_fence in iter_lines_outside_fence(text):
        if in_fence:
            continue
        for m in LINK_RE.finditer(line):
            target = m.group(3).strip()
            if re.match(r"^(https?|mailto|tel|ftp):", target) or target.startswith("//"):
                continue
            checked += 1
            path_part, _, anchor = target.partition("#")
            if not path_part:
                if anchor and anchor not in own_slugs:
                    problems.append({"line": no, "target": target,
                                     "reason": "本文件内没有这个锚点标题"})
                continue
            target_path = (base / path_part).resolve() if not Path(path_part).is_absolute() \
                else Path(path_part)
            if not target_path.exists():
                problems.append({"line": no, "target": target,
                                 "reason": "本地文件不存在"})
                continue
            if anchor and target_path.suffix.lower() in (".md", ".markdown"):
                key = str(target_path)
                if key not in slug_cache:
                    try:
                        t = target_path.read_text(encoding="utf-8", errors="replace")
                        slug_cache[key] = {h["slug"] for h in extract_headings(t)}
                    except OSError:
                        slug_cache[key] = set()
                if anchor not in slug_cache[key]:
                    problems.append({"line": no, "target": target,
                                     "reason": "目标文件里没有这个锚点标题"})
    return checked, problems


def count_stats(text):
    total_chars = len(text)
    no_space = len(re.sub(r"\s", "", text))
    chinese = len(re.findall(r"[一-鿿]", text))
    english_words = len(re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text))
    lines = text.splitlines()
    headings = extract_headings(text)
    links = 0
    images = 0
    code_blocks = 0
    paragraphs = 0
    prev_blank = True
    for _no, line, in_fence in iter_lines_outside_fence(text):
        if FENCE_RE.match(line):
            if not in_fence or True:
                pass
        if in_fence:
            continue
        for m in LINK_RE.finditer(line):
            if m.group(1) == "!":
                images += 1
            else:
                links += 1
        if line.strip():
            if prev_blank and not HEADING_RE.match(line):
                paragraphs += 1
            prev_blank = False
        else:
            prev_blank = True
    code_blocks = sum(1 for ln in lines if FENCE_RE.match(ln)) // 2
    minutes = chinese / 400 + english_words / 200
    return {
        "total_chars": total_chars, "no_space_chars": no_space,
        "chinese_chars": chinese, "english_words": english_words,
        "lines": len(lines), "paragraphs": paragraphs,
        "headings": len(headings), "links": links, "images": images,
        "code_blocks": code_blocks,
        "reading_minutes": round(minutes, 1),
    }


def _read(path):
    return Path(path).read_text(encoding="utf-8", errors="replace")


def cmd_to_html(args):
    text = _read(args.file)
    out = args.output or str(Path(args.file).with_suffix(".html"))
    Path(out).write_text(md_to_html(text, args.title), encoding="utf-8")
    print(f"已生成 {out}")
    return 0


def cmd_toc(args):
    toc = build_toc(_read(args.file), args.max_level)
    print(toc)
    if args.output:
        Path(args.output).write_text(toc + "\n", encoding="utf-8")
        print(f"目录已写入 {args.output}", file=sys.stderr)
    return 0


def cmd_check_links(args):
    path = Path(args.file)
    checked, problems = check_links(_read(path), path.parent)
    print(f"共检查本地链接 {checked} 条")
    if not problems:
        print("全部有效 ✓")
        return 0
    for p in problems:
        print(f"第 {p['line']} 行: [{p['target']}] — {p['reason']}")
    print(f"发现 {len(problems)} 条坏链接")
    return 1


def cmd_count(args):
    s = count_stats(_read(args.file))
    print(f"总字符 {s['total_chars']}（去空白 {s['no_space_chars']}）")
    print(f"中文 {s['chinese_chars']} 字 / 英文 {s['english_words']} 词")
    print(f"行数 {s['lines']} / 段落 {s['paragraphs']} / 标题 {s['headings']}")
    print(f"链接 {s['links']} / 图片 {s['images']} / 代码块 {s['code_blocks']}")
    print(f"预计阅读 {s['reading_minutes']} 分钟（中文400字/分、英文200词/分估算）")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Markdown 工具：转HTML/目录/链接检查/字数统计")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("to-html", help="Markdown 转 HTML")
    a.add_argument("file")
    a.add_argument("-o", "--output")
    a.add_argument("--title")
    a.set_defaults(func=cmd_to_html)
    a = sub.add_parser("toc", help="生成目录（TOC）")
    a.add_argument("file")
    a.add_argument("--max-level", type=int, default=3)
    a.add_argument("-o", "--output")
    a.set_defaults(func=cmd_toc)
    a = sub.add_parser("check-links", help="检查本地链接与锚点")
    a.add_argument("file")
    a.set_defaults(func=cmd_check_links)
    a = sub.add_parser("count", help="字数统计")
    a.add_argument("file")
    a.set_defaults(func=cmd_count)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as e:
        print(f"文件不存在：{e.filename}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
