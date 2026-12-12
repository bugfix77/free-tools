#!/usr/bin/env python3
"""文件整理工具：按扩展名/日期自动归类，带预览与撤销（77工作室免费工具）。

用法示例：
    python file_organizer.py ./下载文件夹              # 默认预览，只看不动
    python file_organizer.py ./下载文件夹 --apply      # 真正移动
    python file_organizer.py ./照片 --by date --apply  # 按年月归类
    python file_organizer.py undo ./下载文件夹          # 按日志撤销上次整理

安全设计：
- 默认预览模式：列出每个文件将去哪，不移动任何文件；加 --apply 才执行。
- 绝不覆盖：目标已有同名文件时自动加 (1)(2) 后缀。
- 每次执行写撤销日志（organize_log.json），undo 可一键恢复原位。
- 只整理目标文件夹第一层文件，不动子文件夹、不动隐藏文件。
纯标准库，纯本地运行。
"""
import argparse
import json
import os
import shutil
import sys
from datetime import datetime

LOG_NAME = "organize_log.json"

CATEGORIES = {
    "图片": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".svg", ".heic", ".tiff"},
    "文档": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".pages"},
    "表格": {".xls", ".xlsx", ".csv", ".tsv", ".ods"},
    "演示": {".ppt", ".pptx", ".key"},
    "视频": {".mp4", ".mov", ".mkv", ".avi", ".webm", ".flv"},
    "音频": {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"},
    "压缩包": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "代码": {".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".go", ".json"},
    "安装包": {".exe", ".dmg", ".msi", ".pkg", ".deb", ".apk"},
}
EXT_TO_CAT = {ext: cat for cat, exts in CATEGORIES.items() for ext in exts}


def category_for(name, by="ext", mtime=None):
    """算出文件应归入的子文件夹名。"""
    if by == "date":
        dt = datetime.fromtimestamp(mtime if mtime is not None else 0)
        return dt.strftime("%Y-%m")
    ext = os.path.splitext(name)[1].lower()
    return EXT_TO_CAT.get(ext, "其他")


def plan_moves(folder, by="ext"):
    """生成移动计划 [(源路径, 目标路径)]，处理同名冲突（加后缀，绝不覆盖）。"""
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"文件夹不存在：{folder}")
    plan = []
    taken = set()
    for name in sorted(os.listdir(folder)):
        src = os.path.join(folder, name)
        if not os.path.isfile(src) or name.startswith(".") or name == LOG_NAME:
            continue
        cat = category_for(name, by, os.path.getmtime(src))
        dst = os.path.join(folder, cat, name)
        if os.path.abspath(dst) == os.path.abspath(src):
            continue
        base, ext = os.path.splitext(dst)
        candidate, n = dst, 1
        while candidate in taken or os.path.exists(candidate):
            candidate = f"{base} ({n}){ext}"
            n += 1
        taken.add(candidate)
        plan.append((src, candidate))
    return plan


def apply_moves(plan, folder):
    """执行移动并写撤销日志。返回日志路径。"""
    done = []
    for src, dst in plan:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        done.append({"from": os.path.abspath(src), "to": os.path.abspath(dst)})
    log_path = os.path.join(folder, LOG_NAME)
    history = []
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as f:
            history = json.load(f)
    history.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "moves": done})
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    return log_path


def undo_last(folder):
    """撤销最近一次整理：把文件移回原位。返回恢复个数。"""
    log_path = os.path.join(folder, LOG_NAME)
    if not os.path.exists(log_path):
        raise FileNotFoundError("没找到撤销日志（还没执行过整理？）")
    with open(log_path, encoding="utf-8") as f:
        history = json.load(f)
    if not history:
        raise ValueError("撤销日志是空的")
    last = history.pop()
    restored = 0
    for move in reversed(last["moves"]):
        src, dst = move["to"], move["from"]
        if os.path.exists(src) and not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
            restored += 1
    # 清掉变空的分类文件夹
    for move in last["moves"]:
        d = os.path.dirname(move["to"])
        if os.path.isdir(d) and not os.listdir(d):
            os.rmdir(d)
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    return restored


def cmd_organize(args):
    try:
        plan = plan_moves(args.folder, args.by)
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    if not plan:
        print("没有需要整理的文件")
        return 0
    by_cat = {}
    for src, dst in plan:
        by_cat.setdefault(os.path.basename(os.path.dirname(dst)), []).append(
            os.path.basename(src))
    mode = "执行" if args.apply else "预览（加 --apply 才真正移动）"
    print(f"{mode}：共 {len(plan)} 个文件")
    for cat, names in sorted(by_cat.items()):
        print(f"  [{cat}] {len(names)} 个：{', '.join(names[:5])}"
              + (" …" if len(names) > 5 else ""))
    if args.apply:
        log_path = apply_moves(plan, args.folder)
        print(f"整理完成。撤销日志：{log_path}（undo 可恢复）")
    return 0


def cmd_undo(args):
    try:
        n = undo_last(args.folder)
    except (FileNotFoundError, ValueError) as e:
        print(e, file=sys.stderr)
        return 1
    print(f"已撤销，恢复 {n} 个文件到原位")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="文件整理工具：按扩展名/日期归类，带预览与撤销（77工作室免费工具）")
    sub = p.add_subparsers(dest="cmd")
    # organize 为默认命令：第一个参数不是 undo 时按整理处理
    p_org = sub.add_parser("organize", help="整理文件夹（默认命令）")
    p_org.add_argument("folder", help="要整理的文件夹")
    p_org.add_argument("--by", choices=("ext", "date"), default="ext",
                       help="按扩展名分类（默认）或按年月归类")
    p_org.add_argument("--apply", action="store_true", help="真正移动（默认只预览）")
    p_org.set_defaults(func=cmd_organize)
    p_undo = sub.add_parser("undo", help="撤销最近一次整理")
    p_undo.add_argument("folder", help="整理过的文件夹")
    p_undo.set_defaults(func=cmd_undo)

    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("organize", "undo", "-h", "--help"):
        argv.insert(0, "organize")
    args = p.parse_args(argv)
    if not hasattr(args, "func"):
        p.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
