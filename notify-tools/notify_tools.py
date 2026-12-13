#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
notify_tools.py — 提醒工具（77工作室免费工具）

本地定时提醒 + 待办清单管理 + 提醒日志。纯标准库，数据存一个 JSON 文件。

用法：
    python notify_tools.py add "交周报" --at "2026-12-14 09:00"
    python notify_tools.py add "喝水" --at "+30m" --repeat daily
    python notify_tools.py add "开会" --at "09:00"          # 今天9点（已过则明天）
    python notify_tools.py todo add "整理发票" --priority 高
    python notify_tools.py list                            # 提醒+待办一览
    python notify_tools.py check                           # 检查到期提醒（适合配定时任务）
    python notify_tools.py run                             # 常驻运行，到点打印提醒
    python notify_tools.py done 3                          # 标记完成（提醒或待办）
    python notify_tools.py log                             # 查看提醒日志

时间写法：2026-12-14 09:00 / 09:00 / +30m / +2h / +1d / 明天09:00。
重复：--repeat daily（每天）/ weekly（每周）。到期后自动排下一次。
提醒触发时写日志；系统有 notify-send 时还会弹桌面通知（没有则只打印）。
数据文件默认 notify_data.json（当前目录），可用 --file 指定；日志同目录 notify_log.jsonl。
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

FMT = "%Y-%m-%d %H:%M"


