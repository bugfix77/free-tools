#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文件夹同步备份工具（77工作室免费工具，纯标准库）。

功能：
- 增量同步：只复制新增/变更文件（按大小+修改时间初筛，哈希确认）
- 删除镜像（可选）：源已删除的文件同步删除目标副本（--mirror）
- dry-run 预览：先看计划再执行
- 同步日志与冲突报告（目标文件比源更新时默认跳过并报告）

用法示例：
    python folder_sync.py D:\\资料 E:\\备份\\资料 --dry-run
    python folder_sync.py ./docs ./backup --mirror
"""

import argparse
import hashlib
import os
import shutil
import sys
import time

CHUNK = 1024 * 1024


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def scan(root):
    """扫描目录，返回 {相对路径: (大小, 修改时间)}。"""
    result = {}
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            try:
                st = os.stat(full)
            except OSError:
                continue
            result[rel] = (st.st_size, st.st_mtime)
    return result


def plan_sync(source, target, mirror=False):
    """生成同步计划。返回 (actions, conflicts)。

    actions: [(动作, 相对路径)]，动作 ∈ copy_new / copy_update / delete
    conflicts: 目标比源更新的文件（跳过并报告，避免覆盖更新内容）
    """
    src = scan(source)
    dst = scan(target) if os.path.isdir(target) else {}
    actions = []
    conflicts = []
    for rel, (size, mtime) in sorted(src.items()):
        if rel not in dst:
            actions.append(("copy_new", rel))
            continue
        d_size, d_mtime = dst[rel]
        if size == d_size and abs(mtime - d_mtime) < 1e-6:
            continue
        src_path = os.path.join(source, rel)
        dst_path = os.path.join(target, rel)
        if file_hash(src_path) == file_hash(dst_path):
            continue
        if d_mtime > mtime + 1e-6:
            conflicts.append(rel)
            continue
        actions.append(("copy_update", rel))
    if mirror:
        for rel in sorted(dst):
            if rel not in src:
                actions.append(("delete", rel))
    return actions, conflicts


def execute_sync(source, target, actions, dry_run=False):
    """执行同步计划，返回日志行列表。"""
    log = []
    for action, rel in actions:
        src_path = os.path.join(source, rel)
        dst_path = os.path.join(target, rel)
        if dry_run:
            log.append(f"[预览] {action}: {rel}")
            continue
        if action in ("copy_new", "copy_update"):
            os.makedirs(os.path.dirname(dst_path) or target, exist_ok=True)
            shutil.copy2(src_path, dst_path)
            log.append(f"{action}: {rel}")
        elif action == "delete":
            os.remove(dst_path)
            log.append(f"delete: {rel}")
    if not dry_run:
        # 清理镜像删除后留下的空目录
        for dirpath, dirnames, filenames in os.walk(target, topdown=False):
            if dirpath == target:
                continue
            if not dirnames and not filenames:
                os.rmdir(dirpath)
    return log


def sync(source, target, mirror=False, dry_run=False, log_path=None):
    if not os.path.isdir(source):
        raise FileNotFoundError(f"源目录不存在：{source}")
    os.makedirs(target, exist_ok=True)
    actions, conflicts = plan_sync(source, target, mirror=mirror)
    log = execute_sync(source, target, actions, dry_run=dry_run)
    stats = {
        "copy_new": sum(1 for a, _ in actions if a == "copy_new"),
        "copy_update": sum(1 for a, _ in actions if a == "copy_update"),
        "delete": sum(1 for a, _ in actions if a == "delete"),
        "conflicts": len(conflicts),
    }
    header = [
        f"同步 {'(dry-run 预览)' if dry_run else ''} {source} -> {target}",
        f"时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"新增 {stats['copy_new']}，更新 {stats['copy_update']}，"
        f"删除 {stats['delete']}，冲突跳过 {stats['conflicts']}",
        "",
    ]
    conflict_lines = []
    if conflicts:
        conflict_lines.append("冲突文件（目标比源更新，已跳过，请人工确认）：")
        conflict_lines.extend(f"  ! {rel}" for rel in conflicts)
        conflict_lines.append("")
    full_log = "\n".join(header + conflict_lines + log) + "\n"
    if log_path:
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(full_log)
    return stats, conflicts, full_log


def main(argv=None):
    parser = argparse.ArgumentParser(description="文件夹同步备份（77工作室）")
    parser.add_argument("source", help="源目录")
    parser.add_argument("target", help="目标（备份）目录")
    parser.add_argument("--mirror", action="store_true",
                        help="镜像模式：源已删除的文件同步删除目标副本")
    parser.add_argument("--dry-run", action="store_true", help="只预览计划，不执行")
    parser.add_argument("--log", help="同步日志输出路径")
    args = parser.parse_args(argv)
    try:
        stats, conflicts, full_log = sync(
            args.source, args.target, mirror=args.mirror,
            dry_run=args.dry_run, log_path=args.log)
    except FileNotFoundError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    print(full_log)
    if conflicts:
        print(f"注意：{len(conflicts)} 个冲突文件已跳过，见上", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
