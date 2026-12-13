#!/usr/bin/env python3
"""压缩包工具：批量压缩 / 批量解压 / 内容清单。纯标准库 zipfile。

安全说明：
- 解压时逐条校验路径，拒绝绝对路径与「../」穿越条目（zip slip），不让压缩包写到目标目录外。
- 标准库 zipfile 只能解传统 ZipCrypto 加密包、不能创建加密包；遇到加密条目会明确提示，
  需要密码保护时建议用系统 7-Zip/WinRAR 加密，或改用带密码的分享方式。
- 压缩/解压默认不覆盖已有文件，同名自动加 (1)(2) 后缀（解压可 --overwrite 覆盖）。
"""
import argparse
import sys
import zipfile
from pathlib import Path


def unique_path(path):
    """目标已存在时返回加序号的新路径，绝不覆盖。"""
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    for i in range(1, 10000):
        cand = path.with_name(f"{stem}({i}){suffix}")
        if not cand.exists():
            return cand
    raise SystemExit(f"无法生成不冲突的文件名：{path}")


def iter_files(src, recursive=True):
    src = Path(src)
    if src.is_file():
        yield src, src.name
        return
    pattern = "**/*" if recursive else "*"
    for p in sorted(src.glob(pattern)):
        if p.is_file():
            yield p, str(p.relative_to(src))


def compress(src, out=None, recursive=True):
    """把文件/文件夹压成 zip，返回实际输出路径。"""
    src = Path(src)
    if not src.exists():
        raise SystemExit(f"路径不存在：{src}")
    out = Path(out) if out else src.with_suffix(".zip")
    out = unique_path(out)
    files = list(iter_files(src, recursive))
    if not files:
        raise SystemExit(f"没有可压缩的文件：{src}")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for full, arc in files:
            zf.write(full, arc)
    return out, len(files)


def safe_member_path(dest, member_name):
    """校验压缩包条目路径是否安全，安全返回目标路径，不安全返回 None。"""
    dest = Path(dest).resolve()
    target = (dest / member_name).resolve()
    if target == dest or dest in target.parents:
        return target
    return None


def extract(zip_path, dest=None, overwrite=False, password=None):
    """解压 zip 到 dest，返回 (解出文件数, 跳过的不安全条目列表)。"""
    zip_path = Path(zip_path)
    if not zip_path.is_file():
        raise SystemExit(f"文件不存在：{zip_path}")
    if not zipfile.is_zipfile(zip_path):
        raise SystemExit(f"不是有效的 zip 文件：{zip_path}")
    dest = Path(dest) if dest else zip_path.with_suffix("")
    dest.mkdir(parents=True, exist_ok=True)
    pwd = password.encode() if password else None
    done, skipped = 0, []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = safe_member_path(dest, info.filename)
            if target is None:
                skipped.append(info.filename)
                continue
            if info.flag_bits & 0x1 and not pwd:
                raise SystemExit(
                    f"条目 {info.filename} 已加密：请用 --password 提供密码（仅支持传统 ZipCrypto）；"
                    "AES 加密包请用 7-Zip 解压。")
            if not overwrite:
                target = unique_path(target)
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                data = zf.read(info.filename, pwd=pwd)
            except RuntimeError as e:
                raise SystemExit(f"解压失败（密码错误或加密方式不支持）：{info.filename}，{e}")
            target.write_bytes(data)
            done += 1
    return done, skipped


def list_contents(zip_path):
    """返回内容清单：[(文件名, 原始大小, 压缩后大小, 是否加密)]。"""
    zip_path = Path(zip_path)
    if not zipfile.is_zipfile(zip_path):
        raise SystemExit(f"不是有效的 zip 文件：{zip_path}")
    rows = []
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            rows.append((info.filename, info.file_size, info.compress_size, bool(info.flag_bits & 0x1)))
    return rows


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024


def cmd_compress(args):
    for src in args.sources:
        out, count = compress(src, args.out if len(args.sources) == 1 else None, not args.no_recursive)
        print(f"已压缩 {src} -> {out}（{count} 个文件，{human(out.stat().st_size)}）")
    return 0


def cmd_extract(args):
    for z in args.zips:
        done, skipped = extract(z, args.dest if len(args.zips) == 1 else None, args.overwrite, args.password)
        print(f"已解压 {z}：{done} 个文件")
        if skipped:
            print(f"  跳过 {len(skipped)} 个不安全路径条目：{', '.join(skipped)}")
    return 0


def cmd_list(args):
    rows = list_contents(args.zip)
    print(f"# {args.zip} 内容清单（共 {len(rows)} 项）")
    total_raw = total_zip = 0
    for name, raw, comp, encrypted in rows:
        total_raw += raw
        total_zip += comp
        mark = " 🔒加密" if encrypted else ""
        print(f"- {name}（{human(raw)} -> {human(comp)}）{mark}")
    if total_raw:
        print(f"合计：原始 {human(total_raw)}，压缩后 {human(total_zip)}，压缩率 {total_zip * 100 / total_raw:.1f}%")
    if any(r[3] for r in rows):
        print("提示：含加密条目。标准库仅支持传统 ZipCrypto 解密（--password）；AES 加密请用 7-Zip。")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="压缩包工具：批量压缩/解压/内容清单（防路径穿越）")
    sub = p.add_subparsers(dest="cmd", required=True)

    pc = sub.add_parser("compress", help="压缩文件/文件夹（可多个）")
    pc.add_argument("sources", nargs="+", help="要压缩的文件或文件夹")
    pc.add_argument("-o", "--out", default=None, help="输出 zip 路径（单源时有效）")
    pc.add_argument("--no-recursive", action="store_true", help="文件夹只压第一层")
    pc.set_defaults(func=cmd_compress)

    pe = sub.add_parser("extract", help="解压 zip（可多个）")
    pe.add_argument("zips", nargs="+", help="zip 文件")
    pe.add_argument("-d", "--dest", default=None, help="解压目录（单包时有效，默认同名文件夹）")
    pe.add_argument("--overwrite", action="store_true", help="覆盖已有文件（默认改名保留）")
    pe.add_argument("--password", default=None, help="加密包密码（传统 ZipCrypto）")
    pe.set_defaults(func=cmd_extract)

    pl = sub.add_parser("list", help="查看压缩包内容清单")
    pl.add_argument("zip", help="zip 文件")
    pl.set_defaults(func=cmd_list)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
