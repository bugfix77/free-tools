#!/usr/bin/env python3
"""Git 小工具：仓库状态汇总 / 提交日志统计 / .gitignore 生成。

纯标准库实现，调用系统 git 命令读取仓库信息，只读不写仓库历史；
唯一写操作是 gitignore 子命令生成 .gitignore 文件（默认不覆盖已有文件）。
"""
import argparse
import subprocess
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path


def run_git(repo, *args, raw=False):
    """在 repo 目录执行 git 命令，返回 (退出码, 标准输出)。raw=True 时不裁剪首尾空白（porcelain 行首空格有语义）。"""
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return proc.returncode, proc.stdout if raw else proc.stdout.strip()


def ensure_repo(repo):
    code, _ = run_git(repo, "rev-parse", "--is-inside-work-tree")
    if code != 0:
        raise SystemExit(f"不是 Git 仓库（或 git 不可用）：{repo}")


def status_summary(repo):
    """仓库状态：当前分支、领先/落后远程、未提交变更分类、最近提交。"""
    ensure_repo(repo)
    _, branch = run_git(repo, "branch", "--show-current")
    branch = branch or "(detached HEAD)"
    _, porcelain = run_git(repo, "status", "--porcelain", raw=True)
    staged = modified = untracked = 0
    for line in porcelain.splitlines():
        if not line.strip():
            continue
        x, y = line[0], line[1] if len(line) > 1 else " "
        if x == "?" and y == "?":
            untracked += 1
        else:
            if x not in " ?":
                staged += 1
            if y not in " ?":
                modified += 1
    ahead = behind = None
    code, counts = run_git(repo, "rev-list", "--left-right", "--count", "HEAD...@{upstream}")
    if code == 0 and counts:
        parts = counts.split()
        if len(parts) == 2:
            ahead, behind = int(parts[0]), int(parts[1])
    _, recent = run_git(repo, "log", "-5", "--pretty=format:%h %ad %an %s", "--date=short")
    return {
        "branch": branch, "staged": staged, "modified": modified,
        "untracked": untracked, "ahead": ahead, "behind": behind,
        "recent": recent.splitlines() if recent else [],
    }


def cmd_status(args):
    s = status_summary(args.repo)
    print(f"# Git 仓库状态：{Path(args.repo).resolve()}")
    print(f"当前分支：{s['branch']}")
    if s["ahead"] is None:
        print("与远程关系：未设置上游分支（无远程跟踪）")
    else:
        print(f"与远程关系：领先 {s['ahead']} 个提交，落后 {s['behind']} 个提交")
    total = s["staged"] + s["modified"] + s["untracked"]
    print(f"未提交变更：共 {total} 项（已暂存 {s['staged']} / 已修改未暂存 {s['modified']} / 未跟踪 {s['untracked']}）")
    if total == 0:
        print("工作区干净 ✅")
    print("\n## 最近 5 次提交")
    if s["recent"]:
        for line in s["recent"]:
            print(f"- {line}")
    else:
        print("（暂无提交）")
    return 0


def log_stats(repo, since_days=None):
    """提交统计：总数、按作者、按周（ISO 周）、最近提交。"""
    ensure_repo(repo)
    args = ["log", "--pretty=format:%an%x09%ad", "--date=short"]
    if since_days:
        since = (datetime.now() - timedelta(days=since_days)).strftime("%Y-%m-%d")
        args.append(f"--since={since}")
    _, out = run_git(repo, *args)
    authors = Counter()
    weeks = Counter()
    total = 0
    for line in out.splitlines():
        if "\t" not in line:
            continue
        author, date_s = line.split("\t", 1)
        total += 1
        authors[author] += 1
        try:
            d = datetime.strptime(date_s.strip(), "%Y-%m-%d").date()
            iso = d.isocalendar()
            weeks[f"{iso[0]}-W{iso[1]:02d}"] += 1
        except ValueError:
            pass
    return {"total": total, "authors": authors, "weeks": weeks}


