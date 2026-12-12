#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
batch_rename.py — 文件批量重命名小工具（77工作室免费工具）

功能：
  按「前缀 + 序号」或「前缀 + 日期 + 序号」批量重命名文件夹里的文件，
  比如把 IMG_001.jpg、IMG_002.jpg ... 改成 产品图_001.jpg、产品图_002.jpg。
  - 预览模式（--dry-run）：只打印改名计划，不动任何文件
  - 撤销日志：每次改名生成 JSON 日志，可用 --undo 一键还原
  - 防冲突：目标文件名已存在时自动跳过并报告，绝不覆盖

用法：
  # 先预览
  python batch_rename.py D:\\照片 --prefix 产品图 --dry-run
  # 确认后执行
  python batch_rename.py D:\\照片 --prefix 产品图
  # 带日期：产品图_20260112_001.jpg
  python batch_rename.py D:\\照片 --prefix 产品图 --date
  # 只改某种扩展名、序号从 10 开始、4 位数
  python batch_rename.py D:\\照片 --prefix 产品图 --ext .jpg --start 10 --digits 4
  # 撤销上一次改名
  python batch_rename.py --undo rename_log_20260112_153000.json

77工作室：Python/JS Bug修复、Excel数据处理、脚本自动化，交付含测试与根因说明。
GitHub 作品集：https://github.com/bugfix77
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# 非法文件名字符（Windows 为准，跨平台都避开）
_ILLEGAL_CHARS = '<>:"/\\|?*'


def sanitize_prefix(prefix):
    """去掉前缀里的非法文件名字符。"""
    cleaned = "".join(c for c in prefix if c not in _ILLEGAL_CHARS).strip()
    if not cleaned:
        raise ValueError("前缀为空或只含非法字符")
    return cleaned


def plan_renames(directory, prefix, start=1, digits=3, use_date=False,
                 ext_filter=None, date_str=None):
    """生成改名计划：[(原路径, 新路径), ...]，不执行。

    - 只处理文件（不含子文件夹），按文件名排序保证顺序稳定
    - ext_filter: 如 '.jpg'，只处理该扩展名（大小写不敏感）
    - use_date: 新名带日期，格式 前缀_YYYYMMDD_序号
    - date_str: 指定日期字符串（默认今天），方便测试
    - 与目标同名（已是目标名）的文件跳过；目标已被其他文件占用时跳过并记录
    返回 (plan, skipped) —— skipped 为 [(原路径, 原因), ...]
    """
    directory = Path(directory)
    prefix = sanitize_prefix(prefix)
    if date_str is None:
        date_str = datetime.now().strftime("%Y%m%d")

    files = sorted(
        (p for p in directory.iterdir() if p.is_file()),
        key=lambda p: p.name.lower(),
    )
    if ext_filter:
        ext_filter = ext_filter.lower()
        if not ext_filter.startswith("."):
            ext_filter = "." + ext_filter
        files = [p for p in files if p.suffix.lower() == ext_filter]

    existing_names = {p.name for p in directory.iterdir()}
    source_names = {p.name for p in files}
    plan = []
    skipped = []
    taken = set()  # 已被计划占用、或被「已是目标名」文件占住的名字
    seq = start
    for src in files:
        stem = f"{prefix}_{date_str}_{seq:0{digits}d}" if use_date else f"{prefix}_{seq:0{digits}d}"
        dst = directory / f"{stem}{src.suffix.lower()}"
        seq += 1
        if dst == src:
            taken.add(dst.name)
            skipped.append((src, "已是目标文件名"))
            continue
        if dst.name in taken:
            skipped.append((src, "目标名与计划内其他文件冲突"))
            continue
        # 目标名被「不在改名集合内」的文件/文件夹占用才算冲突；
        # 占用者本身也在改名集合内时，两阶段改名会先把它挪走，不冲突。
        if dst.name in existing_names and dst.name not in source_names:
            skipped.append((src, f"目标文件已存在：{dst.name}"))
            continue
        taken.add(dst.name)
        plan.append((src, dst))
    return plan, skipped


