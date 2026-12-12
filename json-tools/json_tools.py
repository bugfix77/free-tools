#!/usr/bin/env python3
"""json_tools.py — JSON 工具

格式化/压缩、JSON 与 CSV 互转、JSON 路径提取、校验报错定位。
纯标准库，本地运行不联网。

77工作室免费小工具：先复现，再修复，用测试证明。
"""
import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path


def load_json_text(text):
    return json.loads(text)


def format_json_text(text, indent=2):
    data = load_json_text(text)
    return json.dumps(data, ensure_ascii=False, indent=indent) + "\n"


def minify_json_text(text):
    data = load_json_text(text)
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def validate_json_text(text):
    """返回 (是否合法, 信息dict)。不合法时含 line/col/pos/msg 与出错行预览。"""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        lines = text.splitlines()
        line_text = lines[e.lineno - 1] if 1 <= e.lineno <= len(lines) else ""
        return False, {
            "line": e.lineno,
            "col": e.colno,
            "pos": e.pos,
            "msg": e.msg,
            "line_text": line_text,
            "pointer": " " * (e.colno - 1) + "^" if e.colno >= 1 else "^",
        }
    kind = type(data).__name__
    if isinstance(data, dict):
        detail = f"对象，{len(data)} 个键"
    elif isinstance(data, list):
        detail = f"数组，{len(data)} 个元素"
    else:
        detail = kind
    return True, {"kind": kind, "detail": detail}


def _flatten(obj, prefix="", out=None):
    if out is None:
        out = {}
    if isinstance(obj, dict):
        if not obj:
            if prefix:
                out[prefix] = ""
            return out
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            _flatten(v, key, out)
    elif isinstance(obj, list):
        if not obj:
            out[prefix] = ""
        elif all(not isinstance(x, (dict, list)) for x in obj):
            out[prefix] = ";".join("" if x is None else str(x) for x in obj)
        else:
            out[prefix] = json.dumps(obj, ensure_ascii=False)
    else:
        out[prefix] = "" if obj is None else obj
    return out


def json_to_csv_text(data):
    """JSON 数组（元素为对象）转 CSV 文本。嵌套对象用点号展开。"""
    if isinstance(data, dict):
        rows = [data]
    elif isinstance(data, list):
        if not data:
            return ""
        if all(isinstance(x, dict) for x in data):
            rows = data
        else:
            rows = [{"value": x} for x in data]
    else:
        rows = [{"value": data}]
    flat = [_flatten(r) for r in rows]
    fieldnames = []
    for r in flat:
        for k in r.keys():
            if k not in fieldnames:
                fieldnames.append(k)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for r in flat:
        writer.writerow({k: r.get(k, "") for k in fieldnames})
    return buf.getvalue()


def _infer(value):
    if value is None:
        return None
    s = value.strip()
    if s == "":
        return ""
    low = s.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "none"):
        return None
    try:
        if re.fullmatch(r"[+-]?\d+", s):
            return int(s)
        return float(s)
    except ValueError:
        return value


def csv_to_json_data(csv_text, infer=True):
    reader = csv.DictReader(io.StringIO(csv_text))
    rows = []
    for row in reader:
        if infer:
            rows.append({k: _infer(v) for k, v in row.items()})
        else:
            rows.append(dict(row))
    return rows


def parse_path(path):
    """解析 a.b[0].c / $.a.b / a.0.c 为键列表。"""
    p = path.strip()
    if p.startswith("$"):
        p = p[1:]
        if p.startswith("."):
            p = p[1:]
    tokens = []
    # 把 [0] / ['key'] 形式转成 .0 / .key
    def repl(m):
        inner = m.group(1).strip()
        if (inner.startswith("'") and inner.endswith("'")) or (
            inner.startswith('"') and inner.endswith('"')
        ):
            inner = inner[1:-1]
        return "." + inner
    p = re.sub(r"\[([^\]]+)\]", repl, p)
    for part in p.split("."):
        part = part.strip()
        if part == "":
            continue
        tokens.append(int(part) if re.fullmatch(r"-?\d+", part) else part)
    return tokens


