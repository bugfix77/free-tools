#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
regex_tools.py — 正则工具（77工作室免费小工具）

- test：拿一段文本测你的正则，匹配位置与内容一目了然（高亮标记）
- check：常用格式校验——手机号、邮箱、身份证（含校验位验算）、网址、IPv4
- extract：从一堆文本里批量提取邮箱/网址/手机号/数字/IP，去重保序
- patterns：列出内置常用正则库，可直接套用

用法：
    python regex_tools.py test "1[3-9]\\d{9}" "联系电话 13800138000"
    python regex_tools.py test --name email -f sample_text.txt
    python regex_tools.py check mobile 13800138000
    python regex_tools.py check id_card 11010519491231002X
    python regex_tools.py extract emails sample_text.txt
    python regex_tools.py patterns

纯标准库，零依赖。注意：身份证校验只验格式与校验位，不联网核验真伪。
"""
import argparse
import re
import sys
from pathlib import Path

# 内置常用正则库：名称 -> (正则, 中文说明)
PATTERNS = {
    "mobile": (r"(?<!\d)1[3-9]\d{9}(?!\d)", "中国大陆手机号（11位，1开头；带数字边界，不误抓长数字串）"),
    "email": (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "电子邮箱"),
    "id_card": (r"\d{17}[\dXx]", "身份证号（18位，含校验位；校验位另用 check 验算）"),
    "url": (r"https?://[^\s<>\"'，。；、）)]+", "网址（http/https）"),
    "ipv4": (r"(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)", "IPv4 地址"),
    "date": (r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?", "日期（2026-12-13 / 2026年12月13日）"),
    "amount": (r"[¥￥]?\s?\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?\s?元?", "金额（¥1,299.00 / 66元）"),
    "qq": (r"[1-9]\d{4,10}", "QQ 号（5-11位数字）"),
    "postcode": (r"[1-9]\d{5}", "邮政编码（6位）"),
    "chinese": (r"[\u4e00-\u9fa5]+", "连续中文"),
}

# extract 支持的提取类型 -> 正则名
EXTRACT_KINDS = {
    "emails": "email",
    "urls": "url",
    "mobiles": "mobile",
    "ips": "ipv4",
    "dates": "date",
    "numbers": None,  # 特殊处理：数字串
}

_NUMBER_RE = r"-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d+(?:\.\d+)?"


def compile_pattern(pattern, flags_text=""):
    """编译正则；flags_text 可含 i/m/s/x。非法正则抛 ValueError（中文提示）。"""
    flags = 0
    for ch in (flags_text or "").lower():
        if ch == "i":
            flags |= re.IGNORECASE
        elif ch == "m":
            flags |= re.MULTILINE
        elif ch == "s":
            flags |= re.DOTALL
        elif ch == "x":
            flags |= re.VERBOSE
        elif ch.strip():
            raise ValueError(f"不支持的标志：{ch}（可用 i 忽略大小写 / m 多行 / s 点匹配换行 / x 忽略空白）")
    try:
        return re.compile(pattern, flags)
    except re.error as exc:
        raise ValueError(f"正则写错了：{exc.msg}（位置 {exc.pos}）")


def find_matches(text, pattern, flags_text=""):
    """返回匹配列表：[{match, start, end, groups}]。pattern 可为正则字符串或已编译对象。"""
    regex = pattern if hasattr(pattern, "finditer") else compile_pattern(pattern, flags_text)
    results = []
    for m in regex.finditer(text):
        results.append({
            "match": m.group(0),
            "start": m.start(),
            "end": m.end(),
            "groups": list(m.groups()),
        })
    return results


def highlight_text(text, pattern, flags_text="", left="【", right="】"):
    """把所有匹配用标记包起来，方便肉眼定位。返回 (高亮文本, 匹配数)。"""
    regex = pattern if hasattr(pattern, "sub") else compile_pattern(pattern, flags_text)
    count = 0

    def _wrap(m):
        nonlocal count
        count += 1
        return f"{left}{m.group(0)}{right}"

    return regex.sub(_wrap, text), count


def extract_items(text, kind):
    """从文本批量提取指定类型，去重保序。kind 见 EXTRACT_KINDS。"""
    if kind not in EXTRACT_KINDS:
        raise ValueError(f"不支持的提取类型：{kind}（可用：{', '.join(EXTRACT_KINDS)}）")
    if kind == "numbers":
        pattern = _NUMBER_RE
    else:
        pattern = PATTERNS[EXTRACT_KINDS[kind]][0]
    seen = set()
    items = []
    for m in re.finditer(pattern, text):
        value = m.group(0).strip()
        if kind == "urls":
            value = value.rstrip(".,;:!?。，；：！？")
        if value and value not in seen:
            seen.add(value)
            items.append(value)
    return items


def validate_id_card(id_text):
    """身份证校验：18 位做校验位验算；15 位只验格式。返回 (是否通过, 说明)。"""
    text = str(id_text).strip().upper()
    if re.fullmatch(r"\d{15}", text):
        return True, "15 位旧版身份证：格式正确（旧版无校验位，无法验算）"
    if not re.fullmatch(r"\d{17}[\dX]", text):
        return False, "格式不对：18 位身份证应为 17 位数字 + 1 位校验码（数字或 X）"
    weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    check_chars = "10X98765432"
    total = sum(int(text[i]) * weights[i] for i in range(17))
    expected = check_chars[total % 11]
    if text[17] == expected:
        return True, "校验位验算通过（仅验格式与校验位，不联网核验真伪）"
    return False, f"校验位不对：按前 17 位算应为 {expected}，实际是 {text[17]}"


def check_value(name, value):
    """用内置正则校验单个值。返回 (是否通过, 说明)。"""
    if name not in PATTERNS:
        raise ValueError(f"未知校验类型：{name}（可用：{', '.join(PATTERNS)}）")
    text = str(value).strip()
    if name == "id_card":
        return validate_id_card(text)
    pattern, desc = PATTERNS[name]
    if re.fullmatch(pattern, text):
        return True, f"格式正确：{desc}"
    return False, f"格式不对：应为{desc}"


def _read_text(args):
    if getattr(args, "file", None):
        return Path(args.file).read_text(encoding="utf-8-sig")
    if getattr(args, "text", None):
        return args.text
    raise ValueError("请提供文本参数或 -f 文件")


def main(argv=None):
    parser = argparse.ArgumentParser(description="正则工具：测试匹配、格式校验、批量提取、常用正则库")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("test", help="测试正则：列出全部匹配并高亮显示")
    p.add_argument("pattern", nargs="?", default=None, help="正则表达式（与 --name 二选一）")
    p.add_argument("text", nargs="?", default=None, help="要测试的文本（与 -f 二选一）")
    p.add_argument("--name", default=None, help="使用内置正则库中的名字，如 email")
    p.add_argument("-f", "--file", default=None, help="从文件读文本")
    p.add_argument("--flags", default="", help="标志：i/m/s/x 可组合")

    p = sub.add_parser("check", help="校验单个值：mobile/email/id_card/url/ipv4 等")
    p.add_argument("name", help="校验类型（patterns 子命令可看全部）")
    p.add_argument("value", help="要校验的值")

    p = sub.add_parser("extract", help="从文本批量提取：emails/urls/mobiles/ips/dates/numbers")
    p.add_argument("kind", choices=list(EXTRACT_KINDS), help="提取类型")
    p.add_argument("text", nargs="?", default=None, help="文本（与 -f 二选一）")
    p.add_argument("-f", "--file", default=None, help="从文件读文本")
    p.add_argument("-o", "--output", default=None, help="结果写入文件（每行一个）")

    sub.add_parser("patterns", help="列出内置常用正则库")

    args = parser.parse_args(argv)
    try:
        if args.command == "patterns":
            for name, (pattern, desc) in PATTERNS.items():
                print(f"{name:<10} {desc}\n{'':<10} {pattern}")
        elif args.command == "test":
            if args.name:
                if args.name not in PATTERNS:
                    raise ValueError(f"未知正则名：{args.name}（可用：{', '.join(PATTERNS)}）")
                pattern = PATTERNS[args.name][0]
            elif args.pattern:
                pattern = args.pattern
            else:
                raise ValueError("请提供正则表达式，或用 --name 指定内置正则")
            text = _read_text(args)
            matches = find_matches(text, pattern, args.flags)
            highlighted, count = highlight_text(text, pattern, args.flags)
            print(f"共匹配 {count} 处：")
            for i, m in enumerate(matches, 1):
                groups = f" 分组={m['groups']}" if m["groups"] else ""
                print(f"  {i}. [{m['start']}:{m['end']}] {m['match']}{groups}")
            print("高亮预览：")
            print(highlighted)
        elif args.command == "check":
            ok, detail = check_value(args.name, args.value)
            print(("通过：" if ok else "不通过：") + detail)
            return 0 if ok else 1
        elif args.command == "extract":
            text = _read_text(args)
            items = extract_items(text, args.kind)
            if args.output:
                Path(args.output).write_text("\n".join(items) + ("\n" if items else ""), encoding="utf-8")
                print(f"共提取 {len(items)} 个，已写入 {args.output}")
            else:
                for item in items:
                    print(item)
                print(f"（共 {len(items)} 个，已去重）")
    except (ValueError, FileNotFoundError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
