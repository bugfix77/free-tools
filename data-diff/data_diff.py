#!/usr/bin/env python3
"""数据对比工具：两 CSV 对比（新增/删除/变更）、两文件夹对比、对比报告。纯标准库。

用法示例：
  python data_diff.py csv 旧.csv 新.csv --key 订单号
  python data_diff.py csv 旧.csv 新.csv -o 对比报告.md
  python data_diff.py folders ./旧文件夹 ./新文件夹
有差异时退出码为 1（可做流水线门禁），--exit-zero 可关闭。
"""
import argparse
import csv
import hashlib
import sys
from collections import Counter
from pathlib import Path


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        rows = [dict(r) for r in reader]
        fields = list(reader.fieldnames or [])
    return fields, rows


def _norm(v):
    return "" if v is None else str(v).strip()


def diff_csv(old_path, new_path, key=None):
    """按 key 列对比；无 key 时按整行多重集对比。返回结果 dict。"""
    old_fields, old_rows = read_csv(old_path)
    new_fields, new_rows = read_csv(new_path)
    result = {
        "old_count": len(old_rows), "new_count": len(new_rows),
        "added": [], "removed": [], "changed": [],
        "added_columns": [c for c in new_fields if c not in old_fields],
        "removed_columns": [c for c in old_fields if c not in new_fields],
        "key": key,
    }
    if key:
        if key not in old_fields or key not in new_fields:
            raise ValueError(f"key 列「{key}」必须在两个文件里都有"
                             f"（旧列：{old_fields}；新列：{new_fields}）")
        old_map = {}
        for r in old_rows:
            k = _norm(r.get(key))
            if k in old_map:
                raise ValueError(f"旧文件 key「{k}」重复，按 key 对比要求 key 唯一")
            old_map[k] = r
        new_map = {}
        for r in new_rows:
            k = _norm(r.get(key))
            if k in new_map:
                raise ValueError(f"新文件 key「{k}」重复，按 key 对比要求 key 唯一")
            new_map[k] = r
        common_fields = [c for c in new_fields if c in old_fields and c != key]
        for k in sorted(new_map.keys() - old_map.keys()):
            result["added"].append(new_map[k])
        for k in sorted(old_map.keys() - new_map.keys()):
            result["removed"].append(old_map[k])
        for k in sorted(old_map.keys() & new_map.keys()):
            changes = []
            for c in common_fields:
                ov, nv = _norm(old_map[k].get(c)), _norm(new_map[k].get(c))
                if ov != nv:
                    changes.append({"field": c, "old": ov, "new": nv})
            if changes:
                result["changed"].append({"key": k, "changes": changes})
    else:
        fields = old_fields
        def tup(r):
            return tuple(_norm(r.get(c)) for c in fields)
        old_counter = Counter(tup(r) for r in old_rows)
        new_counter = Counter(tup(r) for r in new_rows)
        for t, cnt in sorted((new_counter - old_counter).items()):
            for _ in range(cnt):
                result["added"].append(dict(zip(fields, t)))
        for t, cnt in sorted((old_counter - new_counter).items()):
            for _ in range(cnt):
                result["removed"].append(dict(zip(fields, t)))
    result["unchanged"] = result["old_count"] - len(result["removed"]) - len(result["changed"])
    return result


def _file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def diff_folders(old_dir, new_dir):
    """递归对比两文件夹：按相对路径 + SHA-256 判定新增/删除/变更。"""
    old_dir, new_dir = Path(old_dir), Path(new_dir)
    def scan(root):
        out = {}
        for p in sorted(root.rglob("*")):
            if p.is_file():
                out[str(p.relative_to(root))] = p
        return out
    old_map, new_map = scan(old_dir), scan(new_dir)
    result = {"old_count": len(old_map), "new_count": len(new_map),
              "added": [], "removed": [], "changed": []}
    for rel in sorted(new_map.keys() - old_map.keys()):
        result["added"].append(rel)
    for rel in sorted(old_map.keys() - new_map.keys()):
        result["removed"].append(rel)
    unchanged = 0
    for rel in sorted(old_map.keys() & new_map.keys()):
        op, np_ = old_map[rel], new_map[rel]
        if op.stat().st_size != np_.stat().st_size or _file_hash(op) != _file_hash(np_):
            result["changed"].append({"path": rel,
                                      "old_size": op.stat().st_size,
                                      "new_size": np_.stat().st_size})
        else:
            unchanged += 1
    result["unchanged"] = unchanged
    return result


