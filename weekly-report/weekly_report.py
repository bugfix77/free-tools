#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
weekly_report.py — 电商周报生成小工具（77工作室免费工具）

功能：
  读取销售 CSV，自动生成 Markdown 周报，包含：
    - 本周营收（实收 = 销售额 - 退款额）、订单量、客单价
    - 退款率（退款订单占比 + 退款金额占比）
    - Top5 商品（按销售额）
    - 环比：与上一个7天对比营收/订单量涨跌

用法：
  python weekly_report.py 销售数据.csv
  python weekly_report.py 销售数据.csv -o 周报.md
  python weekly_report.py 销售数据.csv --end 2026-01-12   # 以该日为本周最后一天
  python weekly_report.py 销售数据.csv --date-col 下单时间 --amount-col 实付金额

CSV 列名要求（自动识别常见中英文表头，也可用参数指定）：
  日期列：日期/下单日期/下单时间/order_date/date ...
  商品列：商品/商品名称/product/item ...
  金额列：金额/实付金额/销售额/amount/total ...
  退款列（可选）：退款金额/refund，或状态列含「退款」字样
  数量列（可选）：数量/qty/quantity（缺省按 1）

周的划分：以数据中最新日期（或 --end 指定日期）为终点，
本周 = 最近7天，上周 = 再往前7天。

77工作室：Python/JS Bug修复、Excel数据处理、脚本自动化，交付含测试与根因说明。
GitHub 作品集：https://github.com/bugfix77
"""

import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# 列名自动识别
# ---------------------------------------------------------------------------

_COLUMN_ALIASES = {
    "date": ["日期", "下单日期", "下单时间", "订单日期", "时间", "order_date", "date", "datetime", "created_at"],
    "product": ["商品", "商品名称", "产品", "品名", "product", "item", "goods", "sku_name"],
    "amount": ["金额", "实付金额", "销售额", "订单金额", "成交金额", "amount", "total", "price", "revenue"],
    "refund_amount": ["退款金额", "退款额", "refund_amount", "refund"],
    "status": ["状态", "订单状态", "status", "state"],
    "quantity": ["数量", "件数", "quantity", "qty", "count"],
}


def find_column(header, kind, override=None):
    """在表头里找某一类列，返回下标；找不到返回 None。"""
    if override:
        return header.index(override) if override in header else None
    lower = [h.strip().lower() for h in header]
    for alias in _COLUMN_ALIASES[kind]:
        if alias.lower() in lower:
            return lower.index(alias.lower())
    # 模糊匹配：表头包含别名
    for alias in _COLUMN_ALIASES[kind]:
        for i, h in enumerate(lower):
            if alias.lower() in h:
                return i
    return None


# ---------------------------------------------------------------------------
# 数据解析
# ---------------------------------------------------------------------------

_DATE_FORMATS = [
    "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y年%m月%d日",
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S",
    "%m/%d/%Y", "%Y%m%d",
]


def parse_date(value):
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def parse_money(value):
    """把 '¥1,234.50' 等解析成 float；失败返回 0.0。"""
    if value is None:
        return 0.0
    s = re.sub(r"[¥￥$€£,\s元]", "", str(value).strip())
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def load_sales(path, date_col=None, product_col=None, amount_col=None,
               refund_col=None, status_col=None, quantity_col=None):
    """读取销售 CSV，返回记录列表。

    每条记录：{date, product, amount, refund, quantity}
    amount 为订单金额（退款订单的 amount 计入销售额，refund 单独统计）。
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise SystemExit("CSV 文件为空")
    header, data = rows[0], rows[1:]

    idx = {
        "date": find_column(header, "date", date_col),
        "product": find_column(header, "product", product_col),
        "amount": find_column(header, "amount", amount_col),
        "refund_amount": find_column(header, "refund_amount", refund_col),
        "status": find_column(header, "status", status_col),
        "quantity": find_column(header, "quantity", quantity_col),
    }
    missing = [k for k in ("date", "product", "amount") if idx[k] is None]
    if missing:
        raise SystemExit(
            f"找不到必需列：{', '.join(missing)}。当前表头：{header}。"
            "可用 --date-col/--product-col/--amount-col 指定列名。"
        )

    def cell(row, i):
        return row[i] if i is not None and i < len(row) else ""

    records = []
    skipped = 0
    for row in data:
        if all(str(v).strip() == "" for v in row):
            continue
        d = parse_date(cell(row, idx["date"]))
        if d is None:
            skipped += 1
            continue
        amount = parse_money(cell(row, idx["amount"]))
        refund = 0.0
        if idx["refund_amount"] is not None:
            refund = parse_money(cell(row, idx["refund_amount"]))
        status = str(cell(row, idx["status"]))
        if refund == 0.0 and ("退款" in status or "refund" in status.lower()):
            refund = amount  # 状态为退款且无退款金额列 → 全额退款
        try:
            qty = int(float(cell(row, idx["quantity"]) or 1))
        except ValueError:
            qty = 1
        records.append({
            "date": d,
            "product": str(cell(row, idx["product"])).strip() or "（未命名商品）",
            "amount": amount,
            "refund": refund,
            "quantity": qty,
        })
    if skipped:
        print(f"提示：{skipped} 行日期无法解析，已跳过", file=sys.stderr)
    if not records:
        raise SystemExit("没有可用的销售记录")
    return records


