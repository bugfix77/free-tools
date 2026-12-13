#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
db_tools.py — 数据库小工具（77工作室免费工具）

SQLite 查看表结构、CSV 导入 SQLite、SQL 查询导出 CSV。纯标准库。

用法：
    python db_tools.py tables 数据.db                    # 列出所有表与行数
    python db_tools.py schema 数据.db 订单               # 查看表结构
    python db_tools.py import 数据.db 销售.csv           # CSV 导入（自动建表）
    python db_tools.py import 数据.db 销售.csv --mode append  # 追加导入
    python db_tools.py query 数据.db "SELECT * FROM 订单 WHERE 金额>100"
    python db_tools.py query 数据.db "SELECT 城市, SUM(金额) FROM 订单 GROUP BY 城市" -o 结果.csv
    python db_tools.py export 数据.db 订单 -o 订单.csv    # 整表导出 CSV

导入类型推断：整列都是整数→INTEGER，都是数字→REAL，否则 TEXT；
形如 00123 的编号保持文本不丢前导零。
"""

import argparse
import csv
import re
import sqlite3
import sys
from pathlib import Path


def connect(db_path):
    return sqlite3.connect(str(db_path))


def list_tables(conn):
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
    result = []
    for (name,) in rows:
        count = conn.execute(
            f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        cols = conn.execute(f'PRAGMA table_info("{name}")').fetchall()
        result.append({"name": name, "rows": count, "columns": len(cols)})
    return result


def table_schema(conn, table):
    cols = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    if not cols:
        return None
    sql_row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",
        (table,)).fetchone()
    return {
        "columns": [{"name": c[1], "type": c[2] or "TEXT",
                     "notnull": bool(c[3]), "pk": bool(c[5])} for c in cols],
        "sql": sql_row[0] if sql_row else "",
    }


def _is_int(text):
    return re.fullmatch(r"-?\d+", text) is not None and not (
        len(text.lstrip("-")) > 1 and text.lstrip("-").startswith("0"))


def _is_float(text):
    if _is_int(text):
        return True
    try:
        float(text)
        return re.fullmatch(r"-?\d+\.\d+", text) is not None
    except ValueError:
        return False


def infer_types(headers, rows):
    types = []
    for idx in range(len(headers)):
        values = [r[idx].strip() for r in rows if idx < len(r) and r[idx].strip()]
        if values and all(_is_int(v) for v in values):
            types.append("INTEGER")
        elif values and all(_is_float(v) for v in values):
            types.append("REAL")
        else:
            types.append("TEXT")
    return types


def _convert(value, col_type):
    value = value.strip()
    if value == "":
        return None
    if col_type == "INTEGER":
        return int(value)
    if col_type == "REAL":
        return float(value)
    return value


def sanitize_table_name(name):
    name = re.sub(r"[^\w一-鿿]", "_", name).strip("_")
    if not name or name[0].isdigit():
        name = "t_" + name
    return name


def import_csv(conn, csv_path, table=None, mode="replace"):
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        rows = [r for r in reader if any(c.strip() for c in r)]
    if not rows:
        raise ValueError("CSV 是空的")
    headers = [h.strip() or f"列{i+1}" for i, h in enumerate(rows[0])]
    data = rows[1:]
    table = sanitize_table_name(table or Path(csv_path).stem)
    types = infer_types(headers, data)
    exists = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
        (table,)).fetchone()
    if mode == "replace" or not exists:
        conn.execute(f'DROP TABLE IF EXISTS "{table}"')
        cols_def = ", ".join(f'"{h}" {t}' for h, t in zip(headers, types))
        conn.execute(f'CREATE TABLE "{table}" ({cols_def})')
    placeholders = ", ".join("?" for _ in headers)
    cols = ", ".join(f'"{h}"' for h in headers)
    converted = [[_convert(v, t) for v, t in zip(r, types)] for r in data]
    conn.executemany(
        f'INSERT INTO "{table}" ({cols}) VALUES ({placeholders})', converted)
    conn.commit()
    return {"table": table, "rows": len(converted),
            "columns": list(zip(headers, types))}


def run_query(conn, sql):
    cur = conn.execute(sql)
    if cur.description is None:
        conn.commit()
        return [], [], cur.rowcount
    headers = [d[0] for d in cur.description]
    rows = cur.fetchall()
    return headers, rows, len(rows)


def export_table(conn, table, output):
    headers, rows, _ = run_query(conn, f'SELECT * FROM "{table}"')
    write_csv(output, headers, rows)
    return len(rows)


def write_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for r in rows:
            writer.writerow(["" if v is None else v for v in r])


def _print_table(headers, rows, limit=50):
    if not headers:
        print("（无结果列）")
        return
    text_rows = [["" if v is None else str(v) for v in r] for r in rows[:limit]]
    widths = [max(len(headers[i]), *(len(r[i]) for r in text_rows)) if text_rows
              else len(headers[i]) for i in range(len(headers))]
    print(" | ".join(h.ljust(w) for h, w in zip(headers, widths)))
    print("-+-".join("-" * w for w in widths))
    for r in text_rows:
        print(" | ".join(v.ljust(w) for v, w in zip(r, widths)))
    if len(rows) > limit:
        print(f"… 共 {len(rows)} 行，仅显示前 {limit} 行（用 -o 导出全部）")
    else:
        print(f"共 {len(rows)} 行")


def cmd_tables(args):
    with connect(args.db) as conn:
        tables = list_tables(conn)
    if not tables:
        print("数据库里还没有表（用 import 导入 CSV 建表）")
        return 0
    for t in tables:
        print(f"{t['name']}：{t['rows']} 行，{t['columns']} 列")
    return 0


def cmd_schema(args):
    with connect(args.db) as conn:
        schema = table_schema(conn, args.table)
    if schema is None:
        print(f"表不存在：{args.table}", file=sys.stderr)
        return 1
    print(f"表 {args.table} 结构：")
    for c in schema["columns"]:
        flags = []
        if c["pk"]:
            flags.append("主键")
        if c["notnull"]:
            flags.append("非空")
        print(f"  {c['name']}  {c['type']}" + (f"  ({'，'.join(flags)})" if flags else ""))
    print(f"\n建表语句：\n{schema['sql']}")
    return 0


def cmd_import(args):
    with connect(args.db) as conn:
        result = import_csv(conn, args.csv, table=args.table, mode=args.mode)
    cols = "，".join(f"{h}:{t}" for h, t in result["columns"])
    print(f"导入完成：表 {result['table']}，{result['rows']} 行（{cols}）")
    return 0


def cmd_query(args):
    with connect(args.db) as conn:
        headers, rows, affected = run_query(conn, args.sql)
    if not headers:
        print(f"执行完成，影响 {affected} 行")
        return 0
    if args.output:
        write_csv(args.output, headers, rows)
        print(f"查询结果 {len(rows)} 行已写入 {args.output}")
    else:
        _print_table(headers, rows)
    return 0


def cmd_export(args):
    output = args.output or f"{args.table}.csv"
    with connect(args.db) as conn:
        count = export_table(conn, args.table, output)
    print(f"导出完成：{args.table} 共 {count} 行 → {output}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="SQLite 小工具：结构/导入/查询/导出")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("tables", help="列出所有表与行数")
    p.add_argument("db")
    p.set_defaults(func=cmd_tables)

    p = sub.add_parser("schema", help="查看表结构")
    p.add_argument("db")
    p.add_argument("table")
    p.set_defaults(func=cmd_schema)

    p = sub.add_parser("import", help="CSV 导入 SQLite")
    p.add_argument("db")
    p.add_argument("csv")
    p.add_argument("--table", help="表名（默认用 CSV 文件名）")
    p.add_argument("--mode", choices=["replace", "append"], default="replace",
                   help="replace=重建表（默认），append=追加")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("query", help="执行 SQL 查询")
    p.add_argument("db")
    p.add_argument("sql")
    p.add_argument("-o", "--output", help="结果导出 CSV 路径")
    p.set_defaults(func=cmd_query)

    p = sub.add_parser("export", help="整表导出 CSV")
    p.add_argument("db")
    p.add_argument("table")
    p.add_argument("-o", "--output", help="输出 CSV 路径")
    p.set_defaults(func=cmd_export)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (sqlite3.Error, ValueError, OSError) as e:
        print(f"出错：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
