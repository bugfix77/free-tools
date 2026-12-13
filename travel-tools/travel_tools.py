#!/usr/bin/env python3
"""旅行小工具：行程清单生成、旅行预算估算（按天数/人数）、打包清单模板。

纯标准库。预算为估算参考（单价可调），实际花费以预订价格为准。
"""
import argparse
import math
import sys
from datetime import date, timedelta
from pathlib import Path

TIERS = {
    "经济": {"hotel": 200, "food": 100, "ticket": 50, "transport_day": 30},
    "舒适": {"hotel": 450, "food": 200, "ticket": 120, "transport_day": 60},
    "品质": {"hotel": 900, "food": 400, "ticket": 250, "transport_day": 120},
}

SLOTS_COMPACT = ["上午：核心景点（提前预约）", "下午：次要景点/街区漫步", "晚上：夜市/夜景 + 整理次日行程"]
SLOTS_RELAXED = ["上午：睡到自然醒，慢游一个景点", "下午：咖啡馆/公园放空", "晚上：当地特色晚餐"]


def build_itinerary(destination, days, start=None, style="休闲"):
    """生成逐日行程清单（模板，需按实际景点填充）。"""
    if days < 1:
        raise ValueError("天数至少 1 天")
    slots = SLOTS_COMPACT if style == "紧凑" else SLOTS_RELAXED
    out = [f"# {destination} {days} 天行程清单（{style}）", ""]
    out.append("## 出发前必办")
    out.extend(f"- [ ] {x}" for x in
               ["证件：身份证/护照有效期检查", "交通：往返票已订、接送方式确认",
                "住宿：酒店已订、入住时间确认", "保险：旅行险已买（按需）",
                "预订：热门景点/演出提前预约", "打包：对照打包清单逐项勾选"])
    out.append("")
    for i in range(days):
        day_label = f"第 {i + 1} 天"
        if start:
            d = start + timedelta(days=i)
            day_label += f"（{d.isoformat()} 周{'一二三四五六日'[d.weekday()]}）"
        out.append(f"## {day_label}")
        if i == 0:
            out.append("- [ ] 抵达：交通抵达 → 入住 → 周边熟悉")
        if i == days - 1 and days > 1:
            out.append("- [ ] 返程：退房 → 伴手礼 → 前往车站/机场（预留 2 小时）")
        out.extend(f"- [ ] {s}" for s in slots)
        out.append("- [ ] 当日花费记账、照片备份")
        out.append("")
    out.append("> 模板仅供规划参考，景点开放时间与预约规则以官方信息为准。")
    return "\n".join(out)


def estimate_budget(days, people, tier="舒适", transport_total=0, misc_pct=10):
    """预算估算：住宿按双人间、餐饮/门票/市内交通按人按天。"""
    if days < 1 or people < 1:
        raise ValueError("天数与人数至少为 1")
    if tier not in TIERS:
        raise ValueError(f"档位须为 {'/'.join(TIERS)}")
    p = TIERS[tier]
    nights = max(days - 1, 1) if days > 1 else 0
    rooms = math.ceil(people / 2)
    hotel = nights * rooms * p["hotel"]
    food = days * people * p["food"]
    tickets = days * people * p["ticket"]
    local = days * people * p["transport_day"]
    subtotal = transport_total + hotel + food + tickets + local
    misc = round(subtotal * misc_pct / 100)
    total = subtotal + misc
    return {
        "tier": tier, "days": days, "people": people, "nights": nights, "rooms": rooms,
        "transport": transport_total, "hotel": hotel, "food": food,
        "tickets": tickets, "local_transport": local, "misc": misc,
        "total": total, "per_person": round(total / people),
    }


def format_budget(b):
    rows = [
        ("大交通（往返）", b["transport"]),
        (f"住宿（{b['nights']}晚×{b['rooms']}间）", b["hotel"]),
        ("餐饮", b["food"]),
        ("门票/活动", b["tickets"]),
        ("市内交通", b["local_transport"]),
        ("杂费预留", b["misc"]),
    ]
    out = [f"# 旅行预算估算（{b['tier']}档 · {b['days']}天 · {b['people']}人）", "",
           "| 项目 | 金额（元） |", "|---|---|"]
    out.extend(f"| {k} | {v:,} |" for k, v in rows)
    out.append(f"| **总计** | **{b['total']:,}** |")
    out.append(f"| 人均 | {b['per_person']:,} |")
    out.append("")
    out.append("> 单价为估算默认值，实际以预订价格为准；大交通可用 --transport 填入真实票价。")
    return "\n".join(out)