def extract_path(data, path):
    tokens = parse_path(path)
    cur = data
    walked = []
    for tok in tokens:
        walked.append(str(tok))
        if isinstance(tok, int):
            if not isinstance(cur, list):
                raise KeyError(f"路径 {'.'.join(walked)}：当前值不是数组，无法用下标 {tok}")
            if tok < -len(cur) or tok >= len(cur):
                raise KeyError(f"路径 {'.'.join(walked)}：下标 {tok} 超出范围（共 {len(cur)} 个元素）")
            cur = cur[tok]
        else:
            if not isinstance(cur, dict):
                raise KeyError(f"路径 {'.'.join(walked)}：当前值不是对象，无法取键 {tok}")
            if tok not in cur:
                raise KeyError(f"路径 {'.'.join(walked)}：键 {tok} 不存在，可用键：{', '.join(map(str, cur.keys()))}")
            cur = cur[tok]
    return cur


def _read_input(path):
    if path == "-":
        return sys.stdin.read()
    return Path(path).read_text(encoding="utf-8-sig")


def _write_output(text, out):
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"已写入 {out}")
    else:
        sys.stdout.write(text)
        if not text.endswith("\n"):
            sys.stdout.write("\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="JSON 工具：格式化/压缩/互转/提取/校验")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("format", help="格式化 JSON")
    p.add_argument("input", help="JSON 文件，- 表示标准输入")
    p.add_argument("-o", "--output", help="输出路径，默认打印")
    p.add_argument("--indent", type=int, default=2, help="缩进空格数，默认 2")

    p = sub.add_parser("minify", help="压缩 JSON")
    p.add_argument("input")
    p.add_argument("-o", "--output")

    p = sub.add_parser("validate", help="校验 JSON，报错定位到行列")
    p.add_argument("input")

    p = sub.add_parser("to-csv", help="JSON 转 CSV（数组对象）")
    p.add_argument("input")
    p.add_argument("-o", "--output")

    p = sub.add_parser("from-csv", help="CSV 转 JSON 数组")
    p.add_argument("input")
    p.add_argument("-o", "--output")
    p.add_argument("--no-infer", action="store_true", help="不推断数字/布尔，全部按字符串")

    p = sub.add_parser("get", help="按路径提取，如 a.b[0].c")
    p.add_argument("input")
    p.add_argument("path", help="路径，如 data.items[0].name")
    p.add_argument("-o", "--output")

    args = parser.parse_args(argv)
    text = _read_input(args.input)

    try:
        if args.cmd == "format":
            _write_output(format_json_text(text, indent=args.indent), args.output)
        elif args.cmd == "minify":
            _write_output(minify_json_text(text), args.output)
        elif args.cmd == "validate":
            ok, info = validate_json_text(text)
            if ok:
                print(f"合法 JSON：{info['detail']}")
                return 0
            print(f"不合法：第 {info['line']} 行第 {info['col']} 列 — {info['msg']}")
            if info["line_text"]:
                print(info["line_text"])
                print(info["pointer"])
            return 1
        elif args.cmd == "to-csv":
            data = load_json_text(text)
            _write_output(json_to_csv_text(data), args.output)
        elif args.cmd == "from-csv":
            data = csv_to_json_data(text, infer=not args.no_infer)
            _write_output(json.dumps(data, ensure_ascii=False, indent=2) + "\n", args.output)
        elif args.cmd == "get":
            data = load_json_text(text)
            value = extract_path(data, args.path)
            if isinstance(value, (dict, list)):
                out = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
            else:
                out = ("" if value is None else str(value)) + "\n"
            _write_output(out, args.output)
    except json.JSONDecodeError as e:
        print(f"JSON 解析失败：第 {e.lineno} 行第 {e.colno} 列 — {e.msg}", file=sys.stderr)
        return 1
    except KeyError as e:
        print(str(e), file=sys.stderr)
        return 1
    except FileNotFoundError:
        print(f"找不到文件：{args.input}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
