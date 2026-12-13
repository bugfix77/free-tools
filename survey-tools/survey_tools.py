#!/usr/bin/env python3
"""问卷小工具：问卷数据统计（选项分布/评分均值）、开放题词频、统计报告生成。纯标准库。

用法示例：
  python survey_tools.py report 问卷结果.csv
  python survey_tools.py report 问卷结果.csv -o 报告.md --score 满意度 --open 建议
  python survey_tools.py words 问卷结果.csv --col 建议 --top 20

输入 CSV：一行一份答卷，一列一道题，首行为题目标题。
列类型自动识别：数值评分题（数值且取值集中）算均值分布；
选择题（短文本、选项有限）算选项占比（多选按 ; 分隔逐项计数）；
开放题（长文本）做词频统计。也可用 --score/--choice/--open 显式指定。
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

STOPWORDS = {
    "的", "了", "是", "我", "你", "他", "她", "我们", "你们", "他们", "和", "与", "或",
    "在", "有", "没有", "不", "也", "都", "就", "还", "很", "非常", "比较", "一下",
    "一个", "这个", "那个", "可以", "希望", "觉得", "感觉", "真的", "太", "更", "最",
    "the", "a", "an", "and", "or", "to", "of", "is", "it", "i", "we", "you", "very",
    "really", "please", "thanks", "thank",
}
MULTI_SEPS = [";", "；"]


def _num(v):
    try:
        return float(str(v).strip().replace(",", ""))
    except (ValueError, AttributeError):
        return None


def load_survey(path):
    """读问卷 CSV，返回 (列名列表, 行字典列表)。空行跳过，缺列补空。"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV 没有表头（首行应为题目标题）")
        cols = [c.strip() for c in reader.fieldnames if c and c.strip()]
        rows = []
        for raw in reader:
            row = {c: (raw.get(c) or "").strip() for c in cols}
            if any(row.values()):
                rows.append(row)
    if not rows:
        raise ValueError("CSV 没有答卷数据行")
    return cols, rows


def classify_column(values):
    """按非空值特征判断列类型：score / choice / open。"""
    vals = [v for v in values if v]
    if not vals:
        return "open"
    nums = [_num(v) for v in vals]
    numeric_ratio = sum(1 for n in nums if n is not None) / len(vals)
    distinct = set(vals)
    if numeric_ratio >= 0.8:
        nums_ok = [n for n in nums if n is not None]
        # 评分题：数值集中在小范围（0-10 或 1-5 等），不同取值不多
        if len(set(nums_ok)) <= 11 and max(nums_ok) - min(nums_ok) <= 10:
            return "score"
        return "choice"
    avg_len = sum(len(v) for v in vals) / len(vals)
    distinct_ratio = len(distinct) / len(vals)
    # 带句子标点的多半是开放作答（选项文本很少带逗号句号）
    punct_ratio = sum(1 for v in vals if any(ch in v for ch in "，。！？、")) / len(vals)
    if punct_ratio >= 0.5:
        return "open"
    # 选择题：选项有限且答案会重复；开放题：几乎一人一答、文本偏长
    if len(distinct) <= 20 and avg_len <= 30 and distinct_ratio < 0.8:
        return "choice"
    if avg_len <= 12 and len(distinct) <= 20:
        return "choice"
    return "open"


def classify_columns(cols, rows, score_cols=(), choice_cols=(), open_cols=()):
    kinds = {}
    for c in cols:
        if c in score_cols:
            kinds[c] = "score"
        elif c in choice_cols:
            kinds[c] = "choice"
        elif c in open_cols:
            kinds[c] = "open"
        else:
            kinds[c] = classify_column([r[c] for r in rows])
    unknown = (set(score_cols) | set(choice_cols) | set(open_cols)) - set(cols)
    if unknown:
        raise ValueError(f"指定列不存在：{sorted(unknown)}；可用列：{cols}")
    return kinds


def _split_multi(value):
    parts = [value]
    for sep in MULTI_SEPS:
        parts = [p for chunk in parts for p in chunk.split(sep)]
    return [p.strip() for p in parts if p.strip()]


def choice_distribution(values):
    """选项分布：返回 [(选项, 票数, 占比%)...] 按票数降序；多选逐项计数，分母为作答人数。"""
    counter = Counter()
    answered = 0
    for v in values:
        if not v:
            continue
        answered += 1
        for opt in _split_multi(v):
            counter[opt] += 1
    if answered == 0:
        return [], 0
    dist = [(opt, n, round(n / answered * 100, 1))
            for opt, n in counter.most_common()]
    return dist, answered


