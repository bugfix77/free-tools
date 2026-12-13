#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
unit_converter.py — 单位换算工具（77工作室免费小工具）

长度 / 重量 / 面积 / 体积 / 数据大小 / 温度 / 货币，一条命令互转：
- 支持中文单位名：5公里、3斤、100美元、72华氏度 都能直接写
- 批量换算：文件里每行一条，一次全转完，错行单独报告不中断
- 货币用静态参考汇率（见 RATES_DATE），离线可用；实际交易以银行牌价为准

用法：
    python unit_converter.py convert 5 km m
    python unit_converter.py convert "3.5公斤" 斤
    python unit_converter.py convert 100 C F
    python unit_converter.py convert 100 USD CNY
    python unit_converter.py batch sample_convert.txt
    python unit_converter.py units

纯标准库，零依赖。
"""
import argparse
import re
import sys
from pathlib import Path

# 静态参考汇率日期（示例值，实际以银行/支付平台牌价为准）
RATES_DATE = "2026-12-13"
# 1 单位外币 = 多少人民币（静态参考值）
RATES_TO_CNY = {
    "CNY": 1.0,
    "USD": 7.15,
    "EUR": 7.75,
    "GBP": 9.05,
    "JPY": 0.047,
    "HKD": 0.92,
    "AUD": 4.65,
    "KRW": 0.0052,
}

# 类别 -> {单位代码: 换算到基准单位的倍数}
UNITS = {
    "length": {  # 基准：米
        "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
        "inch": 0.0254, "foot": 0.3048, "yard": 0.9144, "mile": 1609.344,
        "li": 500.0, "chi": 1 / 3, "zhang": 10 / 3,
    },
    "weight": {  # 基准：千克
        "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,
        "lb": 0.45359237, "oz": 0.028349523125,
        "jin": 0.5, "liang": 0.05,
    },
    "area": {  # 基准：平方米
        "cm2": 1e-4, "m2": 1.0, "km2": 1e6, "hectare": 1e4,
        "acre": 4046.8564224, "mu": 2000 / 3, "ft2": 0.09290304,
    },
    "volume": {  # 基准：升
        "ml": 0.001, "l": 1.0, "m3": 1000.0, "gallon": 3.785411784,
    },
    "data": {  # 基准：字节（KB/MB 按 1000 进制，KiB/MiB 按 1024 进制）
        "bit": 0.125, "b": 1.0,
        "kb": 1000.0, "mb": 1000.0 ** 2, "gb": 1000.0 ** 3, "tb": 1000.0 ** 4,
        "kib": 1024.0, "mib": 1024.0 ** 2, "gib": 1024.0 ** 3, "tib": 1024.0 ** 4,
    },
}

CATEGORY_NAMES = {
    "length": "长度", "weight": "重量", "area": "面积",
    "volume": "体积", "data": "数据大小", "temperature": "温度", "currency": "货币",
}

# 中文/别名 -> 单位代码
ALIASES = {
    "毫米": "mm", "厘米": "cm", "米": "m", "千米": "km", "公里": "km",
    "英寸": "inch", "英尺": "foot", "码": "yard", "英里": "mile",
    "里": "li", "尺": "chi", "丈": "zhang",
    "毫克": "mg", "克": "g", "千克": "kg", "公斤": "kg", "吨": "t",
    "磅": "lb", "盎司": "oz", "斤": "jin", "两": "liang",
    "平方厘米": "cm2", "平方米": "m2", "平方千米": "km2", "平方公里": "km2",
    "公顷": "hectare", "英亩": "acre", "亩": "mu", "平方英尺": "ft2",
    "毫升": "ml", "升": "l", "立方米": "m3", "加仑": "gallon",
    "字节": "b", "比特": "bit",
    "摄氏度": "c", "摄氏": "c", "华氏度": "f", "华氏": "f", "开尔文": "k",
    "人民币": "cny", "元": "cny", "美元": "usd", "欧元": "eur", "英镑": "gbp",
    "日元": "jpy", "港币": "hkd", "港元": "hkd", "澳元": "aud", "韩元": "krw",
    "in": "inch", "ft": "foot", "yd": "yard", "mi": "mile",
    "lbs": "lb", "l": "l", "ml": "ml",
    "c": "c", "f": "f", "k": "k",
    "cny": "cny", "usd": "usd", "eur": "eur", "gbp": "gbp",
    "jpy": "jpy", "hkd": "hkd", "aud": "aud", "krw": "krw", "rmb": "cny",
}

TEMP_UNITS = {"c", "f", "k"}


def normalize_unit(unit_text):
    """把用户写的单位（中文/英文/大小写混写）归一化为单位代码。"""
    text = str(unit_text).strip()
    if not text:
        raise ValueError("单位为空")
    if text in ALIASES:
        return ALIASES[text]
    lower = text.lower().replace("²", "2").replace("^2", "2").replace(" ", "")
    if lower in ALIASES:
        return ALIASES[lower]
    for category, units in UNITS.items():
        if lower in units:
            return lower
    raise ValueError(f"不认识的单位：{unit_text}（用 units 子命令看支持列表）")


def unit_category(code):
    if code in TEMP_UNITS:
        return "temperature"
    if code.upper() in RATES_TO_CNY:
        return "currency"
    for category, units in UNITS.items():
        if code in units:
            return category
    raise ValueError(f"不认识的单位：{code}")


def _to_celsius(value, code):
    if code == "c":
        return value
    if code == "f":
        return (value - 32) * 5 / 9
    return value - 273.15  # k


def _from_celsius(celsius, code):
    if code == "c":
        return celsius
    if code == "f":
        return celsius * 9 / 5 + 32
    return celsius + 273.15


def convert(value, from_unit, to_unit):
    """换算：返回 float。跨类别（如 米->千克）抛 ValueError。"""
    src = normalize_unit(from_unit)
    dst = normalize_unit(to_unit)
    cat_src = unit_category(src)
    cat_dst = unit_category(dst)
    if cat_src != cat_dst:
        raise ValueError(
            f"不能跨类别换算：{from_unit} 是{CATEGORY_NAMES[cat_src]}，{to_unit} 是{CATEGORY_NAMES[cat_dst]}"
        )
    number = float(value)
    if cat_src == "temperature":
        return _from_celsius(_to_celsius(number, src), dst)
    if cat_src == "currency":
        return number * RATES_TO_CNY[src.upper()] / RATES_TO_CNY[dst.upper()]
    base = number * UNITS[cat_src][src]
    return base / UNITS[cat_src][dst]


def format_number(value):
    """友好格式化：整数不带小数点，小数去掉末尾零，极大/极小用科学计数。"""
    number = float(value)
    if number == 0:
        return "0"
    if abs(number) >= 1e12 or abs(number) < 1e-4:
        return f"{number:.6g}"
    text = f"{number:.6f}".rstrip("0").rstrip(".")
    return text


_QUANTITY_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*(.+?)\s*$")


def parse_quantity(text):
    """解析「5km」「3.5 公斤」「100美元」-> (数值, 单位代码)。"""
    m = _QUANTITY_RE.match(str(text))
    if not m:
        raise ValueError(f"看不懂的数量写法：{text}（示例：5km / 3.5 公斤 / 100美元）")
    return float(m.group(1)), normalize_unit(m.group(2))


def convert_line(line):
    """
    批量行格式（任一）：
      5 km m        /  5km -> m  /  5 km, m  /  100 美元 人民币
    返回 (原行, 结果文本)；失败抛 ValueError。
    """
    text = line.strip()
    if not text or text.startswith("#"):
        return None
    parts = re.split(r"->|→|,|，", text)
    if len(parts) == 2:
        value, src = parse_quantity(parts[0])
        dst = normalize_unit(parts[1])
    else:
        tokens = text.split()
        if len(tokens) == 3:
            value = float(tokens[0])
            src = normalize_unit(tokens[1])
            dst = normalize_unit(tokens[2])
        elif len(tokens) == 2:
            value, src = parse_quantity(tokens[0])
            dst = normalize_unit(tokens[1])
        else:
            raise ValueError(f"看不懂这一行：{line}（示例：5 km m / 5km -> m）")
    result = convert(value, src, dst)
    return f"{format_number(value)} {src} = {format_number(result)} {dst}"


def convert_lines(lines):
    """批量换算：返回 (成功结果列表, 错误列表[(行号, 原行, 错误)])。"""
    results = []
    errors = []
    for i, line in enumerate(lines, 1):
        try:
            out = convert_line(line)
        except ValueError as exc:
            errors.append((i, line.strip(), str(exc)))
            continue
        if out is not None:
            results.append(out)
    return results, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description="单位换算：长度/重量/面积/体积/数据/温度/货币")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("convert", help="单次换算：convert 5 km m 或 convert \"5km\" m")
    p.add_argument("args", nargs="+", help="数值 源单位 目标单位，或「数量 目标单位」")

    p = sub.add_parser("batch", help="批量换算：文件每行一条（5 km m / 5km -> m）")
    p.add_argument("file", help="输入文件")
    p.add_argument("-o", "--output", default=None, help="结果写入文件")

    sub.add_parser("units", help="列出支持的单位与货币汇率表")

    args = parser.parse_args(argv)
    try:
        if args.command == "units":
            for category, units in UNITS.items():
                print(f"【{CATEGORY_NAMES[category]}】{', '.join(units)}")
            print("【温度】c（摄氏度）, f（华氏度）, k（开尔文）")
            print(f"【货币】静态参考汇率（{RATES_DATE}，1 单位 = 人民币）：")
            for code, rate in RATES_TO_CNY.items():
                print(f"  {code} = {rate} CNY")
            print("中文单位名可直接用：公里、斤、亩、美元、华氏度……")
        elif args.command == "convert":
            if len(args.args) == 3:
                value = float(args.args[0])
                src, dst = args.args[1], args.args[2]
            elif len(args.args) == 2:
                value, src = parse_quantity(args.args[0])
                dst = args.args[1]
            else:
                raise ValueError("用法：convert 数值 源单位 目标单位（如 convert 5 km m）")
            result = convert(value, src, dst)
            print(f"{format_number(value)} {normalize_unit(src)} = {format_number(result)} {normalize_unit(dst)}")
            if unit_category(normalize_unit(src)) == "currency":
                print(f"（静态参考汇率 {RATES_DATE}，实际以银行牌价为准）")
        elif args.command == "batch":
            lines = Path(args.file).read_text(encoding="utf-8-sig").splitlines()
            results, errors = convert_lines(lines)
            output_lines = results + [f"第{i}行出错：{line} —— {err}" for i, line, err in errors]
            if args.output:
                Path(args.output).write_text("\n".join(output_lines) + "\n", encoding="utf-8")
                print(f"完成：成功 {len(results)} 条，失败 {len(errors)} 条，结果在 {args.output}")
            else:
                for line in output_lines:
                    print(line)
                print(f"（成功 {len(results)} 条，失败 {len(errors)} 条）")
            return 0 if not errors else 1
    except (ValueError, FileNotFoundError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
