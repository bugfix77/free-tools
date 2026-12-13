#!/usr/bin/env python3
"""任务管理工具：本地待办（优先级/截止日）、番茄钟记录、周报生成。纯标准库。

用法示例：
  python task_tools.py add "交周报" --priority 高 --due 2026-12-18
  python task_tools.py list
  python task_tools.py done 1
  python task_tools.py pomodoro --task 1 --minutes 25
  python task_tools.py weekly
数据存单个 JSON（默认 tasks.json，--file 可指定），纯本地不联网。
"""
import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

PRIORITY_MAP = {"高": "high", "中": "med", "低": "low",
                "high": "high", "med": "med", "medium": "med", "low": "low",
                "h": "high", "m": "med", "l": "low"}
PRIORITY_LABEL = {"high": "高", "med": "中", "low": "低"}
PRIORITY_ORDER = {"high": 0, "med": 1, "low": 2}


def load_store(path):
    p = Path(path)
    if not p.exists():
        return {"next_id": 1, "tasks": [], "pomodoros": []}
    data = json.loads(p.read_text(encoding="utf-8"))
    data.setdefault("next_id", 1)
    data.setdefault("tasks", [])
    data.setdefault("pomodoros", [])
    return data


def save_store(path, store):
    Path(path).write_text(json.dumps(store, ensure_ascii=False, indent=2),
                           encoding="utf-8")


def _parse_date(s):
    return datetime.strptime(s, "%Y-%m-%d").date()


def _today(args):
    if getattr(args, "today", None):
        return _parse_date(args.today)
    return date.today()


def add_task(store, title, priority="med", due=None, tag=None, today=None):
    prio = PRIORITY_MAP.get(str(priority).strip().lower()) or PRIORITY_MAP.get(str(priority).strip())
    if prio is None:
        raise ValueError(f"优先级只能是 高/中/低，收到：{priority}")
    due_str = None
    if due:
        due_str = _parse_date(due).isoformat()
    task = {
        "id": store["next_id"], "title": title, "priority": prio,
        "due": due_str, "tag": tag or "", "status": "open",
        "created": (today or date.today()).isoformat(), "done_at": None,
    }
    store["next_id"] += 1
    store["tasks"].append(task)
    return task


def find_task(store, task_id):
    for t in store["tasks"]:
        if t["id"] == task_id:
            return t
    return None


def sort_tasks(tasks):
    def key(t):
        due = t["due"] or "9999-12-31"
        return (PRIORITY_ORDER[t["priority"]], due, t["id"])
    return sorted(tasks, key=key)


def add_pomodoro(store, minutes=25, task_id=None, at=None, today=None):
    if minutes <= 0:
        raise ValueError("番茄钟分钟数必须为正数")
    when = at or (today or date.today()).isoformat()
    rec = {"minutes": int(minutes), "task_id": task_id, "date": when[:10]}
    store["pomodoros"].append(rec)
    return rec


def weekly_report(store, today):
    """生成周报数据：本周完成、番茄钟、逾期未完成、未来7天到期。周一为一周开始。"""
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    done_week = []
    overdue = []
    upcoming = []
    for t in store["tasks"]:
        if t["status"] == "done" and t["done_at"]:
            d = _parse_date(t["done_at"][:10])
            if monday <= d <= sunday:
                done_week.append(t)
        if t["status"] == "open":
            if t["due"] and _parse_date(t["due"]) < today:
                overdue.append(t)
            elif t["due"] and today <= _parse_date(t["due"]) <= today + timedelta(days=7):
                upcoming.append(t)
    pomos = [p for p in store["pomodoros"]
             if monday <= _parse_date(p["date"][:10]) <= sunday]
    return {
        "monday": monday, "sunday": sunday,
        "done": sort_tasks(done_week),
        "overdue": sort_tasks(overdue),
        "upcoming": sort_tasks(upcoming),
        "pomodoro_count": len(pomos),
        "pomodoro_minutes": sum(p["minutes"] for p in pomos),
        "open_count": sum(1 for t in store["tasks"] if t["status"] == "open"),
    }


def _task_line(t, today):
    mark = "✓" if t["status"] == "done" else "○"
    due = t["due"] or "无截止日"
    warn = ""
    if t["status"] == "open" and t["due"] and _parse_date(t["due"]) < today:
        warn = " ⚠已逾期"
    tag = f" #{t['tag']}" if t["tag"] else ""
    return f"{mark} [{t['id']}] [{PRIORITY_LABEL[t['priority']]}] {t['title']}（截止 {due}）{tag}{warn}"


