#!/usr/bin/env python3
"""图表工具：CSV生成折线/柱状/饼图，导出PNG/SVG。

优先用 matplotlib（PNG/SVG 都可）；未安装 matplotlib 时自动降级为
手绘 SVG 引擎（零依赖，仅输出 SVG）。数值解析容错：¥1,200 / 12.5% 都认。
"""

import argparse
import csv
import math
import os
import re
import sys
import xml.sax.saxutils as sax

PALETTE = ["#2A7FFF", "#FF7A45", "#36B37E", "#FFC400", "#9B59B6",
           "#E74C3C", "#1ABC9C", "#5D6D7E", "#F39C12", "#2E86C1"]


# ---------------------------------------------------------------- 数据读取

def parse_number(text):
    """容错数值解析：¥1,200 / 12.5% / (300) / 1.2万。失败返回 None。"""
    if text is None:
        return None
    s = str(text).strip()
    if not s:
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = s.replace(",", "").replace("，", "").replace("¥", "").replace("$", "")
    s = s.replace("￥", "").strip()
    mult = 1.0
    if s.endswith("%"):
        s, mult = s[:-1], 0.01
    elif s.endswith("万"):
        s, mult = s[:-1], 10000.0
    elif s.endswith("亿"):
        s, mult = s[:-1], 100000000.0
    try:
        v = float(s) * mult
    except ValueError:
        return None
    return -v if neg else v


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return list(reader), (reader.fieldnames or [])


def load_series(path, x_col, y_cols):
    """读折线/柱状数据：返回 (x标签列表, {系列名: [数值或None]})。"""
    rows, fields = read_csv_rows(path)
    for col in [x_col] + list(y_cols):
        if col not in fields:
            raise ValueError(f"CSV 里没有列「{col}」，可用列：{fields}")
    xs = [(r.get(x_col) or "").strip() for r in rows]
    series = {}
    for yc in y_cols:
        series[yc] = [parse_number(r.get(yc)) for r in rows]
    return xs, series


def load_pie(path, label_col, value_col):
    """读饼图数据：同标签自动求和；负值报错。返回 [(标签, 值)]（按值降序）。"""
    rows, fields = read_csv_rows(path)
    for col in (label_col, value_col):
        if col not in fields:
            raise ValueError(f"CSV 里没有列「{col}」，可用列：{fields}")
    agg = {}
    for r in rows:
        lab = (r.get(label_col) or "").strip() or "(空)"
        v = parse_number(r.get(value_col))
        if v is None:
            continue
        if v < 0:
            raise ValueError(f"饼图数值不能为负：{lab}={v}")
        agg[lab] = agg.get(lab, 0.0) + v
    items = sorted(agg.items(), key=lambda kv: -kv[1])
    if not items or sum(v for _, v in items) <= 0:
        raise ValueError("饼图数据为空或总和为0")
    return items


# ---------------------------------------------------------------- 刻度计算

def nice_ticks(vmin, vmax, max_ticks=6):
    """生成好看的刻度：步长取 1/2/5×10^n。"""
    if vmin == vmax:
        vmin -= 1
        vmax += 1
    span = vmax - vmin
    raw = span / max_ticks
    mag = 10 ** math.floor(math.log10(raw))
    for step in (1, 2, 5, 10):
        if raw <= step * mag:
            step *= mag
            break
    lo = math.floor(vmin / step) * step
    hi = math.ceil(vmax / step) * step
    ticks, t = [], lo
    while t <= hi + step * 1e-9:
        ticks.append(round(t, 10))
        t += step
    return ticks


def fmt_num(v):
    if abs(v) >= 10000 and v == int(v):
        return f"{v:,.0f}"
    if v == int(v):
        return f"{int(v)}"
    return f"{v:.2f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- SVG 引擎

def _svg_header(w, h, title):
    esc = sax.escape
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}" font-family="sans-serif">',
             f'<rect width="{w}" height="{h}" fill="white"/>']
    if title:
        parts.append(f'<text x="{w/2:.0f}" y="26" font-size="16" '
                     f'text-anchor="middle" fill="#222">{esc(title)}</text>')
    return parts


