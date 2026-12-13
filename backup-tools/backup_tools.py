#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""backup_tools.py — 文件夹备份工具（77工作室免费小工具）

功能：文件夹打包备份（zip + 时间戳 + 清单）、增量备份（只备变化文件）、
备份清单查看、恢复（带哈希校验与冲突保护）。纯标准库。

用法：
    python backup_tools.py backup ./重要资料 -o ./backups
    python backup_tools.py incremental ./重要资料 -o ./backups
    python backup_tools.py list ./backups
    python backup_tools.py restore ./backups/重要资料_20261213_100000.zip -d ./恢复目录
    python backup_tools.py verify ./backups/重要资料_20261213_100000.zip
"""

import argparse
import hashlib
import json
import sys
import zipfile
from datetime import datetime
from pathlib import Path

MANIFEST_NAME = "_backup_manifest.json"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def scan_folder(folder):
    """返回 {相对路径: {size, sha256, mtime}}，跳过备份清单文件本身。"""
    folder = Path(folder)
    result = {}
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.name != MANIFEST_NAME:
            rel = p.relative_to(folder).as_posix()
            result[rel] = {
                "size": p.stat().st_size,
                "sha256": sha256_of(p),
                "mtime": datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
            }
    return result


def make_backup(folder, out_dir, incremental=False, now=None):
    folder = Path(folder)
    out_dir = Path(out_dir)
    if not folder.is_dir():
        raise ValueError(f"文件夹不存在：{folder}")
    out_dir.mkdir(parents=True, exist_ok=True)
    now = now or datetime.now()
    stamp = now.strftime("%Y%m%d_%H%M%S")
    current = scan_folder(folder)

    prev_state = {}
    base_name = None
    if incremental:
        prev = latest_manifest(out_dir, folder.name)
        if prev:
            prev_state = prev.get("state", {})
            base_name = prev.get("zip")

    to_include = []
    unchanged = 0
    for rel, meta in current.items():
        old = prev_state.get(rel)
        if incremental and old and old.get("sha256") == meta["sha256"]:
            unchanged += 1
        else:
            to_include.append(rel)
    deleted = sorted(set(prev_state) - set(current)) if incremental else []

    zip_name = f"{folder.name}_{stamp}.zip"
    zip_path = out_dir / zip_name
    n = 1
    while zip_path.exists():
        n += 1
        zip_name = f"{folder.name}_{stamp}_{n}.zip"
        zip_path = out_dir / zip_name

    manifest = {
        "tool": "77-backup-tools",
        "created_at": now.isoformat(timespec="seconds"),
        "source": str(folder),
        "zip": zip_name,
        "incremental": bool(incremental and base_name),
        "base": base_name,
        "included": to_include,
        "deleted_since_base": deleted,
        "state": current,
    }
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in to_include:
            z.write(folder / rel, arcname=rel)
        z.writestr(MANIFEST_NAME, json.dumps(manifest, ensure_ascii=False, indent=2))
    manifest_path = out_dir / (zip_name + ".manifest.json")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "zip": str(zip_path),
        "manifest": str(manifest_path),
        "included": len(to_include),
        "unchanged": unchanged,
        "deleted": deleted,
        "total_files": len(current),
        "incremental": manifest["incremental"],
    }


def list_backups(out_dir):
    out_dir = Path(out_dir)
    items = []
    if not out_dir.is_dir():
        return items
    for mp in sorted(out_dir.glob("*.zip.manifest.json")):
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        zp = out_dir / m.get("zip", "")
        items.append({
            "zip": m.get("zip"),
            "created_at": m.get("created_at"),
            "source": m.get("source"),
            "incremental": m.get("incremental", False),
            "base": m.get("base"),
            "included": len(m.get("included", [])),
            "total_files": len(m.get("state", {})),
            "size_bytes": zp.stat().st_size if zp.exists() else None,
        })
    return items


def latest_manifest(out_dir, folder_name):
    out_dir = Path(out_dir)
    cands = []
    for mp in out_dir.glob(f"{folder_name}_*.zip.manifest.json"):
        try:
            m = json.loads(mp.read_text(encoding="utf-8"))
            cands.append(m)
        except (json.JSONDecodeError, OSError):
            continue
    if not cands:
        return None
    return sorted(cands, key=lambda m: m.get("created_at", ""))[-1]


def read_manifest(zip_path):
    with zipfile.ZipFile(zip_path) as z:
        if MANIFEST_NAME not in z.namelist():
            return None
        return json.loads(z.read(MANIFEST_NAME).decode("utf-8"))


def verify_backup(zip_path):
    """校验 zip 内文件哈希与清单一致。返回 (ok, 问题列表)。"""
    problems = []
    manifest = read_manifest(zip_path)
    if manifest is None:
        return False, ["zip 内没有备份清单，无法校验（可能不是本工具的备份）"]
    state = manifest.get("state", {})
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        for rel in manifest.get("included", []):
            if rel not in names:
                problems.append(f"清单中的文件缺失：{rel}")
                continue
            data = z.read(rel)
            digest = hashlib.sha256(data).hexdigest()
            if digest != state.get(rel, {}).get("sha256"):
                problems.append(f"哈希不一致（文件可能损坏）：{rel}")
    return (len(problems) == 0), problems


def restore_backup(zip_path, dest, overwrite=False):
    """恢复备份到 dest。已存在且内容不同的文件默认跳过并报告冲突。"""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    restored, skipped, conflicts = [], [], []
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if name == MANIFEST_NAME or name.endswith("/"):
                continue
            target = dest / name
            data = z.read(name)
            if target.exists():
                if hashlib.sha256(target.read_bytes()).hexdigest() == hashlib.sha256(data).hexdigest():
                    skipped.append(name)
                    continue
                if not overwrite:
                    conflicts.append(name)
                    continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            restored.append(name)
    return {"restored": restored, "skipped_same": skipped, "conflicts": conflicts}


def fmt_size(n):
    if n is None:
        return "?"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f}{unit}" if unit != "B" else f"{n}B"
        n /= 1024
    return f"{n:.1f}TB"


def main(argv=None):
    p = argparse.ArgumentParser(description="文件夹备份工具：打包/增量/清单/恢复/校验")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("backup", help="全量打包备份")
    b.add_argument("folder")
    b.add_argument("-o", "--output-dir", required=True)

    i = sub.add_parser("incremental", help="增量备份（只备变化文件）")
    i.add_argument("folder")
    i.add_argument("-o", "--output-dir", required=True)

    l = sub.add_parser("list", help="查看备份清单")
    l.add_argument("output_dir")

    r = sub.add_parser("restore", help="恢复备份")
    r.add_argument("zip")
    r.add_argument("-d", "--dest", required=True)
    r.add_argument("--overwrite", action="store_true", help="覆盖已存在且不同的文件")

    v = sub.add_parser("verify", help="校验备份完整性")
    v.add_argument("zip")

    args = p.parse_args(argv)
    try:
        if args.cmd in ("backup", "incremental"):
            res = make_backup(args.folder, args.output_dir, incremental=(args.cmd == "incremental"))
            kind = "增量备份" if res["incremental"] else "全量备份"
            print(f"{kind}完成：{res['zip']}")
            print(f"打包 {res['included']} 个文件（源文件夹共 {res['total_files']} 个"
                  + (f"，未变化跳过 {res['unchanged']} 个" if res["incremental"] else "") + "）")
            if res["deleted"]:
                print(f"注意：自上次备份后已删除 {len(res['deleted'])} 个文件：{', '.join(res['deleted'])}")
            print(f"清单：{res['manifest']}")
        elif args.cmd == "list":
            items = list_backups(args.output_dir)
            if not items:
                print("该目录下没有本工具的备份。")
                return 0
            for it in items:
                kind = "增量" if it["incremental"] else "全量"
                print(f"- {it['zip']}｜{it['created_at']}｜{kind}｜打包 {it['included']} 个文件"
                      f"（源共 {it['total_files']} 个）｜大小 {fmt_size(it['size_bytes'])}")
        elif args.cmd == "restore":
            ok, problems = verify_backup(args.zip)
            if not ok:
                print("警告：备份校验未通过：", file=sys.stderr)
                for pr in problems:
                    print(f"  - {pr}", file=sys.stderr)
            res = restore_backup(args.zip, args.dest, overwrite=args.overwrite)
            print(f"恢复完成 → {args.dest}：写入 {len(res['restored'])} 个，"
                  f"内容相同跳过 {len(res['skipped_same'])} 个，冲突未覆盖 {len(res['conflicts'])} 个")
            for c in res["conflicts"]:
                print(f"  冲突（已保留原文件，加 --overwrite 才覆盖）：{c}")
        elif args.cmd == "verify":
            ok, problems = verify_backup(args.zip)
            if ok:
                print("校验通过：备份文件完整，哈希与清单一致。")
            else:
                print("校验未通过：")
                for pr in problems:
                    print(f"  - {pr}")
                return 1
    except (ValueError, FileNotFoundError, zipfile.BadZipFile) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
