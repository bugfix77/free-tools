#!/usr/bin/env python3
"""库存小工具：库存台账（入库/出库/结存）、低库存预警、库存报表。本地 CSV 驱动，纯标准库。

用法示例：
  python stock_tools.py balance 台账.csv
  python stock_tools.py alerts 台账.csv --threshold 10
  python stock_tools.py report 台账.csv -o 库存报告.md
  python stock_tools.py add 台账.csv --sku A001 --name 打印纸 --type 入库 --qty 20 --price 25.5

台账 CSV 列：日期,SKU,名称,类型,数量,单价,备注（列名中英文均可，单价/备注可缺）。
类型：入库(in) / 出库(out) / 盘点(count，按实盘数校正结存)。
可选期初文件 --initial：SKU,名称,期初库存,安全库存,单价。
本工具只做库存账务，不做投资建议。
"""
import argparse
import csv
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path

TYPE_MAP = {"入库": "in", "in": "in", "进货": "in",
            "出库": "out", "out": "out", "销售": "out", "领用": "out",
            "盘点": "count", "count": "count", "校正": "count"}
TYPE_LABEL = {"in": "入库", "out": "出库", "count": "盘点校正"}
FIELD_ALIASES = {
    "date": ["日期", "date", "时间"],
    "sku": ["SKU", "sku", "编码", "货号", "商品编码"],
    "name": ["名称", "name", "商品", "商品名称", "品名"],
    "type": ["类型", "type", "出入库", "方向"],
    "qty": ["数量", "qty", "quantity", "件数"],
    "price": ["单价", "price", "成本价", "进价"],
    "note": ["备注", "note", "说明"],
    "initial": ["期初库存", "initial", "期初", "库存"],
    "threshold": ["安全库存", "threshold", "预警线", "最低库存"],
}


def _dec(v):
    try:
        return Decimal(str(v).strip().replace(",", "").replace("¥", ""))
    except (InvalidOperation, AttributeError):
        return None


def _fmt(d):
    if d == d.to_integral_value():
        return str(int(d))
    return format(d.normalize(), "f")


def _pick(row, key):
    for alias in FIELD_ALIASES[key]:
        if alias in row and (row[alias] or "").strip():
            return row[alias].strip()
    return ""


def load_ledger(path):
    """读台账，返回 (流水列表, 错误列表)。坏行进错误列表带行号，不静默丢数。"""
    moves, errors = [], []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("台账 CSV 没有表头")
        for i, raw in enumerate(reader, start=2):
            row = {k.strip(): (v or "") for k, v in raw.items() if k}
            if not any(v.strip() for v in row.values()):
                continue
            sku = _pick(row, "sku")
            typ = TYPE_MAP.get(_pick(row, "type").lower()) or TYPE_MAP.get(_pick(row, "type"))
            qty = _dec(_pick(row, "qty"))
            if not sku:
                errors.append(f"第{i}行：SKU 为空")
                continue
            if typ is None:
                errors.append(f"第{i}行：类型无法识别「{_pick(row, 'type')}」（应为 入库/出库/盘点）")
                continue
            if qty is None or qty < 0:
                errors.append(f"第{i}行：数量无效「{_pick(row, 'qty')}」")
                continue
            moves.append({
                "line": i, "date": _pick(row, "date"), "sku": sku,
                "name": _pick(row, "name"), "type": typ, "qty": qty,
                "price": _dec(_pick(row, "price")), "note": _pick(row, "note"),
            })
    return moves, errors


def load_initial(path):
    """读期初库存：返回 {sku: {name, stock, threshold, price}}。"""
    init = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("期初 CSV 没有表头")
        for raw in reader:
            row = {k.strip(): (v or "") for k, v in raw.items() if k}
            sku = _pick(row, "sku")
            if not sku:
                continue
            init[sku] = {
                "name": _pick(row, "name"),
                "stock": _dec(_pick(row, "initial")) or Decimal(0),
                "threshold": _dec(_pick(row, "threshold")),
                "price": _dec(_pick(row, "price")),
            }
    return init