# ---------------------------------------------------------------------------
# 指标计算
# ---------------------------------------------------------------------------

def compute_metrics(records, start, end):
    """统计 [start, end] 闭区间内的指标。"""
    period = [r for r in records if start <= r["date"] <= end]
    gross = sum(r["amount"] for r in period)
    refund_total = sum(r["refund"] for r in period)
    refund_orders = sum(1 for r in period if r["refund"] > 0)
    orders = len(period)
    revenue = gross - refund_total

    by_product = defaultdict(lambda: {"revenue": 0.0, "orders": 0, "quantity": 0})
    for r in period:
        p = by_product[r["product"]]
        p["revenue"] += r["amount"] - r["refund"]
        p["orders"] += 1
        p["quantity"] += r["quantity"]
    top5 = sorted(by_product.items(), key=lambda kv: kv[1]["revenue"], reverse=True)[:5]

    return {
        "start": start,
        "end": end,
        "orders": orders,
        "gross": gross,
        "refund_total": refund_total,
        "refund_orders": refund_orders,
        "revenue": revenue,
        "avg_order": revenue / orders if orders else 0.0,
        "refund_order_rate": refund_orders / orders if orders else 0.0,
        "refund_amount_rate": refund_total / gross if gross else 0.0,
        "top5": top5,
    }


def pct_change(cur, prev):
    """环比涨跌幅；上期为 0 时返回 None。"""
    if prev == 0:
        return None
    return (cur - prev) / abs(prev)


def fmt_money(v):
    return f"¥{v:,.2f}"


def fmt_change(cur, prev):
    ch = pct_change(cur, prev)
    if ch is None:
        return "—（上周为0）"
    arrow = "▲" if ch > 0 else ("▼" if ch < 0 else "—")
    return f"{arrow} {abs(ch) * 100:.1f}%"


# ---------------------------------------------------------------------------
# 报告渲染
# ---------------------------------------------------------------------------