def cmd_log(args):
    st = log_stats(args.repo, args.since_days)
    scope = f"最近 {args.since_days} 天" if args.since_days else "全部历史"
    print(f"# 提交日志统计（{scope}）")
    print(f"提交总数：{st['total']}")
    print("\n## 按作者")
    if st["authors"]:
        for name, n in st["authors"].most_common(args.top):
            pct = n * 100 / st["total"] if st["total"] else 0
            print(f"- {name}：{n} 次（{pct:.1f}%）")
    else:
        print("（无提交记录）")
    print("\n## 按周")
    for week in sorted(st["weeks"]):
        print(f"- {week}：{st['weeks'][week]} 次")
    return 0


GITIGNORE_TEMPLATES = {
    "python": [
        "# Python", "__pycache__/", "*.py[cod]", "*.egg-info/", ".venv/", "venv/",
        ".pytest_cache/", ".mypy_cache/", ".env", "dist/", "build/",
    ],
    "node": [
        "# Node.js", "node_modules/", "npm-debug.log*", "yarn-error.log*",
        ".env", "dist/", "build/", ".next/", "coverage/",
    ],
    "general": [
        "# 通用", ".DS_Store", "Thumbs.db", "*.log", "*.tmp", ".idea/", ".vscode/",
        ".env", "*.bak", "*~",
    ],
    "data": [
        "# 数据文件（体积大/含隐私，勿提交）", "*.csv", "*.xlsx", "*.db", "*.sqlite3",
        "data/", "backups/", "*.zip",
    ],
}

ALIASES = {"py": "python", "js": "node", "javascript": "node", "common": "general"}


def build_gitignore(kinds):
    """按模板名拼 .gitignore 内容（去重保序），返回 (文本, 用到的模板列表)。"""
    lines, used = [], []
    for kind in kinds:
        key = ALIASES.get(kind.lower(), kind.lower())
        if key not in GITIGNORE_TEMPLATES:
            raise SystemExit(f"未知模板：{kind}（可选：{', '.join(GITIGNORE_TEMPLATES)}，别名 py/js/common）")
        if key in used:
            continue
        used.append(key)
        for line in GITIGNORE_TEMPLATES[key]:
            if line not in lines:
                lines.append(line)
        lines.append("")
    header = "# 由 77工作室 git_tools.py 生成，可按项目需要增删"
    return header + "\n\n" + "\n".join(lines).rstrip() + "\n", used


def cmd_gitignore(args):
    kinds = [k.strip() for k in args.kinds.split(",") if k.strip()]
    if not kinds:
        raise SystemExit("请至少指定一个模板，如 --kinds python,general")
    text, used = build_gitignore(kinds)
    target = Path(args.repo) / ".gitignore"
    if target.exists() and not args.force:
        print(f"已存在 {target}，未覆盖（确认要覆盖请加 --force）")
        print("--- 生成内容预览 ---")
        print(text)
        return 1
    target.write_text(text, encoding="utf-8")
    print(f"已写入 {target}（模板：{', '.join(used)}）")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Git 小工具：状态汇总 / 提交统计 / .gitignore 生成")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("status", help="仓库状态汇总")
    ps.add_argument("repo", nargs="?", default=".", help="仓库路径（默认当前目录）")
    ps.set_defaults(func=cmd_status)

    pl = sub.add_parser("log", help="提交日志统计（按作者/按周）")
    pl.add_argument("repo", nargs="?", default=".", help="仓库路径（默认当前目录）")
    pl.add_argument("--since-days", type=int, default=None, help="只统计最近 N 天")
    pl.add_argument("--top", type=int, default=10, help="作者排行显示前 N 名（默认 10）")
    pl.set_defaults(func=cmd_log)

    pg = sub.add_parser("gitignore", help="生成 .gitignore")
    pg.add_argument("repo", nargs="?", default=".", help="仓库路径（默认当前目录）")
    pg.add_argument("--kinds", default="python,general", help="模板，逗号分隔：python/node/general/data（默认 python,general）")
    pg.add_argument("--force", action="store_true", help="覆盖已有 .gitignore")
    pg.set_defaults(func=cmd_gitignore)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