def _row_text(row, limit=6):
    items = [(k, _norm(v)) for k, v in row.items()][:limit]
    return "，".join(f"{k}={v}" for k, v in items)


def csv_report(result, old_name, new_name):
    lines = [f"# CSV 对比报告", "",
             f"- 旧文件：{old_name}（{result['old_count']} 行）",
             f"- 新文件：{new_name}（{result['new_count']} 行）"]
    if result["key"]:
        lines.append(f"- 对比键：{result['key']}")
    lines.append(f"- 新增 {len(result['added'])} 行 / 删除 {len(result['removed'])} 行 / "
                 f"变更 {len(result['changed'])} 行 / 未变 {result['unchanged']} 行")
    if result["added_columns"]:
        lines.append(f"- 新增列：{', '.join(result['added_columns'])}")
    if result["removed_columns"]:
        lines.append(f"- 删除列：{', '.join(result['removed_columns'])}")
    if result["added"]:
        lines += ["", "## 新增行", ""]
        lines += [f"- {_row_text(r)}" for r in result["added"]]
    if result["removed"]:
        lines += ["", "## 删除行", ""]
        lines += [f"- {_row_text(r)}" for r in result["removed"]]
    if result["changed"]:
        lines += ["", "## 变更行", ""]
        for c in result["changed"]:
            desc = "；".join(f"{x['field']}: {x['old']} → {x['new']}" for x in c["changes"])
            lines.append(f"- {result['key']}={c['key']}：{desc}")
    if not (result["added"] or result["removed"] or result["changed"]):
        lines += ["", "两个文件内容一致 ✓"]
    return "\n".join(lines) + "\n"


def folder_report(result, old_name, new_name):
    lines = ["# 文件夹对比报告", "",
             f"- 旧文件夹：{old_name}（{result['old_count']} 个文件）",
             f"- 新文件夹：{new_name}（{result['new_count']} 个文件）",
             f"- 新增 {len(result['added'])} / 删除 {len(result['removed'])} / "
             f"变更 {len(result['changed'])} / 未变 {result['unchanged']}"]
    if result["added"]:
        lines += ["", "## 新增文件", ""] + [f"- {p}" for p in result["added"]]
    if result["removed"]:
        lines += ["", "## 删除文件", ""] + [f"- {p}" for p in result["removed"]]
    if result["changed"]:
        lines += ["", "## 变更文件", ""]
        lines += [f"- {c['path']}（{c['old_size']} → {c['new_size']} 字节）"
                  for c in result["changed"]]
    if not (result["added"] or result["removed"] or result["changed"]):
        lines += ["", "两个文件夹内容一致 ✓"]
    return "\n".join(lines) + "\n"


def _has_diff(result):
    return bool(result["added"] or result["removed"] or result["changed"])


def cmd_csv(args):
    result = diff_csv(args.old, args.new, args.key)
    report = csv_report(result, args.old, args.new)
    print(report, end="")
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"报告已写入 {args.output}", file=sys.stderr)
    return 1 if (_has_diff(result) and not args.exit_zero) else 0


def cmd_folders(args):
    result = diff_folders(args.old, args.new)
    report = folder_report(result, args.old, args.new)
    print(report, end="")
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"报告已写入 {args.output}", file=sys.stderr)
    return 1 if (_has_diff(result) and not args.exit_zero) else 0


def main(argv=None):
    p = argparse.ArgumentParser(description="数据对比工具：CSV 对比 / 文件夹对比")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("csv", help="对比两个 CSV")
    a.add_argument("old")
    a.add_argument("new")
    a.add_argument("--key", help="按哪一列对齐对比（如订单号）")
    a.add_argument("-o", "--output", help="对比报告写到文件（Markdown）")
    a.add_argument("--exit-zero", action="store_true", help="有差异也返回退出码 0")
    a.set_defaults(func=cmd_csv)
    a = sub.add_parser("folders", help="对比两个文件夹")
    a.add_argument("old")
    a.add_argument("new")
    a.add_argument("-o", "--output", help="对比报告写到文件（Markdown）")
    a.add_argument("--exit-zero", action="store_true", help="有差异也返回退出码 0")
    a.set_defaults(func=cmd_folders)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except FileNotFoundError as e:
        print(f"文件不存在：{e.filename}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
