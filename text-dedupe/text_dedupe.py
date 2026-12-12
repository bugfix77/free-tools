#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文本去重与清洗工具（77工作室免费工具，纯标准库）。

功能：
- 行级去重（保序，保留第一次出现）
- 相似行合并（编辑距离/相似度阈值，可选）
- 空行清理、首尾空格、特殊字符清洗（可选）
- 输出去重后文本 + 统计报告（删了多少、合并了哪些）

用法示例：
    python text_dedupe.py 名单.txt
    python text_dedupe.py 名单.txt --similar 0.9 --strip-special -o cleaned.txt
"""

import argparse
import difflib
import re
import sys

_SPECIAL_RE = re.compile(r"[^\w\s\u4e00-\u9fff，。、；：？！·…—「」『』（）《》〈〉“”‘’.,;:?!()\[\]{}\-/@#%*+=<>|~`$^&'\"]")


def clean_line(line, strip_special=False, collapse_spaces=True):
    line = line.strip()
    if strip_special:
        line = _SPECIAL_RE.sub("", line)
    if collapse_spaces:
        line = re.sub(r"\s+", " ", line)
    return line


def dedupe_lines(lines, similar_threshold=None, strip_special=False,
                 drop_empty=True, case_sensitive=True):
    """行级去重。返回 (保留行列表, 统计 dict)。

    similar_threshold: 0-1 相似度阈值，达到即视为重复合并（None=只做精确去重）。
    相似合并保留先出现的行，统计里记录被合并的行。
    """
    kept = []
    kept_keys = []
    seen = {}
    stats = {"total": 0, "kept": 0, "exact_dupes": 0, "similar_merged": 0,
             "empty_dropped": 0, "merged_pairs": []}
    for raw in lines:
        stats["total"] += 1
        line = clean_line(raw, strip_special=strip_special)
        if not line:
            if drop_empty:
                stats["empty_dropped"] += 1
                continue
            kept.append(line)
            continue
        key = line if case_sensitive else line.lower()
        if key in seen:
            stats["exact_dupes"] += 1
            continue
        if similar_threshold is not None:
            merged_into = None
            for idx, kept_key in enumerate(kept_keys):
                ratio = difflib.SequenceMatcher(None, key, kept_key).ratio()
                if ratio >= similar_threshold:
                    merged_into = kept[idx]
                    break
            if merged_into is not None:
                stats["similar_merged"] += 1
                stats["merged_pairs"].append((line, merged_into))
                seen[key] = merged_into
                continue
        seen[key] = line
        kept.append(line)
        kept_keys.append(key)
    stats["kept"] = len(kept)
    return kept, stats


def build_report(stats, source_name=""):
    lines = [f"# 文本去重报告{('：' + source_name) if source_name else ''}", ""]
    lines.append(f"- 总行数：{stats['total']}")
    lines.append(f"- 保留行数：{stats['kept']}")
    lines.append(f"- 精确重复删除：{stats['exact_dupes']}")
    lines.append(f"- 相似合并：{stats['similar_merged']}")
    lines.append(f"- 空行删除：{stats['empty_dropped']}")
    removed = stats["total"] - stats["kept"]
    pct = (removed / stats["total"] * 100) if stats["total"] else 0
    lines.append(f"- 共减少：{removed} 行（{pct:.1f}%）")
    if stats["merged_pairs"]:
        lines.append("")
        lines.append("## 相似合并明细（被合并行 → 保留行）")
        for src, dst in stats["merged_pairs"][:50]:
            lines.append(f"- 「{src}」→「{dst}」")
        if len(stats["merged_pairs"]) > 50:
            lines.append(f"- ……另有 {len(stats['merged_pairs']) - 50} 条未列出")
    return "\n".join(lines) + "\n"


def process_file(input_path, output_path=None, report_path=None, **kwargs):
    with open(input_path, encoding="utf-8-sig", errors="replace") as f:
        lines = f.read().splitlines()
    kept, stats = dedupe_lines(lines, **kwargs)
    if output_path is None:
        base = input_path.rsplit(".", 1)
        output_path = (base[0] + "_deduped." + base[1]) if len(base) == 2 else input_path + "_deduped"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(kept) + ("\n" if kept else ""))
    report = build_report(stats, input_path)
    if report_path:
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report)
    return output_path, stats, report


def main(argv=None):
    parser = argparse.ArgumentParser(description="文本去重与清洗（77工作室）")
    parser.add_argument("input", help="输入文本文件")
    parser.add_argument("-o", "--output", help="输出文件（默认 原名_deduped）")
    parser.add_argument("--similar", type=float, default=None,
                        help="相似合并阈值 0-1，如 0.9（默认只做精确去重）")
    parser.add_argument("--strip-special", action="store_true", help="清除特殊字符")
    parser.add_argument("--keep-empty", action="store_true", help="保留空行")
    parser.add_argument("--ignore-case", action="store_true", help="去重时忽略大小写")
    parser.add_argument("--report", help="统计报告输出路径（.md）")
    args = parser.parse_args(argv)
    if args.similar is not None and not (0 < args.similar <= 1):
        parser.error("--similar 必须在 0-1 之间")
    try:
        output_path, stats, report = process_file(
            args.input, args.output, args.report,
            similar_threshold=args.similar,
            strip_special=args.strip_special,
            drop_empty=not args.keep_empty,
            case_sensitive=not args.ignore_case)
    except FileNotFoundError:
        print(f"错误：找不到文件 {args.input}", file=sys.stderr)
        return 1
    print(report)
    print(f"去重结果已写入 {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