def cmd_add(args):
    store = load_store(args.file)
    task = add_task(store, args.title, args.priority, args.due, args.tag, _today(args))
    save_store(args.file, store)
    print(f"已添加 {_task_line(task, _today(args))}")
    return 0


def cmd_list(args):
    store = load_store(args.file)
    today = _today(args)
    tasks = store["tasks"]
    if args.status == "open":
        tasks = [t for t in tasks if t["status"] == "open"]
    elif args.status == "done":
        tasks = [t for t in tasks if t["status"] == "done"]
    if args.tag:
        tasks = [t for t in tasks if t["tag"] == args.tag]
    tasks = sort_tasks(tasks)
    if not tasks:
        print("没有符合条件的任务")
        return 0
    for t in tasks:
        print(_task_line(t, today))
    return 0


def cmd_done(args):
    store = load_store(args.file)
    task = find_task(store, args.id)
    if task is None:
        print(f"找不到任务 {args.id}", file=sys.stderr)
        return 2
    task["status"] = "done"
    task["done_at"] = _today(args).isoformat()
    save_store(args.file, store)
    print(f"已完成 [{task['id']}] {task['title']}")
    return 0


def cmd_del(args):
    store = load_store(args.file)
    task = find_task(store, args.id)
    if task is None:
        print(f"找不到任务 {args.id}", file=sys.stderr)
        return 2
    store["tasks"] = [t for t in store["tasks"] if t["id"] != args.id]
    save_store(args.file, store)
    print(f"已删除 [{task['id']}] {task['title']}")
    return 0


def cmd_pomodoro(args):
    store = load_store(args.file)
    if args.task is not None and find_task(store, args.task) is None:
        print(f"找不到任务 {args.task}", file=sys.stderr)
        return 2
    rec = add_pomodoro(store, args.minutes, args.task, args.at, _today(args))
    save_store(args.file, store)
    link = f"（任务 {rec['task_id']}）" if rec["task_id"] else ""
    print(f"已记录番茄钟 {rec['minutes']} 分钟{link}，日期 {rec['date']}")
    return 0


def cmd_weekly(args):
    store = load_store(args.file)
    today = _today(args)
    r = weekly_report(store, today)
    lines = [f"# 周报（{r['monday'].isoformat()} ~ {r['sunday'].isoformat()}）", "",
             f"- 本周完成 {len(r['done'])} 项",
             f"- 番茄钟 {r['pomodoro_count']} 个，共 {r['pomodoro_minutes']} 分钟",
             f"- 未完成共 {r['open_count']} 项（其中逾期 {len(r['overdue'])} 项）", ""]
    lines.append("## 本周完成")
    lines += [f"- [{t['id']}] {t['title']}" for t in r["done"]] or ["- （无）"]
    lines += ["", "## 逾期未完成"]
    lines += [f"- [{t['id']}] {t['title']}（截止 {t['due']}）" for t in r["overdue"]] or ["- （无）"]
    lines += ["", "## 未来 7 天到期"]
    lines += [f"- [{t['id']}] {t['title']}（截止 {t['due']}）" for t in r["upcoming"]] or ["- （无）"]
    text = "\n".join(lines) + "\n"
    print(text, end="")
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"周报已写入 {args.output}", file=sys.stderr)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="任务管理工具：待办/番茄钟/周报")
    p.add_argument("--file", default="tasks.json", help="数据文件（默认 tasks.json）")
    p.add_argument("--today", help="以哪天为今天（测试/复现用，如 2026-12-13）")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="添加任务")
    a.add_argument("title")
    a.add_argument("--priority", default="中", help="高/中/低（默认中）")
    a.add_argument("--due", help="截止日期，如 2026-12-18")
    a.add_argument("--tag", help="标签")
    a.set_defaults(func=cmd_add)
    a = sub.add_parser("list", help="列出任务")
    a.add_argument("--status", choices=["open", "done", "all"], default="open")
    a.add_argument("--tag")
    a.set_defaults(func=cmd_list)
    a = sub.add_parser("done", help="标记完成")
    a.add_argument("id", type=int)
    a.set_defaults(func=cmd_done)
    a = sub.add_parser("del", help="删除任务")
    a.add_argument("id", type=int)
    a.set_defaults(func=cmd_del)
    a = sub.add_parser("pomodoro", help="记录一个番茄钟")
    a.add_argument("--minutes", type=int, default=25)
    a.add_argument("--task", type=int, help="关联任务编号")
    a.add_argument("--at", help="日期（默认今天）")
    a.set_defaults(func=cmd_pomodoro)
    a = sub.add_parser("weekly", help="生成周报")
    a.add_argument("-o", "--output")
    a.set_defaults(func=cmd_weekly)
    args = p.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
