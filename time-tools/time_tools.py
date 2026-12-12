#!/usr/bin/env python3
"""time_tools.py — 时间工具

时区转换、时间戳与日期互转、工作日计算（含节假日参数）、倒计时。
纯标准库（zoneinfo），本地运行不联网。

77工作室免费小工具：先复现，再修复，用测试证明。
"""
import argparse
import re
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

# 常用时区别名（zoneinfo 不可用时的兜底也用固定偏移）
ALIASES = {
    "北京": "Asia/Shanghai",
    "上海": "Asia/Shanghai",
    "beijing": "Asia/Shanghai",
    "shanghai": "Asia/Shanghai",
    "东京": "Asia/Tokyo",
    "tokyo": "Asia/Tokyo",
    "伦敦": "Europe/London",
    "london": "Europe/London",
    "纽约": "America/New_York",
    "newyork": "America/New_York",
    "洛杉矶": "America/Los_Angeles",
    "utc": "UTC",
    "gmt": "UTC",
}

FIXED_OFFSETS = {
    "Asia/Shanghai": 8,
    "Asia/Tokyo": 9,
    "UTC": 0,
}


def resolve_tz(name):
    if name is None:
        return timezone.utc
    key = str(name).strip()
    key = ALIASES.get(key.lower(), ALIASES.get(key, key))
    if key.upper() in ("UTC", "GMT", "Z"):
        return timezone.utc
    m = re.fullmatch(r"UTC([+-])(\d{1,2})(?::?(\d{2}))?", key, re.IGNORECASE)
    if m:
        sign = 1 if m.group(1) == "+" else -1
        hours = int(m.group(2))
        mins = int(m.group(3) or 0)
        return timezone(sign * timedelta(hours=hours, minutes=mins))
    if ZoneInfo is not None:
        try:
            return ZoneInfo(key)
        except Exception:
            pass
    if key in FIXED_OFFSETS:
        return timezone(timedelta(hours=FIXED_OFFSETS[key]))
    raise ValueError(f"不认识的时区：{name}（可用 Asia/Shanghai、UTC、UTC+8、Europe/London、America/New_York 等）")


def tz_name(name):
    key = str(name).strip()
    return ALIASES.get(key.lower(), ALIASES.get(key, key))


def parse_datetime(text, default_tz="Asia/Shanghai"):
    """解析常见日期时间写法，返回带时区的 datetime。"""
    s = str(text).strip()
    s = s.replace("年", "-").replace("月", "-").replace("日", " ")
    s = s.replace("/", "-")
    s = re.sub(r"\s+", " ", s).strip()
    # 纯日期
    fmts = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M",
    ]
    # 处理 ISO 带时区
    iso = s.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=resolve_tz(default_tz))
        return dt
    except ValueError:
        pass
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=resolve_tz(default_tz))
        except ValueError:
            continue
    raise ValueError(f"无法解析日期时间：{text}（支持 2026-12-13 10:30、2026/12/13、2026年12月13日 10:30 等）")


def parse_date(text):
    dt = parse_datetime(text)
    return dt.date()


def convert_tz(text, from_tz, to_tz):
    dt = parse_datetime(text, default_tz=from_tz)
    # 若输入本身带时区信息，from_tz 只作默认；无时区时已按 from_tz 解释
    return dt.astimezone(resolve_tz(to_tz))