PACKING_BASE = {
    "证件与钱": ["身份证/护照", "银行卡+少量现金", "交通票/酒店订单截图"],
    "电子": ["手机充电器", "充电宝", "数据线", "耳机"],
    "洗护": ["牙刷牙膏", "洗面奶", "防晒霜", "纸巾湿巾"],
    "药品": ["感冒药", "肠胃药", "创可贴", "个人常用药"],
    "其他": ["雨伞", "水杯", "塑料袋（装脏衣物）", "眼罩耳塞"],
}
SEASON_CLOTHES = {
    "春": ["薄外套", "长袖T恤", "长裤", "舒适步行鞋"],
    "夏": ["短袖", "短裤/裙子", "防晒衣", "凉鞋+步行鞋", "泳衣（按需）"],
    "秋": ["风衣/夹克", "针织衫", "长裤", "步行鞋"],
    "冬": ["羽绒服", "保暖内衣", "围巾手套", "防滑鞋", "暖宝宝"],
}
TYPE_EXTRAS = {
    "海边": ["泳衣", "沙滩巾", "防水袋", "墨镜"],
    "山地": ["登山鞋", "冲锋衣", "登山杖", "头灯"],
    "商务": ["正装", "皮鞋", "笔记本电脑", "名片"],
    "通用": [],
}


def build_packing(season="夏", days=3, trip_type="通用"):
    if season not in SEASON_CLOTHES:
        raise ValueError(f"季节须为 {'/'.join(SEASON_CLOTHES)}")
    if trip_type not in TYPE_EXTRAS:
        raise ValueError(f"类型须为 {'/'.join(TYPE_EXTRAS)}")
    clothes = list(SEASON_CLOTHES[season])
    clothes.append(f"内衣裤×{min(days, 7)}（按天数）")
    clothes.append(f"袜子×{min(days, 7)}")
    cats = dict(PACKING_BASE)
    cats["衣物"] = clothes
    if TYPE_EXTRAS[trip_type]:
        cats[f"{trip_type}专项"] = TYPE_EXTRAS[trip_type]
    out = [f"# 打包清单（{season}季 · {days}天 · {trip_type}）", ""]
    for cat, items in cats.items():
        out.append(f"## {cat}")
        out.extend(f"- [ ] {x}" for x in items)
        out.append("")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="旅行小工具：行程 / 预算 / 打包清单")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("itinerary", help="生成逐日行程清单")
    p.add_argument("--destination", required=True)
    p.add_argument("--days", type=int, required=True)
    p.add_argument("--start", help="出发日期 YYYY-MM-DD")
    p.add_argument("--style", default="休闲", choices=["休闲", "紧凑"])
    p.add_argument("-o", "--output")

    p = sub.add_parser("budget", help="旅行预算估算")
    p.add_argument("--days", type=int, required=True)
    p.add_argument("--people", type=int, default=1)
    p.add_argument("--tier", default="舒适", choices=list(TIERS))
    p.add_argument("--transport", type=int, default=0, help="大交通总价（元）")
    p.add_argument("--misc-pct", type=int, default=10)
    p.add_argument("-o", "--output")

    p = sub.add_parser("packing", help="打包清单模板")
    p.add_argument("--season", default="夏", choices=list(SEASON_CLOTHES))
    p.add_argument("--days", type=int, default=3)
    p.add_argument("--type", default="通用", choices=list(TYPE_EXTRAS))
    p.add_argument("-o", "--output")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "itinerary":
            start = date.fromisoformat(args.start) if args.start else None
            text = build_itinerary(args.destination, args.days, start, args.style)
        elif args.cmd == "budget":
            text = format_budget(estimate_budget(args.days, args.people, args.tier, args.transport, args.misc_pct))
        else:
            text = build_packing(args.season, args.days, args.type)
    except ValueError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 2
    print(text)
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