def apply_renames(plan, log_path=None):
    """执行改名计划，写撤销日志。返回 (成功数, 失败列表)。

    两阶段改名：先改到临时名，再改到目标名，避免 A→B、B→C 链式冲突。
    """
    done = []
    failed = []
    # 阶段1：全部改到临时名
    temp_map = []
    for i, (src, dst) in enumerate(plan):
        tmp = src.with_name(f".__rename_tmp_{i}{src.suffix}")
        try:
            src.rename(tmp)
            temp_map.append((tmp, dst, src))
        except OSError as e:
            failed.append((src, str(e)))
    # 阶段2：临时名改到目标名
    for tmp, dst, src in temp_map:
        try:
            tmp.rename(dst)
            done.append({"from": str(src), "to": str(dst)})
        except OSError as e:
            failed.append((src, str(e)))
            try:
                tmp.rename(src)  # 回滚
            except OSError:
                pass

    if log_path is None:
        log_path = Path(f"rename_log_{datetime.now():%Y%m%d_%H%M%S}.json")
    log = {
        "tool": "batch_rename.py (77工作室)",
        "time": datetime.now().isoformat(timespec="seconds"),
        "renames": done,
    }
    Path(log_path).write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    return done, failed, Path(log_path)


def undo_renames(log_path):
    """按日志撤销改名。返回 (还原数, 失败列表)。"""
    log = json.loads(Path(log_path).read_text(encoding="utf-8"))
    done = 0
    failed = []
    for item in reversed(log.get("renames", [])):
        cur, orig = Path(item["to"]), Path(item["from"])
        if not cur.exists():
            failed.append((cur, "文件不存在，可能已被移动"))
            continue
        if orig.exists():
            failed.append((cur, f"原位置已有文件：{orig.name}，未覆盖"))
            continue
        try:
            cur.rename(orig)
            done += 1
        except OSError as e:
            failed.append((cur, str(e)))
    return done, failed


# ---------------------------------------------------------------------------
# 命令行入口
# ---------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="文件批量重命名：前缀+序号/日期，支持预览与撤销。"
    )
    parser.add_argument("directory", nargs="?", help="要处理的文件夹路径")
    parser.add_argument("--prefix", help="新文件名前缀，如：产品图")
    parser.add_argument("--start", type=int, default=1, help="序号起始值（默认 1）")
    parser.add_argument("--digits", type=int, default=3, help="序号位数（默认 3）")
    parser.add_argument("--date", action="store_true", help="新名带日期：前缀_YYYYMMDD_序号")
    parser.add_argument("--ext", help="只处理该扩展名，如 .jpg")
    parser.add_argument("--dry-run", action="store_true", help="预览模式：只打印计划，不改名")
    parser.add_argument("--undo", help="按撤销日志还原改名（传日志 JSON 路径）")
    parser.add_argument("--log", help="撤销日志输出路径（默认：当前目录 rename_log_时间.json）")
    args = parser.parse_args(argv)

    if args.undo:
        if not Path(args.undo).exists():
            print(f"日志文件不存在：{args.undo}", file=sys.stderr)
            return 1
        done, failed = undo_renames(args.undo)
        print(f"已还原 {done} 个文件")
        for p, reason in failed:
            print(f"  未还原：{p.name}（{reason}）")
        return 0 if not failed else 1

    if not args.directory or not args.prefix:
        parser.error("需要提供文件夹路径和 --prefix（撤销模式用 --undo）")
    directory = Path(args.directory)
    if not directory.is_dir():
        print(f"文件夹不存在：{directory}", file=sys.stderr)
        return 1

    try:
        plan, skipped = plan_renames(
            directory, args.prefix, start=args.start, digits=args.digits,
            use_date=args.date, ext_filter=args.ext,
        )
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1

    if not plan:
        print("没有需要改名的文件。")
        for p, reason in skipped:
            print(f"  跳过：{p.name}（{reason}）")
        return 0

    print(f"改名计划（共 {len(plan)} 个）：")
    for src, dst in plan:
        print(f"  {src.name}  →  {dst.name}")
    for p, reason in skipped:
        print(f"  跳过：{p.name}（{reason}）")

    if args.dry_run:
        print("\n预览模式，未做任何修改。去掉 --dry-run 即可执行。")
        return 0

    done, failed, log_path = apply_renames(plan, log_path=args.log)
    print(f"\n已改名 {len(done)} 个文件")
    for p, reason in failed:
        print(f"  失败：{p.name}（{reason}）")
    print(f"撤销日志 → {log_path}（用 --undo {log_path} 可还原）")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
