#!/usr/bin/env python3
"""color_tools.py — 颜色工具

HEX/RGB/HSL 互转、配色方案生成（互补/类比/三角色）、对比度检测（WCAG）。
纯标准库，本地运行不联网。

77工作室免费小工具：先复现，再修复，用测试证明。
"""
import argparse
import colorsys
import re
import sys


def clamp255(v):
    return max(0, min(255, int(round(v))))


def hex_to_rgb(text):
    s = str(text).strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{3}", s):
        s = "".join(ch * 2 for ch in s)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", s):
        raise ValueError(f"不是合法 HEX 颜色：{text}（如 #2A7FFF 或 2A7FFF）")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#" + "".join(f"{clamp255(v):02X}" for v in rgb)


def rgb_to_hsl(rgb):
    r, g, b = (v / 255 for v in rgb)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return (round(h * 360) % 360, round(s * 100), round(l * 100))


def hsl_to_rgb(hsl):
    h, s, l = hsl
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, l / 100, s / 100)
    return (clamp255(r * 255), clamp255(g * 255), clamp255(b * 255))


def parse_color(text):
    """解析 #RRGGBB / #RGB / rgb(r,g,b) / hsl(h,s%,l%)，返回 RGB 三元组。"""
    s = str(text).strip()
    low = s.lower()
    if low.startswith("rgb"):
        m = re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*[\d.]+)?\s*\)", low)
        if not m:
            raise ValueError(f"不是合法 RGB 颜色：{text}（如 rgb(42,127,255)）")
        return tuple(clamp255(int(m.group(i))) for i in (1, 2, 3))
    if low.startswith("hsl"):
        m = re.fullmatch(r"hsla?\(\s*([\d.]+)\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%(?:\s*,\s*[\d.]+)?\s*\)", low)
        if not m:
            raise ValueError(f"不是合法 HSL 颜色：{text}（如 hsl(214,100%,58%)）")
        return hsl_to_rgb((float(m.group(1)), float(m.group(2)), float(m.group(3))))
    return hex_to_rgb(s)


def describe(rgb):
    h, s, l = rgb_to_hsl(rgb)
    return {
        "hex": rgb_to_hex(rgb),
        "rgb": f"rgb({rgb[0]}, {rgb[1]}, {rgb[2]})",
        "hsl": f"hsl({h}, {s}%, {l}%)",
    }


def _shift_hue(rgb, degrees):
    h, s, l = rgb_to_hsl(rgb)
    return hsl_to_rgb(((h + degrees) % 360, s, l))


def palette(rgb, scheme="complementary"):
    """返回 [(角色, RGB), ...]。scheme: complementary / analogous / triadic / split / mono"""
    scheme = scheme.lower()
    if scheme in ("complementary", "互补"):
        return [("主色", rgb), ("互补色", _shift_hue(rgb, 180))]
    if scheme in ("analogous", "类比"):
        return [("类比色-30°", _shift_hue(rgb, -30)), ("主色", rgb), ("类比色+30°", _shift_hue(rgb, 30))]
    if scheme in ("triadic", "三角色"):
        return [("主色", rgb), ("三角色+120°", _shift_hue(rgb, 120)), ("三角色+240°", _shift_hue(rgb, 240))]
    if scheme in ("split", "分裂互补"):
        return [("主色", rgb), ("分裂互补+150°", _shift_hue(rgb, 150)), ("分裂互补+210°", _shift_hue(rgb, 210))]
    if scheme in ("mono", "单色"):
        h, s, l = rgb_to_hsl(rgb)
        out = []
        for name, nl in [("深", max(10, l - 25)), ("主色", l), ("浅", min(90, l + 25))]:
            out.append((name, hsl_to_rgb((h, s, nl))))
        return out
    raise ValueError(f"不认识的配色方案：{scheme}（可用 complementary/analogous/triadic/split/mono）")


def _linear(channel):
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb):
    r, g, b = rgb
    return 0.2126 * _linear(r) + 0.7152 * _linear(g) + 0.0722 * _linear(b)


def contrast_ratio(rgb1, rgb2):
    l1, l2 = relative_luminance(rgb1), relative_luminance(rgb2)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def wcag_levels(ratio):
    return {
        "AA 普通文本(≥4.5)": ratio >= 4.5,
        "AA 大文本(≥3)": ratio >= 3.0,
        "AAA 普通文本(≥7)": ratio >= 7.0,
        "AAA 大文本(≥4.5)": ratio >= 4.5,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="颜色工具：互转/配色/对比度")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("convert", help="颜色互转（HEX/RGB/HSL）")
    p.add_argument("color", help='如 "#2A7FFF"、"rgb(42,127,255)"、"hsl(214,100%,58%)"')

    p = sub.add_parser("palette", help="生成配色方案")
    p.add_argument("color")
    p.add_argument("--scheme", default="complementary",
                   help="complementary互补 / analogous类比 / triadic三角色 / split分裂互补 / mono单色")

    p = sub.add_parser("contrast", help="WCAG 对比度检测")
    p.add_argument("fg", help="文字颜色")
    p.add_argument("bg", help="背景颜色")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "convert":
            rgb = parse_color(args.color)
            d = describe(rgb)
            print(f"HEX：{d['hex']}")
            print(f"RGB：{d['rgb']}")
            print(f"HSL：{d['hsl']}")
        elif args.cmd == "palette":
            rgb = parse_color(args.color)
            print(f"基准色 {describe(rgb)['hex']}，方案 {args.scheme}：")
            for role, c in palette(rgb, args.scheme):
                d = describe(c)
                print(f"- {role}：{d['hex']}  {d['rgb']}  {d['hsl']}")
        elif args.cmd == "contrast":
            fg, bg = parse_color(args.fg), parse_color(args.bg)
            ratio = contrast_ratio(fg, bg)
            print(f"文字 {describe(fg)['hex']} / 背景 {describe(bg)['hex']}")
            print(f"对比度：{ratio:.2f} : 1")
            for name, ok in wcag_levels(ratio).items():
                print(f"- {name}：{'通过' if ok else '不通过'}")
            if ratio < 4.5:
                print("建议：普通正文请把对比度提高到 4.5 以上（加深文字或提亮背景）。")
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
