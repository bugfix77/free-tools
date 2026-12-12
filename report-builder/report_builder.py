#!/usr/bin/env python3
"""报告生成器：CSV 一键生成 Markdown/HTML 报告（77工作室免费工具）。

用法示例：
    python report_builder.py 销售数据.csv
    python report_builder.py 销售数据.csv --group 商品 --metric 金额 --date 日期
    python report_builder.py 销售数据.csv --format html -o 周报.html
    python report_builder.py 销售数据.csv --template 我的模板.md --title 本周销售报告

报告内容：
- 汇总统计：行数、数值列的合计/平均/最大/最小
- Top 排行：按分类列分组，对指标列求和排序（默认 Top 10）
- 趋势：按日期列按日（或按周）汇总指标，附环比变化
列识别：数值列、分类列、日期列都可自动识别，也可用参数指定。
模板可配：模板文件里用 {title} {summary} {top} {trend} {generated_at} 占位。
纯标准库，纯本地运行，不上传任何数据。
"""
import argparse
import csv
import html
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime

DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M",
                "%Y年%m月%d日", "%m/%d/%Y", "%d/%m/%Y")


def read_csv(path, encoding="utf-8-sig"):
    with open(path, newline="", encoding=encoding) as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if any((v or "").strip() for v in r.values())]
        fields = reader.fieldnames or []
    return fields, rows


def to_number(text):
    """把 '¥1,200.50' / '12%' / '-3' 解析成 float，失败返回 None。"""
    if text is None:
        return None
    s = str(text).strip().replace(",", "").replace("，", "")
    s = s.replace("¥", "").replace("￥", "").replace("$", "")
    pct = s.endswith("%")
    if pct:
        s = s[:-1]
    try:
        v = float(s)
    except ValueError:
        return None
    return v / 100 if pct else v


def parse_date(text):
    if text is None:
        return None
    s = str(text).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def detect_columns(fields, rows):
    """自动识别数值列、日期列、分类列。返回 (numeric, date_col, group_col)。"""
    numeric, date_col, group_col = [], None, None
    n = len(rows) or 1
    for col in fields:
        vals = [r.get(col, "") for r in rows]
        non_empty = [v for v in vals if str(v).strip()]
        if not non_empty:
            continue
        num_ok = sum(1 for v in non_empty if to_number(v) is not None)
        date_ok = sum(1 for v in non_empty if parse_date(v) is not None)
        if date_ok / len(non_empty) >= 0.8 and date_col is None:
            date_col = col
        elif num_ok / len(non_empty) >= 0.8:
            numeric.append(col)
        elif group_col is None and len(set(non_empty)) <= max(20, n // 2):
            group_col = col
    return numeric, date_col, group_col


def summarize(rows, numeric_cols):
    """每数值列：个数/合计/平均/最大/最小。"""
    out = {}
    for col in numeric_cols:
        vals = [to_number(r.get(col)) for r in rows]
        vals = [v for v in vals if v is not None]
        if vals:
            out[col] = {
                "个数": len(vals), "合计": sum(vals),
                "平均": sum(vals) / len(vals), "最大": max(vals), "最小": min(vals),
            }
    return out


def top_ranking(rows, group_col, metric_col, top_n=10):
    """按分类列对指标求和，降序取 Top N。返回 [(分类, 合计, 占比)]。"""
    sums = defaultdict(float)
    counts = Counter()
    for r in rows:
        key = str(r.get(group_col, "")).strip() or "(空)"
        v = to_number(r.get(metric_col)) if metric_col else None
        sums[key] += v if v is not None else 0.0
        counts[key] += 1
    total = sum(sums.values())
    ranked = sorted(sums.items(), key=lambda kv: -kv[1])[:top_n]
    return [(k, v, (v / total if total else 0.0), counts[k]) for k, v in ranked]


def trend_series(rows, date_col, metric_col, by="day"):
    """按日/周汇总指标。返回 [(日期标签, 合计, 环比%)]。"""
    buckets = defaultdict(float)
    for r in rows:
        d = parse_date(r.get(date_col))
        if d is None:
            continue
        v = to_number(r.get(metric_col)) if metric_col else None
        if by == "week":
            iso = d.isocalendar()
            label = f"{iso[0]}-W{iso[1]:02d}"
        else:
            label = d.strftime("%Y-%m-%d")
        buckets[label] += v if v is not None else 0.0
    series = sorted(buckets.items())
    out = []
    prev = None
    for label, v in series:
        change = None if prev in (None, 0) else (v - prev) / abs(prev) * 100
        out.append((label, v, change))
        prev = v
    return out


def fmt_num(v):
    if v is None:
        return "-"
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}"
    return f"{v:,.2f}"