def parse_time(text, now=None):
    now = now or datetime.now()
    text = text.strip()
    if text.startswith("+"):
        m = re.fullmatch(r"\+(\d+)([mhd])", text)
        if not m:
            raise ValueError(f"相对时间写法应为 +30m/+2h/+1d：{text}")
        n, unit = int(m.group(1)), m.group(2)
        delta = {"m": timedelta(minutes=n), "h": timedelta(hours=n),
                 "d": timedelta(days=n)}[unit]
        return now + delta
    if text.startswith("明天"):
        rest = text[2:].strip()
        t = datetime.strptime(rest, "%H:%M")
        base = now + timedelta(days=1)
        return base.replace(hour=t.hour, minute=t.minute, second=0,
                            microsecond=0)
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    try:
        t = datetime.strptime(text, "%H:%M")
    except ValueError:
        raise ValueError(
            f"无法识别的时间：{text}（支持 2026-12-14 09:00 / 09:00 / +30m / 明天09:00）")
    candidate = now.replace(hour=t.hour, minute=t.minute, second=0,
                            microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.log_path = self.path.with_name(self.path.stem + "_log.jsonl")
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.data = {"next_id": 1, "items": []}

    def save(self):
        self.path.write_text(
            json.dumps(self.data, ensure_ascii=False, indent=2),
            encoding="utf-8")

    def add_reminder(self, text, when, repeat=None):
        item = {"id": self.data["next_id"], "type": "reminder",
                "text": text, "at": when.strftime(FMT),
                "repeat": repeat, "done": False,
                "created": datetime.now().strftime(FMT)}
        self.data["next_id"] += 1
        self.data["items"].append(item)
        self.save()
        return item

    def add_todo(self, text, priority="中"):
        item = {"id": self.data["next_id"], "type": "todo",
                "text": text, "priority": priority, "done": False,
                "created": datetime.now().strftime(FMT)}
        self.data["next_id"] += 1
        self.data["items"].append(item)
        self.save()
        return item

    def find(self, item_id):
        for item in self.data["items"]:
            if item["id"] == item_id:
                return item
        return None

    def mark_done(self, item_id):
        item = self.find(item_id)
        if item is None:
            return None
        item["done"] = True
        self.save()
        return item

    def delete(self, item_id):
        item = self.find(item_id)
        if item is None:
            return None
        self.data["items"].remove(item)
        self.save()
        return item

    def due_reminders(self, now=None):
        now = now or datetime.now()
        due = []
        for item in self.data["items"]:
            if item["type"] != "reminder" or item["done"]:
                continue
            if datetime.strptime(item["at"], FMT) <= now:
                due.append(item)
        return due

    def fire(self, item, now=None):
        """触发一条提醒：写日志；重复的排下一次，一次性的标记完成。"""
        now = now or datetime.now()
        entry = {"time": now.strftime(FMT), "id": item["id"],
                 "text": item["text"], "scheduled": item["at"]}
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        if item.get("repeat") == "daily":
            nxt = datetime.strptime(item["at"], FMT) + timedelta(days=1)
            while nxt <= now:
                nxt += timedelta(days=1)
            item["at"] = nxt.strftime(FMT)
        elif item.get("repeat") == "weekly":
            nxt = datetime.strptime(item["at"], FMT) + timedelta(weeks=1)
            while nxt <= now:
                nxt += timedelta(weeks=1)
            item["at"] = nxt.strftime(FMT)
        else:
            item["done"] = True
        self.save()
        return entry

    def read_log(self, limit=20):
        if not self.log_path.exists():
            return []
        lines = self.log_path.read_text(encoding="utf-8").strip().splitlines()
        return [json.loads(l) for l in lines[-limit:] if l.strip()]


def notify_desktop(text):
    if shutil.which("notify-send"):
        try:
            subprocess.run(["notify-send", "77提醒", text],
                           timeout=5, check=False)
            return True
        except Exception:
            return False
    return False


def _now_arg(args):
    if getattr(args, "now", None):
        return datetime.strptime(args.now, FMT)
    return datetime.now()


def cmd_add(args):
    store = Store(args.file)
    when = parse_time(args.at, now=_now_arg(args))
    item = store.add_reminder(args.text, when, repeat=args.repeat)
    rep = f"（{args.repeat} 重复）" if args.repeat else ""
    print(f"提醒 #{item['id']} 已添加：{when.strftime(FMT)} {args.text}{rep}")
    return 0


def cmd_todo_add(args):
    store = Store(args.file)
    item = store.add_todo(args.text, priority=args.priority)
    print(f"待办 #{item['id']} 已添加：[{args.priority}] {args.text}")
    return 0


def cmd_list(args):
    store = Store(args.file)
    now = _now_arg(args)
    reminders = [i for i in store.data["items"]
                 if i["type"] == "reminder" and not i["done"]]
    todos = [i for i in store.data["items"]
             if i["type"] == "todo" and not i["done"]]
    print("【提醒】")
    if not reminders:
        print("  （无）")
    for i in sorted(reminders, key=lambda x: x["at"]):
        overdue = " ⚠已到期" if datetime.strptime(i["at"], FMT) <= now else ""
        rep = f"（{i['repeat']}）" if i.get("repeat") else ""
        print(f"  #{i['id']} {i['at']} {i['text']}{rep}{overdue}")
    print("【待办】")
    if not todos:
        print("  （无）")
    order = {"高": 0, "中": 1, "低": 2}
    for i in sorted(todos, key=lambda x: order.get(x.get("priority", "中"), 1)):
        print(f"  #{i['id']} [{i.get('priority', '中')}] {i['text']}")
    return 0


def cmd_done(args):
    store = Store(args.file)
    item = store.mark_done(args.id)
    if item is None:
        print(f"找不到 #{args.id}", file=sys.stderr)
        return 1
    print(f"#{args.id} 已完成：{item['text']}")
    return 0


def cmd_del(args):
    store = Store(args.file)
    item = store.delete(args.id)
    if item is None:
        print(f"找不到 #{args.id}", file=sys.stderr)
        return 1
    print(f"#{args.id} 已删除：{item['text']}")
    return 0


def cmd_check(args):
    store = Store(args.file)
    now = _now_arg(args)
    due = store.due_reminders(now)
    if not due:
        print("没有到期提醒")
        return 0
    for item in due:
        scheduled = item["at"]
        store.fire(item, now)
        print(f"⏰ 提醒：{item['text']}（原定 {scheduled}）")
        if not args.no_desktop:
            notify_desktop(item["text"])
    return 0


def cmd_run(args):
    store = Store(args.file)
    print(f"提醒守护运行中，每 {args.interval} 秒检查一次（Ctrl+C 停止）")
    try:
        while True:
            now = _now_arg(args) if args.now else datetime.now()
            for item in store.due_reminders(now):
                store.fire(item, now)
                print(f"⏰ [{now.strftime(FMT)}] 提醒：{item['text']}",
                      flush=True)
                if not args.no_desktop:
                    notify_desktop(item["text"])
            if args.once:
                break
            time.sleep(args.interval)
            store = Store(args.file)
    except KeyboardInterrupt:
        print("\n已停止")
    return 0


def cmd_log(args):
    store = Store(args.file)
    entries = store.read_log(limit=args.limit)
    if not entries:
        print("暂无提醒日志")
        return 0
    for e in entries:
        print(f"{e['time']}  #{e['id']} {e['text']}（原定 {e['scheduled']}）")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="本地提醒+待办工具")
    parser.add_argument("--file", default="notify_data.json",
                        help="数据文件路径（默认 notify_data.json）")
    parser.add_argument("--now",
                        help="指定当前时间（测试用，格式 2026-12-13 10:00）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add", help="添加提醒")
    p.add_argument("text")
    p.add_argument("--at", required=True,
                   help="时间：2026-12-14 09:00 / 09:00 / +30m / 明天09:00")
    p.add_argument("--repeat", choices=["daily", "weekly"], help="重复周期")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("todo", help="待办管理")
    todo_sub = p.add_subparsers(dest="todo_cmd", required=True)
    pt = todo_sub.add_parser("add", help="添加待办")
    pt.add_argument("text")
    pt.add_argument("--priority", choices=["高", "中", "低"], default="中")
    pt.set_defaults(func=cmd_todo_add)

    p = sub.add_parser("list", help="提醒+待办一览")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("done", help="标记完成")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("del", help="删除")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_del)

    p = sub.add_parser("check", help="检查并触发到期提醒")
    p.add_argument("--no-desktop", action="store_true", help="不弹桌面通知")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("run", help="常驻运行，到点提醒")
    p.add_argument("--interval", type=int, default=30, help="检查间隔秒数")
    p.add_argument("--once", action="store_true", help="只检查一轮就退出（测试用）")
    p.add_argument("--no-desktop", action="store_true", help="不弹桌面通知")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("log", help="查看提醒日志")
    p.add_argument("--limit", type=int, default=20)
    p.set_defaults(func=cmd_log)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as e:
        print(f"出错：{e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