def _axes(parts, xs, series, w, h, xlabel, ylabel):
    """画坐标轴+网格，返回 (绘图区坐标函数, 刻度)。"""
    esc = sax.escape
    left, right, top, bottom = 70, w - 20, 44, h - 56
    vals = [v for s in series.values() for v in s if v is not None]
    vmin = min([0.0] + vals)
    vmax = max(vals) if vals else 1.0
    ticks = nice_ticks(vmin, vmax)
    tlo, thi = ticks[0], ticks[-1]

    def X(i):
        n = max(len(xs), 1)
        if n == 1:
            return (left + right) / 2
        return left + (right - left) * i / (n - 1) if False else \
            left + (right - left) * (i + 0.5) / n

    def Y(v):
        return bottom - (bottom - top) * (v - tlo) / (thi - tlo)

    for t in ticks:
        y = Y(t)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" '
                     f'stroke="#E5E8EB"/>')
        parts.append(f'<text x="{left-6}" y="{y+4:.1f}" font-size="11" '
                     f'text-anchor="end" fill="#666">{fmt_num(t)}</text>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#999"/>')
    parts.append(f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#999"/>')
    for i, lab in enumerate(xs):
        parts.append(f'<text x="{X(i):.1f}" y="{bottom+18}" font-size="11" '
                     f'text-anchor="middle" fill="#333">{esc(str(lab))}</text>')
    if xlabel:
        parts.append(f'<text x="{(left+right)/2:.0f}" y="{h-8}" font-size="12" '
                     f'text-anchor="middle" fill="#333">{esc(xlabel)}</text>')
    if ylabel:
        parts.append(f'<text x="16" y="{(top+bottom)/2:.0f}" font-size="12" '
                     f'text-anchor="middle" fill="#333" '
                     f'transform="rotate(-90 16 {(top+bottom)/2:.0f})">{esc(ylabel)}</text>')
    return X, Y, (left, right, top, bottom), ticks


def _legend(parts, names, w):
    x = 80
    for i, name in enumerate(names):
        c = PALETTE[i % len(PALETTE)]
        parts.append(f'<rect x="{x}" y="34" width="12" height="12" fill="{c}"/>')
        parts.append(f'<text x="{x+16}" y="45" font-size="12" fill="#333">'
                     f'{sax.escape(str(name))}</text>')
        x += 16 + 12 * len(str(name)) + 26
        if x > w - 120:
            break


def svg_line(xs, series, title="", xlabel="", ylabel="", w=900, h=520):
    parts = _svg_header(w, h, title)
    X, Y, _, _ = _axes(parts, xs, series, w, h, xlabel, ylabel)
    if len(series) > 1:
        _legend(parts, list(series), w)
    for si, (name, vals) in enumerate(series.items()):
        c = PALETTE[si % len(PALETTE)]
        pts = [(X(i), Y(v)) for i, v in enumerate(vals) if v is not None]
        if len(pts) >= 2:
            points = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            parts.append(f'<polyline points="{points}" fill="none" '
                         f'stroke="{c}" stroke-width="2.5"/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{c}"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_bar(xs, series, title="", xlabel="", ylabel="", w=900, h=520):
    parts = _svg_header(w, h, title)
    X, Y, (left, right, top, bottom), _ = _axes(parts, xs, series, w, h,
                                                xlabel, ylabel)
    if len(series) > 1:
        _legend(parts, list(series), w)
    n = max(len(xs), 1)
    group_w = (right - left) / n
    names = list(series)
    bar_w = group_w * 0.7 / max(len(names), 1)
    base = Y(0.0) if min([0.0] + [v for s in series.values() for v in s
                                  if v is not None]) <= 0 else bottom
    for si, name in enumerate(names):
        c = PALETTE[si % len(PALETTE)]
        for i, v in enumerate(series[name]):
            if v is None:
                continue
            cx = X(i) - group_w * 0.35 + bar_w * si
            y = Y(v)
            y0, y1 = min(y, base), max(y, base)
            parts.append(f'<rect x="{cx:.1f}" y="{y0:.1f}" width="{bar_w*0.9:.1f}" '
                         f'height="{max(y1-y0, 0):.1f}" fill="{c}"/>')
            parts.append(f'<text x="{cx + bar_w*0.45:.1f}" y="{y0-4:.1f}" '
                         f'font-size="10" text-anchor="middle" fill="#333">'
                         f'{fmt_num(v)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_pie(items, title="", w=900, h=520):
    esc = sax.escape
    parts = _svg_header(w, h, title)
    total = sum(v for _, v in items)
    cx, cy = 300, h / 2 + 10
    r = min(h / 2 - 60, 200)
    angle = -90.0
    for i, (lab, v) in enumerate(items):
        sweep = 360.0 * v / total
        a1, a2 = math.radians(angle), math.radians(angle + sweep)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        x2, y2 = cx + r * math.cos(a2), cy + r * math.sin(a2)
        large = 1 if sweep > 180 else 0
        c = PALETTE[i % len(PALETTE)]
        if sweep >= 359.999:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{c}"/>')
        else:
            parts.append(f'<path d="M {cx},{cy} L {x1:.1f},{y1:.1f} '
                         f'A {r},{r} 0 {large} 1 {x2:.1f},{y2:.1f} Z" fill="{c}"/>')
        angle += sweep
    ly = 90
    for i, (lab, v) in enumerate(items):
        c = PALETTE[i % len(PALETTE)]
        pct = v / total * 100
        parts.append(f'<rect x="560" y="{ly-11}" width="12" height="12" fill="{c}"/>')
        parts.append(f'<text x="578" y="{ly}" font-size="13" fill="#333">'
                     f'{esc(str(lab))}：{fmt_num(v)}（{pct:.1f}%）</text>')
        ly += 26
    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------- matplotlib 引擎

def mpl_chart(kind, xs, series_or_items, out, title="", xlabel="", ylabel=""):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.font_manager as fm
    available = {f.name for f in fm.fontManager.ttflist}
    chosen = "DejaVu Sans"
    for font in ("Noto Sans CJK SC", "Noto Serif CJK SC", "Noto Sans CJK JP",
                 "Noto Serif CJK JP", "WenQuanYi Micro Hei", "Microsoft YaHei",
                 "PingFang SC", "SimHei"):
        if font in available:
            chosen = font
            break
    else:
        cjk = sorted(n for n in available if "CJK" in n)
        if cjk:
            chosen = cjk[0]
    matplotlib.rcParams["font.family"] = chosen
    matplotlib.rcParams["axes.unicode_minus"] = False
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=150)
    if kind == "line":
        for si, (name, vals) in enumerate(series_or_items.items()):
            ys = [float("nan") if v is None else v for v in vals]
            ax.plot(xs, ys, marker="o", linewidth=2.2,
                    color=PALETTE[si % len(PALETTE)], label=name)
        if len(series_or_items) > 1:
            ax.legend()
        ax.grid(True, alpha=0.3)
    elif kind == "bar":
        names = list(series_or_items)
        n = len(xs)
        width = 0.7 / max(len(names), 1)
        for si, name in enumerate(names):
            pos = [i - 0.35 + width * (si + 0.5) for i in range(n)]
            vals = [0 if v is None else v for v in series_or_items[name]]
            bars = ax.bar(pos, vals, width=width * 0.9,
                          color=PALETTE[si % len(PALETTE)], label=name)
            ax.bar_label(bars, fmt="%g", fontsize=8)
        ax.set_xticks(range(n))
        ax.set_xticklabels(xs)
        if len(names) > 1:
            ax.legend()
        ax.grid(axis="y", alpha=0.3)
    elif kind == "pie":
        items = series_or_items
        ax.pie([v for _, v in items],
               labels=[f"{lab}（{v/sum(x for _, x in items)*100:.1f}%）"
                       for lab, v in items],
               colors=[PALETTE[i % len(PALETTE)] for i in range(len(items))],
               startangle=90, counterclock=False)
        ax.axis("equal")
    if title:
        ax.set_title(title)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)


def has_matplotlib():
    try:
        import matplotlib  # noqa: F401
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------- 命令行

def _out_format(out, fmt):
    if fmt:
        return fmt
    return "svg" if out.lower().endswith(".svg") else "png"


def run_chart(kind, args):
    fmt = _out_format(args.out, args.format)
    engine = args.engine
    if engine == "auto":
        engine = "matplotlib" if has_matplotlib() else "svg"
    if kind in ("line", "bar"):
        xs, data = load_series(args.csv, args.x, args.y)
        xlabel = args.xlabel or args.x
        ylabel = args.ylabel or "、".join(args.y)
    else:
        data = load_pie(args.csv, args.label, args.value)
        xs, xlabel, ylabel = None, "", ""
    if engine == "svg":
        if fmt != "svg":
            print("SVG引擎只能输出 .svg；要 PNG 请装 matplotlib：pip install matplotlib",
                  file=sys.stderr)
            return 2
        if kind == "line":
            text = svg_line(xs, data, args.title, xlabel, ylabel,
                            args.width, args.height)
        elif kind == "bar":
            text = svg_bar(xs, data, args.title, xlabel, ylabel,
                           args.width, args.height)
        else:
            text = svg_pie(data, args.title, args.width, args.height)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        if not has_matplotlib():
            print("未安装 matplotlib：pip install matplotlib，或改用 --engine svg 输出 SVG",
                  file=sys.stderr)
            return 2
        mpl_chart(kind, xs, data, args.out, args.title, xlabel, ylabel)
    print(f"图表已生成：{args.out}（{kind}，引擎 {engine}）")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="图表工具：CSV生成折线/柱状/饼图（PNG/SVG）")
    sub = p.add_subparsers(dest="kind", required=True)
    for kind, helptext in (("line", "折线图"), ("bar", "柱状图"), ("pie", "饼图")):
        s = sub.add_parser(kind, help=helptext)
        s.add_argument("csv", help="数据CSV文件")
        if kind in ("line", "bar"):
            s.add_argument("--x", required=True, help="横轴标签列名")
            s.add_argument("--y", required=True, nargs="+", help="数值列名（可多个系列）")
            s.add_argument("--xlabel", default="", help="横轴标题（默认用列名）")
            s.add_argument("--ylabel", default="", help="纵轴标题（默认用列名）")
        else:
            s.add_argument("--label", required=True, help="分类列名")
            s.add_argument("--value", required=True, help="数值列名")
        s.add_argument("--title", default="", help="图表标题")
        s.add_argument("-o", "--out", required=True, help="输出文件（.png 或 .svg）")
        s.add_argument("--format", choices=("png", "svg"), default=None,
                       help="输出格式（默认按扩展名）")
        s.add_argument("--engine", choices=("auto", "matplotlib", "svg"),
                       default="auto", help="引擎（auto：有matplotlib用它，否则SVG）")
        s.add_argument("--width", type=int, default=900, help="SVG宽度像素")
        s.add_argument("--height", type=int, default=520, help="SVG高度像素")
    args = p.parse_args(argv)
    try:
        return run_chart(args.kind, args)
    except (ValueError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
