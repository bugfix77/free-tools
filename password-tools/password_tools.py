#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
password_tools.py — 密码生成与强度检测工具（77工作室免费小工具）

- 生成强密码：可调长度与字符集（大小写/数字/符号），保证每类至少出现一次
- 批量生成：一次出多个，适合给一批账号开初始密码
- 强度检测：熵值估算（bit）+ 弱口令模式提示（纯数字、键盘序列、常见弱口令、重复字符等）
- 易读密码：单词+数字组合（类似 correct-horse-battery 风格），好记又够长

用法：
    python password_tools.py gen                 # 生成一个 16 位强密码
    python password_tools.py gen -l 20 -n 5      # 20 位，批量 5 个
    python password_tools.py gen --no-symbols    # 只要字母+数字
    python password_tools.py gen --readable      # 易读密码
    python password_tools.py check "mypassword"  # 检测强度

安全说明：本工具纯本地运行，不联网、不记录任何密码；检测结果只在本机显示。
生成使用 secrets 模块（密码学安全随机），不是 random。
"""
import argparse
import math
import re
import secrets
import string
import sys

# 易读密码词表（拼音/英文常用词，避开易混淆词）
WORDS = [
    "apple", "river", "cloud", "tiger", "maple", "ocean", "stone", "light",
    "green", "happy", "music", "panda", "lemon", "coral", "amber", "birch",
    "cedar", "delta", "eagle", "flame", "grape", "harbor", "ivory", "jade",
    "karma", "lunar", "mango", "north", "olive", "pearl", "quartz", "ridge",
    "solar", "tulip", "urban", "velvet", "willow", "xenon", "yellow", "zephyr",
    "anchor", "breeze", "candle", "desert", "ember", "forest", "glacier",
    "horizon", "island", "jungle", "kitten", "lagoon", "meadow", "nebula",
    "orchid", "prairie", "quilt", "rainbow", "saffron", "timber", "utopia",
    "valley", "walnut", "yonder", "zenith", "bamboo", "cactus", "dolphin",
    "eclipse", "falcon", "garden", "honey", "indigo", "jasmine", "koala",
    "lantern", "meteor", "nectar", "onyx", "pepper", "quiver", "raven",
    "sierra", "topaz", "umbra", "violet", "whisper", "xylem", "yogurt",
    "zinnia", "atlas", "beacon", "cobalt", "drift", "echo", "fable",
    "glyph", "haven", "iris", "jewel", "keepsake", "lumen", "mosaic",
]

# 常见弱口令（小写比对）
WEAK_PASSWORDS = {
    "password", "123456", "12345678", "123456789", "12345", "123123",
    "111111", "000000", "qwerty", "abc123", "password1", "iloveyou",
    "admin", "letmein", "welcome", "monkey", "dragon", "football",
    "sunshine", "master", "shadow", "superman", "michael", "ninja",
    "mustang", "charlie", "aa123456", "donald", "qwerty123", "123qwe",
    "654321", "666666", "888888", "1234567", "1234567890", "a123456",
    "woaini", "123456a", "1qaz2wsx", "qazwsx", "zxcvbnm", "asdfgh",
}

KEYBOARD_SEQUENCES = ["qwerty", "asdfgh", "zxcvbn", "123456", "654321",
                      "qazwsx", "1qaz2wsx", "abcd", "1234"]


def generate_password(length=16, use_lower=True, use_upper=True,
                      use_digits=True, use_symbols=True,
                      exclude_ambiguous=False):
    """生成强密码，保证启用的每类字符至少出现一次。"""
    if length < 4:
        raise ValueError("密码长度至少 4 位（建议 12 位以上）")
    pools = []
    if use_lower:
        pools.append(string.ascii_lowercase)
    if use_upper:
        pools.append(string.ascii_uppercase)
    if use_digits:
        pools.append(string.digits)
    if use_symbols:
        pools.append("!@#$%^&*()-_=+[]{};:,.<>?")
    if not pools:
        raise ValueError("至少启用一类字符")
    if exclude_ambiguous:
        ambiguous = set("l1IO0o")
        pools = ["".join(c for c in p if c not in ambiguous) for p in pools]
        pools = [p for p in pools if p]
    if length < len(pools):
        raise ValueError("长度太短，装不下所有字符类型")
    chars = [secrets.choice(pool) for pool in pools]
    all_chars = "".join(pools)
    chars += [secrets.choice(all_chars) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def generate_readable(word_count=3, digits=2, separator="-"):
    """易读密码：随机单词 + 数字，如 river-tiger-42。"""
    words = [secrets.choice(WORDS) for _ in range(word_count)]
    num = "".join(secrets.choice(string.digits) for _ in range(digits))
    return separator.join(words + [num])


def estimate_entropy(password):
    """熵值估算（bit）：按字符池大小与长度计算，并对重复/序列做惩罚。"""
    if not password:
        return 0.0
    pool = 0
    if any(c.islower() for c in password):
        pool += 26
    if any(c.isupper() for c in password):
        pool += 26
    if any(c.isdigit() for c in password):
        pool += 10
    if any(not c.isalnum() for c in password):
        pool += 32
    if pool == 0:
        pool = 26
    entropy = len(password) * math.log2(pool)
    # 惩罚：重复字符占比高
    unique_ratio = len(set(password)) / len(password)
    if unique_ratio < 0.5:
        entropy *= 0.6
    elif unique_ratio < 0.75:
        entropy *= 0.85
    # 惩罚：键盘/数字序列
    lower = password.lower()
    for seq in KEYBOARD_SEQUENCES:
        if seq in lower:
            entropy *= 0.7
            break
    return round(entropy, 1)


def check_password(password):
    """强度检测，返回 dict：熵值、等级、问题清单、建议。"""
    issues = []
    suggestions = []
    lower = password.lower()

    if len(password) < 8:
        issues.append("长度不足 8 位")
        suggestions.append("加长到至少 12 位（长度是最便宜的强度）")
    elif len(password) < 12:
        issues.append("长度偏短（建议 12 位以上）")

    if password.isdigit():
        issues.append("纯数字，容易被穷举")
        suggestions.append("加入字母和符号")
    if password.isalpha() and password.islower():
        issues.append("纯小写字母")
        suggestions.append("混入大写、数字或符号")

    if lower in WEAK_PASSWORDS:
        issues.append("命中常见弱口令表")
        suggestions.append("立刻更换，不要用任何人能猜到的词")

    for seq in KEYBOARD_SEQUENCES:
        if seq in lower:
            issues.append(f"包含键盘/数字序列「{seq}」")
            break

    if re.search(r"(.)\1{2,}", password):
        issues.append("有连续重复字符（如 aaa、111）")

    if re.search(r"(19|20)\d{2}", password):
        issues.append("包含年份数字（可能是生日/年份，易被猜）")

    if len(set(password)) <= max(3, len(password) // 3):
        issues.append("可用字符种类太少")

    entropy = estimate_entropy(password)
    if lower in WEAK_PASSWORDS or entropy < 28:
        level = "极弱"
    elif entropy < 45:
        level = "弱"
    elif entropy < 65:
        level = "中等"
    elif entropy < 90:
        level = "强"
    else:
        level = "很强"

    if level in ("极弱", "弱") and not suggestions:
        suggestions.append("用本工具 gen 命令生成一个 16 位强密码，或改用易读长密码")
    if not issues and level in ("强", "很强"):
        suggestions.append("强度够用；每个网站用不同密码，并开启双重验证")

    return {"password_length": len(password), "entropy_bits": entropy,
            "level": level, "issues": issues, "suggestions": suggestions}


def main(argv=None):
    parser = argparse.ArgumentParser(description="密码生成与强度检测（纯本地运行）")
    sub = parser.add_subparsers(dest="command", required=True)

    g = sub.add_parser("gen", help="生成强密码")
    g.add_argument("-l", "--length", type=int, default=16, help="长度，默认 16")
    g.add_argument("-n", "--count", type=int, default=1, help="批量生成数量")
    g.add_argument("--no-symbols", action="store_true", help="不用符号")
    g.add_argument("--no-upper", action="store_true", help="不用大写")
    g.add_argument("--no-digits", action="store_true", help="不用数字")
    g.add_argument("--exclude-ambiguous", action="store_true",
                   help="排除易混淆字符 l/1/I/O/0")
    g.add_argument("--readable", action="store_true", help="生成易读密码（单词+数字）")
    g.add_argument("--words", type=int, default=3, help="易读密码单词数，默认 3")

    c = sub.add_parser("check", help="检测密码强度")
    c.add_argument("password", help="要检测的密码（只在本机显示结果，不记录）")

    args = parser.parse_args(argv)

    if args.command == "gen":
        for _ in range(args.count):
            if args.readable:
                pwd = generate_readable(word_count=args.words)
            else:
                pwd = generate_password(
                    length=args.length,
                    use_upper=not args.no_upper,
                    use_digits=not args.no_digits,
                    use_symbols=not args.no_symbols,
                    exclude_ambiguous=args.exclude_ambiguous)
            print(pwd)
        return 0

    if args.command == "check":
        result = check_password(args.password)
        print(f"长度：{result['password_length']} 位")
        print(f"熵值估算：{result['entropy_bits']} bit")
        print(f"强度等级：{result['level']}")
        if result["issues"]:
            print("发现的问题：")
            for issue in result["issues"]:
                print(f"  - {issue}")
        else:
            print("发现的问题：无明显问题")
        if result["suggestions"]:
            print("建议：")
            for s in result["suggestions"]:
                print(f"  - {s}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