def render_markdown(cur, prev):
    lines = []
    lines.append(f"# 电商周报（{cur['start'].isoformat()} ~ {cur['end'].isoformat()}）")
    lines.append("")
    lines.append("## 核心指标")
    lines.append("")
    lines.append("| 指标 | 本周 | 上周 | 环比 |")
    lines.append("|---|---|---|---|")
    lines.append(f"| 实收营收 | {fmt_money(cur['revenue'])} | {fmt_money(prev['revenue'])} | {fmt_change(cur['revenue'], prev['revenue'])} |")
    lines.append(f"| 订单量 | {cur['orders']} | {prev['orders']} | {fmt_change(cur['orders'], prev['orders'])} |")
    lines.append(f"| 客单价 | {fmt_money(cur['avg_order'])} | {fmt_money(prev['avg_order'])} | {fmt_change(cur['avg_order'], prev['avg_order'])} |")
    lines.append(f"| 销售额（未扣退款） | {fmt_money(cur['gross'])} | {fmt_money(prev['gross'])} | {fmt_change(cur['gross'], prev['gross'])} |")
    lines.append(f"| 退款金额 | {fmt_money(cur['refund_total'])} | {fmt_money(prev['refund_total'])} | {fmt_change(cur['refund_total'], prev['refund_total'])} |")
    lines.append("")
    lines.append("## 退款情况")
    lines.append("")
    lines.append(f"- 退款订单：{cur['refund_orders']} 单，退款订单率 **{cur['refund_order_rate'] * 100:.1f}%**"
                 f"（上周 {prev['refund_order_rate'] * 100:.1f}%）")
    lines.append(f"- 退款金额占销售额：**{cur['refund_amount_rate'] * 100:.1f}%**"
                 f"（上周 {prev['refund_amount_rate'] * 100:.1f}%）")
    lines.append("")
    lines.append("## Top5 商品（按实收营收）")
    lines.append("")
    if cur["top5"]:
        lines.append("| 排名 | 商品 | 实收营收 | 订单量 | 销量(件) | 营收占比 |")
        lines.append("|---|---|---|---|---|---|")
        for i, (name, s) in enumerate(cur["top5"], 1):
            share = s["revenue"] / cur["revenue"] * 100 if cur["revenue"] else 0.0
            lines.append(f"| {i} | {name} | {fmt_money(s['revenue'])} | {s['orders']} | {s['quantity']} | {share:.1f}% |")
    else:
        lines.append("本周无销售记录。")
    lines.append("")
    lines.append("## 一句话小结")
    lines.append("")
    rev_ch = pct_change(cur["revenue"], prev["revenue"])
    if rev_ch is None:
        summary = "上周无数据，本周为首个统计周，先看绝对值建立基线。"
    elif rev_ch >= 0:
        summary = f"营收环比增长 {rev_ch * 100:.1f}%，订单量 {fmt_change(cur['orders'], prev['orders'])}，势头向好；盯住 Top 商品的库存与退款率即可。"
    else:
        summary = f"营收环比下滑 {abs(rev_ch) * 100:.1f}%，建议复盘流量来源与 Top 商品的转化、退款原因。"
    lines.append(summary)
    lines.append("")
    lines.append("---")
    lines.append("由 77工作室 免费工具 weekly_report.py 生成 | 定制周报/数据自动化：https://github.com/bugfix77")
    lines.append("")
    return "\n".join(lines)


def build_report(records, end=None):
    """生成周报 Markdown 文本。end 为本周最后一天，默认取数据最新日期。"""
    if end is None:
        end = max(r["date"] for r in records)
    cur_start = end - timedelta(days=6)
    prev_end = cur_start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=6)
    cur = compute_metrics(records, cur_start, end)
    prev = compute_metrics(records, prev_start, prev_end)
    return render_markdown(cur, prev), cur, prev


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description="电商周报生成：营收、订单量、退款率、Top5、环比 → Markdown。")
    parser.add_argument("input", help="销售数据 CSV")
    parser.add_argument("-o", "--output", help="输出 Markdown 路径（默认：weekly_report_日期.md）")
    parser.add_argument("--end", help="本周最后一天 YYYY-MM-DD（默认取数据最新日期）")
    parser.add_argument("--date-col", help="日期列名")
    parser.add_argument("--product-col", help="商品列名")
    parser.add_argument("--amount-col", help="金额列名")
    parser.add_argument("--refund-col", help="退款金额列名")
    parser.add_argument("--status-col", help="状态列名")
    parser.add_argument("--quantity-col", help="数量列名")
    args = parser.parse_args(argv)

    if not Path(args.input).exists():
        print(f"文件不存在：{args.input}", file=sys.stderr)
        return 1
    records = load_sales(
        args.input, date_col=args.date_col, product_col=args.product_col,
        amount_col=args.amount_col, refund_col=args.refund_col,
        status_col=args.status_col, quantity_col=args.quantity_col,
    )
    end = parse_date(args.end) if args.end else None
    if args.end and end is None:
        print(f"--end 日期格式不对：{args.end}", file=sys.stderr)
        return 1
    md, cur, prev = build_report(records, end=end)

    out = Path(args.output) if args.output else Path(f"weekly_report_{cur['end'].isoformat()}.md")
    out.write_text(md, encoding="utf-8")
    print(f"周报已生成 → {out}")
    print(f"  本周营收 {fmt_money(cur['revenue'])}，订单 {cur['orders']} 单，"
          f"退款订单率 {cur['refund_order_rate'] * 100:.1f}%，环比 {fmt_change(cur['revenue'], prev['revenue'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