def compute_stock(moves, initial=None):
    """按日期顺序滚算结存。返回 {sku: {...}}，含入库/出库合计、结存、最近单价、库存金额、负库存标记。"""
    initial = initial or {}
    stock = {}
    def entry(sku):
        if sku not in stock:
            base = initial.get(sku, {})
            stock[sku] = {
                "sku": sku, "name": base.get("name", ""),
                "balance": base.get("stock", Decimal(0)),
                "in_total": Decimal(0), "out_total": Decimal(0),
                "price": base.get("price"), "threshold": base.get("threshold"),
                "negative": False, "moves": 0,
            }
        return stock[sku]
    for sku in initial:
        entry(sku)
    for m in sorted(moves, key=lambda x: (x["date"] or "", x["line"])):
        e = entry(m["sku"])
        if m["name"]:
            e["name"] = m["name"]
        e["moves"] += 1
        if m["type"] == "in":
            e["balance"] += m["qty"]
            e["in_total"] += m["qty"]
            if m["price"] is not None:
                e["price"] = m["price"]
        elif m["type"] == "out":
            e["balance"] -= m["qty"]
            e["out_total"] += m["qty"]
        else:  # count：实盘校正，差额记入进/出方向便于对账
            diff = m["qty"] - e["balance"]
            if diff > 0:
                e["in_total"] += diff
            elif diff < 0:
                e["out_total"] += -diff
            e["balance"] = m["qty"]
        if e["balance"] < 0:
            e["negative"] = True
    for e in stock.values():
        e["value"] = (e["balance"] * e["price"]) if e["price"] is not None else None
    return stock


def low_stock(stock, default_threshold=None):
    """低库存清单：结存 <= 安全库存（逐 SKU 优先，缺省用 default_threshold）；负库存必入选。"""
    out = []
    for e in stock.values():
        thr = e["threshold"] if e["threshold"] is not None else default_threshold
        if e["balance"] < 0 or (thr is not None and e["balance"] <= thr):
            out.append((e, thr))
    return sorted(out, key=lambda x: x[0]["balance"])


def build_report(stock, moves, errors, default_threshold=None):
    total_units = sum(e["balance"] for e in stock.values())
    total_value = sum(e["value"] for e in stock.values() if e["value"] is not None)
    lows = low_stock(stock, default_threshold)
    lines = ["# 库存报表", "",
             f"- SKU 数：{len(stock)}",
             f"- 结存总件数：{_fmt(total_units)}",
             f"- 库存金额（按最近进价估算）：¥{_fmt(total_value)}",
             f"- 流水笔数：{len(moves)}",
             f"- 低库存 SKU：{len(lows)}", "",
             "## 结存明细", "",
             "| SKU | 名称 | 入库 | 出库 | 结存 | 最近单价 | 库存金额 |",
             "|---|---|---|---|---|---|---|"]
    for e in sorted(stock.values(), key=lambda x: x["sku"]):
        lines.append(
            f"| {e['sku']} | {e['name']} | {_fmt(e['in_total'])} | {_fmt(e['out_total'])} "
            f"| {_fmt(e['balance'])} | {('¥' + _fmt(e['price'])) if e['price'] is not None else '—'} "
            f"| {('¥' + _fmt(e['value'])) if e['value'] is not None else '—'} |")
    lines += ["", "## 低库存预警", ""]
    if lows:
        lines.append("| SKU | 名称 | 结存 | 安全库存 | 状态 |")
        lines.append("|---|---|---|---|---|")
        for e, thr in lows:
            status = "⚠ 负库存（出库超结存，请核账）" if e["balance"] < 0 else "低于安全库存"
            lines.append(f"| {e['sku']} | {e['name']} | {_fmt(e['balance'])} "
                         f"| {_fmt(thr) if thr is not None else '—'} | {status} |")
    else:
        lines.append("无低库存 SKU。")
    top_out = sorted(stock.values(), key=lambda x: -x["out_total"])[:5]
    top_out = [e for e in top_out if e["out_total"] > 0]
    if top_out:
        lines += ["", "## 出库 Top5", ""]
        for e in top_out:
            lines.append(f"- {e['sku']} {e['name']}：出库 {_fmt(e['out_total'])}")
    if errors:
        lines += ["", "## 台账问题行（未计入）", ""]
        lines += [f"- {err}" for err in errors]
    return "\n".join(lines) + "\n"