# ---------- Markdown 渲染 ----------

def md_summary(rows_count, summary):
    lines = [f"- 数据行数：{rows_count} 行", ""]
    if summary:
        lines += ["| 数值列 | 个数 | 合计 | 平均 | 最大 | 最小 |",
                  "|---|---|---|---|---|---|"]
        for col, s in summary.items():
            lines.append(f"| {col} | {s['个数']} | {fmt_num(s['合计'])} | "
                         f"{fmt_num(s['平均'])} | {fmt_num(s['最大'])} | {fmt_num(s['最小'])} |")
    else:
        lines.append("（未识别到数值列）")
    return "\n".join(lines)


def md_top(ranking, group_col, metric_col):
    if not ranking:
        return "（无排行数据）"
    lines = [f"按「{group_col}」分组，对「{metric_col}」求和：", "",
             "| 排名 | 分类 | 合计 | 占比 | 行数 |", "|---|---|---|---|---|"]
    for i, (k, v, pct, cnt) in enumerate(ranking, 1):
        lines.append(f"| {i} | {k} | {fmt_num(v)} | {pct*100:.1f}% | {cnt} |")
    return "\n".join(lines)


def md_trend(series, metric_col, by):
    if not series:
        return "（无日期列，跳过趋势）"
    unit = "周" if by == "week" else "日"
    lines = [f"按{unit}汇总「{metric_col}」：", "",
             f"| {unit}期 | 合计 | 环比 |", "|---|---|---|"]
    for label, v, change in series:
        ch = "-" if change is None else f"{change:+.1f}%"
        lines.append(f"| {label} | {fmt_num(v)} | {ch} |")
    return "\n".join(lines)


def build_markdown(title, summary_md, top_md, trend_md, generated_at):
    return (f"# {title}\n\n## 汇总统计\n\n{summary_md}\n\n"
            f"## Top 排行\n\n{top_md}\n\n## 趋势\n\n{trend_md}\n\n"
            f"---\n生成时间：{generated_at} · 77工作室 report_builder\n")


# ---------- HTML 渲染 ----------