def score_stats(values):
    """评分统计：均值/中位数/最小/最大/分布。非数值与空值计入跳过数。"""
    nums = []
    skipped = 0
    for v in values:
        if not v:
            skipped += 1
            continue
        n = _num(v)
        if n is None:
            skipped += 1
        else:
            nums.append(n)
    if not nums:
        return None
    nums_sorted = sorted(nums)
    mid = len(nums_sorted) // 2
    if len(nums_sorted) % 2:
        median = nums_sorted[mid]
    else:
        median = (nums_sorted[mid - 1] + nums_sorted[mid]) / 2
    dist = Counter(nums)
    return {
        "count": len(nums), "skipped": skipped,
        "mean": round(sum(nums) / len(nums), 2),
        "median": median, "min": min(nums), "max": max(nums),
        "dist": [(k, dist[k], round(dist[k] / len(nums) * 100, 1))
                 for k in sorted(dist)],
    }


def _tokens(text):
    """分词：中文按二元组（无分词库的降级做法）、英文/数字按词；过滤停用词。"""
    tokens = []
    for run in re.findall(r"[一-鿿]+", text):
        if len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    for w in re.findall(r"[A-Za-z][A-Za-z0-9']*", text):
        tokens.append(w.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1 or
            (len(t) == 1 and "一" <= t <= "鿿" and t not in STOPWORDS)]


def word_frequency(values, top=20):
    """开放题词频：返回 [(词, 次数)...]。中文用二元组近似分词，README 如实说明。"""
    counter = Counter()
    for v in values:
        if v:
            counter.update(_tokens(v))
    return counter.most_common(top)


def build_report(cols, rows, kinds, top=15):
    lines = ["# 问卷统计报告", "",
             f"- 答卷数：{len(rows)}",
             f"- 题目数：{len(cols)}", ""]
    for c in cols:
        kind = kinds[c]
        vals = [r[c] for r in rows]
        answered = sum(1 for v in vals if v)
        lines.append(f"## {c}")
        lines.append("")
        if kind == "score":
            st = score_stats(vals)
            lines.append(f"类型：评分题 · 作答 {answered} · 均值 **{st['mean']}** · "
                         f"中位数 {st['median']} · 范围 {st['min']}–{st['max']}"
                         + (f" · 跳过非数值 {st['skipped']}" if st["skipped"] else ""))
            lines.append("")
            lines.append("| 分值 | 票数 | 占比 |")
            lines.append("|---|---|---|")
            for k, n, pct in st["dist"]:
                lines.append(f"| {k:g} | {n} | {pct}% |")
        elif kind == "choice":
            dist, answered_n = choice_distribution(vals)
            lines.append(f"类型：选择题 · 作答 {answered_n}（多选按项计数，占比可超 100%）")
            lines.append("")
            lines.append("| 选项 | 票数 | 占比 |")
            lines.append("|---|---|---|")
            for opt, n, pct in dist:
                lines.append(f"| {opt} | {n} | {pct}% |")
        else:
            freq = word_frequency(vals, top=top)
            lines.append(f"类型：开放题 · 作答 {answered} · 高频词 Top{top}（中文按二元组近似分词）")
            lines.append("")
            if freq:
                lines.append("| 词 | 次数 |")
                lines.append("|---|---|")
                for w, n in freq:
                    lines.append(f"| {w} | {n} |")
            else:
                lines.append("（无有效文本）")
            samples = [v for v in vals if v][:3]
            if samples:
                lines.append("")
                lines.append("示例原话：")
                for s in samples:
                    lines.append(f"- {s}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _split_cols_arg(s):
    return [x.strip() for x in (s or "").split(",") if x.strip()]


def cmd_report(args):
    cols, rows = load_survey(args.input)
    kinds = classify_columns(cols, rows, _split_cols_arg(args.score),
                             _split_cols_arg(args.choice), _split_cols_arg(args.open))
    report = build_report(cols, rows, kinds, top=args.top)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"报告已写入 {args.output}")
    print(report)
    return 0


def cmd_words(args):
    cols, rows = load_survey(args.input)
    if args.col not in cols:
        print(f"列不存在：{args.col}；可用列：{cols}", file=sys.stderr)
        return 2
    freq = word_frequency([r[args.col] for r in rows], top=args.top)
    if not freq:
        print("该列没有有效文本")
        return 1
    for w, n in freq:
        print(f"{w}\t{n}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="问卷小工具：统计选项分布/评分均值/开放题词频，生成报告")
    sub = p.add_subparsers(dest="cmd", required=True)

    pr = sub.add_parser("report", help="生成问卷统计报告（Markdown）")
    pr.add_argument("input", help="问卷结果 CSV（一行一份答卷）")
    pr.add_argument("-o", "--output", help="报告写入文件（同时打印）")
    pr.add_argument("--score", help="显式指定评分题列，逗号分隔")
    pr.add_argument("--choice", help="显式指定选择题列，逗号分隔")
    pr.add_argument("--open", help="显式指定开放题列，逗号分隔")
    pr.add_argument("--top", type=int, default=15, help="开放题词频取前 N（默认 15）")
    pr.set_defaults(func=cmd_report)

    pw = sub.add_parser("words", help="单列开放题词频")
    pw.add_argument("input")
    pw.add_argument("--col", required=True, help="列名")
    pw.add_argument("--top", type=int, default=20)
    pw.set_defaults(func=cmd_words)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