def append_movement(path, date, sku, name, typ, qty, price=None, note=""):
    """向台账追加一笔流水；文件不存在则新建带表头。"""
    t = TYPE_MAP.get(str(typ).lower()) or TYPE_MAP.get(str(typ))
    if t is None:
        raise ValueError(f"类型只能是 入库/出库/盘点，收到：{typ}")
    q = _dec(qty)
    if q is None or q < 0:
        raise ValueError(f"数量无效：{qty}")
    p = Path(path)
    new_file = not p.exists()
    with open(p, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["日期", "SKU", "名称", "类型", "数量", "单价", "备注"])
        w.writerow([date, sku, name, TYPE_LABEL[t], _fmt(q),
                    _fmt(_dec(price)) if price is not None and _dec(price) is not None else "",
                    note])
    return {"date": date, "sku": sku, "type": t, "qty": q}


def _load_all(args):
    moves, errors = load_ledger(args.input)
    initial = load_initial(args.initial) if getattr(args, "initial", None) else {}
    stock = compute_stock(moves, initial)
    return moves, errors, stock


def cmd_balance(args):
    moves, errors, stock = _load_all(args)
    print("SKU\t名称\t入库\t出库\t结存")
    for e in sorted(stock.values(), key=lambda x: x["sku"]):
        print(f"{e['sku']}\t{e['name']}\t{_fmt(e['in_total'])}\t"
              f"{_fmt(e['out_total'])}\t{_fmt(e['balance'])}")
    if args.output:
        with open(args.output, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["SKU", "名称", "入库", "出库", "结存", "最近单价", "库存金额"])
            for e in sorted(stock.values(), key=lambda x: x["sku"]):
                w.writerow([e["sku"], e["name"], _fmt(e["in_total"]), _fmt(e["out_total"]),
                            _fmt(e["balance"]),
                            _fmt(e["price"]) if e["price"] is not None else "",
                            _fmt(e["value"]) if e["value"] is not None else ""])
        print(f"结存表已写入 {args.output}")
    for err in errors:
        print(f"⚠ {err}", file=sys.stderr)
    return 1 if errors else 0


def cmd_alerts(args):
    moves, errors, stock = _load_all(args)
    thr = _dec(args.threshold) if args.threshold is not None else None
    lows = low_stock(stock, thr)
    if not lows:
        print("无低库存 SKU")
        return 0
    for e, t in lows:
        status = "负库存" if e["balance"] < 0 else "低于安全库存"
        print(f"⚠ {e['sku']} {e['name']}：结存 {_fmt(e['balance'])}"
              f"（安全库存 {_fmt(t) if t is not None else '—'}，{status}）")
    return 1


def cmd_report(args):
    moves, errors, stock = _load_all(args)
    thr = _dec(args.threshold) if args.threshold is not None else None
    report = build_report(stock, moves, errors, thr)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"报表已写入 {args.output}")
    print(report)
    return 0


def cmd_add(args):
    rec = append_movement(args.input, args.date, args.sku, args.name,
                          args.type, args.qty, args.price, args.note)
    print(f"已追加：{rec['date']} {rec['sku']} {TYPE_LABEL[rec['type']]} {_fmt(rec['qty'])}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="库存小工具：台账结存/低库存预警/库存报表（本地CSV）")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("input", help="台账 CSV（日期,SKU,名称,类型,数量,单价,备注）")
        sp.add_argument("--initial", help="期初库存 CSV（SKU,名称,期初库存,安全库存,单价）")

    pb = sub.add_parser("balance", help="结存明细")
    common(pb)
    pb.add_argument("-o", "--output", help="结存表写入 CSV")
    pb.set_defaults(func=cmd_balance)

    pa = sub.add_parser("alerts", help="低库存预警（有预警退出码 1）")
    common(pa)
    pa.add_argument("--threshold", help="默认安全库存（期初文件逐 SKU 优先）")
    pa.set_defaults(func=cmd_alerts)

    pr = sub.add_parser("report", help="库存报表（Markdown）")
    common(pr)
    pr.add_argument("-o", "--output")
    pr.add_argument("--threshold")
    pr.set_defaults(func=cmd_report)

    pd = sub.add_parser("add", help="追加一笔流水（文件不存在则新建）")
    pd.add_argument("input")
    pd.add_argument("--date", required=True, help="YYYY-MM-DD")
    pd.add_argument("--sku", required=True)
    pd.add_argument("--name", default="")
    pd.add_argument("--type", required=True, help="入库/出库/盘点")
    pd.add_argument("--qty", required=True)
    pd.add_argument("--price")
    pd.add_argument("--note", default="")
    pd.set_defaults(func=cmd_add)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