def md_table_to_html(md):
    """把本工具生成的 Markdown 表格转成 HTML 表格；非表格行转 <p>。"""
    out, in_table = [], False
    for line in md.splitlines():
        if line.startswith("|") and set(line.replace("|", "").strip()) <= set("-: "):
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not in_table:
                out.append("<table border='1' cellspacing='0' cellpadding='6'>")
                in_table = True
                tag = "th"
            else:
                tag = "td"
            out.append("<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in cells) + "</tr>")
        else:
            if in_table:
                out.append("</table>")
                in_table = False
            if line.strip():
                out.append(f"<p>{html.escape(line)}</p>")
    if in_table:
        out.append("</table>")
    return "\n".join(out)


def build_html(title, summary_md, top_md, trend_md, generated_at):
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>body{{font-family:sans-serif;max-width:860px;margin:24px auto;padding:0 16px;color:#1a2b4a}}
table{{border-collapse:collapse;margin:8px 0 20px}}th{{background:#0f2040;color:#fff}}
h2{{border-bottom:2px solid #19c2c2;padding-bottom:4px}}footer{{color:#888;font-size:13px}}</style>
</head><body>
<h1>{html.escape(title)}</h1>
<h2>汇总统计</h2>{md_table_to_html(summary_md)}
<h2>Top 排行</h2>{md_table_to_html(top_md)}
<h2>趋势</h2>{md_table_to_html(trend_md)}
<footer>生成时间：{generated_at} · 77工作室 report_builder</footer>
</body></html>
"""


def build_report(path, title=None, group=None, metric=None, date_col=None,
                 top_n=10, by="day", fmt="md", template=None, encoding="utf-8-sig"):
    fields, rows = read_csv(path, encoding)
    if not fields:
        raise ValueError("CSV 没有表头")
    numeric, auto_date, auto_group = detect_columns(fields, rows)
    date_col = date_col or auto_date
    group = group or auto_group
    if not metric and numeric:
        # 指标列自动选：优先名字像金额/营收的列，否则第一个数值列
        metric = next((c for c in numeric
                       if any(k in c for k in ("金额", "营收", "收入", "销售额",
                                               "amount", "total", "sales", "revenue"))),
                      numeric[0])
    for name, col in (("--group", group), ("--metric", metric), ("--date", date_col)):
        if col and col not in fields:
            raise ValueError(f"{name} 指定的列不存在：{col}（可用列：{', '.join(fields)}）")

    summary_md = md_summary(len(rows), summarize(rows, numeric))
    ranking = top_ranking(rows, group, metric, top_n) if group else []
    top_md = md_top(ranking, group, metric) if group else "（未识别到分类列，用 --group 指定）"
    series = trend_series(rows, date_col, metric, by) if date_col else []
    trend_md = md_trend(series, metric, by)
    title = title or f"{os.path.splitext(os.path.basename(path))[0]} 报告"
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    if template:
        with open(template, encoding="utf-8") as f:
            tpl = f.read()
        return tpl.replace("{title}", title).replace("{summary}", summary_md) \
                  .replace("{top}", top_md).replace("{trend}", trend_md) \
                  .replace("{generated_at}", generated_at)
    if fmt == "html":
        return build_html(title, summary_md, top_md, trend_md, generated_at)
    return build_markdown(title, summary_md, top_md, trend_md, generated_at)


def main(argv=None):
    p = argparse.ArgumentParser(description="报告生成器：CSV → Markdown/HTML 报告（77工作室免费工具）")
    p.add_argument("csv", help="CSV 文件（需带表头）")
    p.add_argument("-o", "--output", help="输出路径，默认 <文件名>_report.md/.html")
    p.add_argument("--format", choices=("md", "html"), default="md", help="输出格式，默认 md")
    p.add_argument("--title", help="报告标题，默认用文件名")
    p.add_argument("--group", help="排行分组列（默认自动识别）")
    p.add_argument("--metric", help="指标列（默认第一个数值列）")
    p.add_argument("--date", help="日期列（默认自动识别）")
    p.add_argument("--top", type=int, default=10, help="排行条数，默认 10")
    p.add_argument("--by", choices=("day", "week"), default="day", help="趋势粒度，默认按日")
    p.add_argument("--template", help="自定义 Markdown 模板（占位符 {title} {summary} {top} {trend} {generated_at}）")
    p.add_argument("--encoding", default="utf-8-sig", help="CSV 编码，默认 utf-8-sig")
    args = p.parse_args(argv)

    try:
        content = build_report(args.csv, title=args.title, group=args.group,
                               metric=args.metric, date_col=args.date,
                               top_n=args.top, by=args.by, fmt=args.format,
                               template=args.template, encoding=args.encoding)
    except (OSError, ValueError) as e:
        print(f"生成失败：{e}", file=sys.stderr)
        return 1
    out = args.output or (os.path.splitext(args.csv)[0] + "_report." + args.format)
    with open(out, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"报告已生成：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