def format_dt(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S %Z")


def timestamp_to_dt(ts, tz="Asia/Shanghai"):
    value = float(ts)
    # 毫秒级自动识别（> 1e11 视为毫秒）
    if abs(value) > 1e11:
        value = value / 1000.0
    return datetime.fromtimestamp(value, tz=resolve_tz(tz))


def dt_to_timestamp(text, tz="Asia/Shanghai", ms=False):
    dt = parse_datetime(text, default_tz=tz)
    ts = dt.timestamp()
    return int(ts * 1000) if ms else int(ts)


def parse_holidays(spec):
    """spec: 逗号分隔日期，或文件路径（每行一个日期，# 开头为注释）。"""
    holidays = set()
    if not spec:
        return holidays
    p = Path(spec)
    items = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                items.append(line.split()[0])
    else:
        items = [x.strip() for x in str(spec).split(",") if x.strip()]
    for item in items:
        holidays.add(parse_date(item))
    return holidays


def is_workday(d, holidays=None):
    holidays = holidays or set()
    return d.weekday() < 5 and d not in holidays


def count_workdays(start, end, holidays=None):
    """含首尾两端的工作日数；start>end 时返回负数方向的计数。"""
    holidays = holidays or set()
    if start > end:
        return -count_workdays(end, start, holidays)
    count = 0
    cur = start
    while cur <= end:
        if is_workday(cur, holidays):
            count += 1
        cur += timedelta(days=1)
    return count


def add_workdays(start, n, holidays=None):
    holidays = holidays or set()
    if n == 0:
        return start
    step = 1 if n > 0 else -1
    remaining = abs(n)
    cur = start
    while remaining > 0:
        cur += timedelta(days=step)
        if is_workday(cur, holidays):
            remaining -= 1
    return cur


def countdown_parts(target, now=None):
    now = now or datetime.now(tz=target.tzinfo)
    delta = target - now
    total_seconds = int(delta.total_seconds())
    past = total_seconds < 0
    total_seconds = abs(total_seconds)
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    return {"past": past, "days": days, "hours": hours, "minutes": minutes, "seconds": seconds}


def format_countdown(parts):
    core = f"{parts['days']} 天 {parts['hours']} 小时 {parts['minutes']} 分 {parts['seconds']} 秒"
    return f"已过期 {core}" if parts["past"] else f"还剩 {core}"


def main(argv=None):
    parser = argparse.ArgumentParser(description="时间工具：时区/时间戳/工作日/倒计时")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("convert", help="时区转换")
    p.add_argument("datetime", help='如 "2026-12-13 10:30"')
    p.add_argument("--from", dest="from_tz", default="Asia/Shanghai")
    p.add_argument("--to", dest="to_tz", default="UTC")

    p = sub.add_parser("ts2date", help="时间戳转日期")
    p.add_argument("timestamp")
    p.add_argument("--tz", default="Asia/Shanghai")

    p = sub.add_parser("date2ts", help="日期转时间戳")
    p.add_argument("datetime")
    p.add_argument("--tz", default="Asia/Shanghai")
    p.add_argument("--ms", action="store_true", help="输出毫秒")

    p = sub.add_parser("workdays", help="两日期之间工作日数（含首尾）")
    p.add_argument("start")
    p.add_argument("end")
    p.add_argument("--holidays", help="节假日：逗号分隔日期或文件路径")

    p = sub.add_parser("add-workdays", help="日期加 N 个工作日")
    p.add_argument("start")
    p.add_argument("n", type=int)
    p.add_argument("--holidays", help="节假日：逗号分隔日期或文件路径")

    p = sub.add_parser("countdown", help="倒计时到目标时间")
    p.add_argument("target")
    p.add_argument("--tz", default="Asia/Shanghai")
    p.add_argument("--now", help="指定当前时间（测试/复现用）")

    p = sub.add_parser("now", help="显示当前时间（多时区）")
    p.add_argument("--tz", default="Asia/Shanghai")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "convert":
            dt = convert_tz(args.datetime, args.from_tz, args.to_tz)
            src = parse_datetime(args.datetime, default_tz=args.from_tz)
            print(f"{tz_name(args.from_tz)}：{format_dt(src)}")
            print(f"{tz_name(args.to_tz)}：{format_dt(dt)}")
        elif args.cmd == "ts2date":
            dt = timestamp_to_dt(args.timestamp, tz=args.tz)
            print(format_dt(dt))
        elif args.cmd == "date2ts":
            print(dt_to_timestamp(args.datetime, tz=args.tz, ms=args.ms))
        elif args.cmd == "workdays":
            holidays = parse_holidays(args.holidays)
            start, end = parse_date(args.start), parse_date(args.end)
            n = count_workdays(start, end, holidays)
            total = abs((end - start).days) + 1
            print(f"{start} 至 {end}：共 {total} 天，工作日 {n} 天（已扣除周末与 {len(holidays)} 个节假日）")
        elif args.cmd == "add-workdays":
            holidays = parse_holidays(args.holidays)
            start = parse_date(args.start)
            result = add_workdays(start, args.n, holidays)
            print(f"{start} {'+' if args.n >= 0 else ''}{args.n} 个工作日 = {result}（{['周一','周二','周三','周四','周五','周六','周日'][result.weekday()]}）")
        elif args.cmd == "countdown":
            target = parse_datetime(args.target, default_tz=args.tz)
            now = parse_datetime(args.now, default_tz=args.tz) if args.now else datetime.now(tz=resolve_tz(args.tz))
            print(f"目标：{format_dt(target)}")
            print(format_countdown(countdown_parts(target, now)))
        elif args.cmd == "now":
            dt = datetime.now(tz=resolve_tz(args.tz))
            print(f"{tz_name(args.tz)}：{format_dt(dt)}")
            print(f"UTC：{format_dt(dt.astimezone(timezone.utc))}")
            print(f"时间戳：{int(dt.timestamp())}")
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
