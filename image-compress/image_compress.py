#!/usr/bin/env python3
"""77工作室免费小工具：图片批量压缩。

功能：
- 指定目录批量压缩图片（JPG/PNG/WebP/BMP）
- 可设压缩质量与最大宽度（超宽自动等比缩小）
- 输出压缩率报告（每张原大小、新大小、节省比例）
- 原图保留：默认输出到新目录，原图不动；--in-place 时原图备份到
  原目录下的 _originals 子目录后再覆盖

依赖：Pillow（pip install Pillow）

作者：77工作室 https://github.com/bugfix77/free-tools
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from PIL import Image

SUPPORTED = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _human(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f}{unit}" if unit != "B" else f"{size}B"
        size /= 1024
    return f"{size:.1f}TB"


def compress_image(
    src: Path,
    dst: Path,
    quality: int = 80,
    max_width: int | None = None,
) -> dict:
    """Compress one image; returns a per-file report dict."""
    original_size = src.stat().st_size
    with Image.open(src) as img:
        img.load()
        width, height = img.size
        resized = False
        if max_width and width > max_width:
            ratio = max_width / width
            img = img.resize((max_width, max(1, round(height * ratio))), Image.LANCZOS)
            resized = True
        suffix = dst.suffix.lower()
        dst.parent.mkdir(parents=True, exist_ok=True)
        if suffix in (".jpg", ".jpeg"):
            if img.mode in ("RGBA", "LA", "P"):
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1] if img.mode in ("RGBA", "LA") else None)
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")
            img.save(dst, "JPEG", quality=quality, optimize=True)
        elif suffix == ".png":
            if quality < 100 and img.mode in ("RGB", "RGBA"):
                # 量化到256色显著减小PNG体积（照片类图片效果明显）
                img = img.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
            img.save(dst, "PNG", optimize=True)
        elif suffix == ".webp":
            img.save(dst, "WEBP", quality=quality)
        elif suffix == ".bmp":
            img.save(dst, "BMP")
        else:
            raise ValueError(f"不支持的图片格式：{src.suffix}")
        new_width, new_height = img.size
    new_size = dst.stat().st_size
    if new_size >= original_size and not resized:
        # 压缩后反而更大（常见于已优化的小图）：保留原图，不做负优化
        shutil.copy2(src, dst)
        new_size = dst.stat().st_size
    saved = original_size - new_size
    return {
        "file": str(src),
        "output": str(dst),
        "original_size": original_size,
        "new_size": new_size,
        "saved_bytes": saved,
        "saved_ratio": (saved / original_size) if original_size else 0.0,
        "original_dimensions": (width, height),
        "new_dimensions": (new_width, new_height),
        "resized": resized,
    }


def compress_dir(
    input_dir: str | Path,
    output_dir: str | Path | None = None,
    quality: int = 80,
    max_width: int | None = None,
    recursive: bool = False,
    in_place: bool = False,
) -> dict:
    """Compress every supported image in a directory.

    Default: write compressed copies to ``output_dir`` (or
    ``<input_dir>/compressed``), originals untouched.
    With ``in_place=True``: back originals up to ``<input_dir>/_originals``
    first, then overwrite in place.
    """
    input_dir = Path(input_dir)
    if not input_dir.is_dir():
        raise ValueError(f"目录不存在：{input_dir}")
    if not (1 <= quality <= 100):
        raise ValueError("quality 必须在 1-100 之间")

    if in_place:
        backup_dir = input_dir / "_originals"
        backup_dir.mkdir(parents=True, exist_ok=True)
        out_root = input_dir
    else:
        out_root = Path(output_dir) if output_dir else input_dir / "compressed"
        backup_dir = None

    pattern = "**/*" if recursive else "*"
    files = sorted(
        p for p in input_dir.glob(pattern)
        if p.is_file() and p.suffix.lower() in SUPPORTED
        and (backup_dir is None or backup_dir not in p.parents)
        and (in_place or out_root not in p.parents)
    )
    if not files:
        raise ValueError(f"目录中没有支持的图片（{', '.join(sorted(SUPPORTED))}）：{input_dir}")

    results: list[dict] = []
    errors: list[dict] = []
    for src in files:
        rel = src.relative_to(input_dir)
        try:
            if in_place:
                backup_path = backup_dir / rel  # type: ignore[operator]
                backup_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, backup_path)
                tmp = src.with_suffix(src.suffix + ".tmp")
                report = compress_image(src, tmp, quality, max_width)
                tmp.replace(src)
                report["output"] = str(src)
                report["backup"] = str(backup_path)
            else:
                dst = out_root / rel
                report = compress_image(src, dst, quality, max_width)
            results.append(report)
        except Exception as exc:  # 单张失败不中断整批
            errors.append({"file": str(src), "error": str(exc)})

    total_original = sum(r["original_size"] for r in results)
    total_new = sum(r["new_size"] for r in results)
    return {
        "input_dir": str(input_dir),
        "output_dir": str(out_root),
        "in_place": in_place,
        "quality": quality,
        "max_width": max_width,
        "results": results,
        "errors": errors,
        "total_original": total_original,
        "total_new": total_new,
        "total_saved": total_original - total_new,
        "total_saved_ratio": ((total_original - total_new) / total_original) if total_original else 0.0,
    }


def render_report(summary: dict) -> str:
    lines = [
        "# 图片压缩报告",
        "",
        f"- 输入目录：{summary['input_dir']}",
        f"- 输出目录：{summary['output_dir']}",
        f"- 质量：{summary['quality']}" + (f"，最大宽度：{summary['max_width']}px" if summary["max_width"] else ""),
        f"- 处理成功：{len(summary['results'])} 张，失败：{len(summary['errors'])} 张",
        f"- 总大小：{_human(summary['total_original'])} -> {_human(summary['total_new'])}"
        f"（节省 {_human(summary['total_saved'])}，{summary['total_saved_ratio']:.1%}）",
        "",
        "| 文件 | 原大小 | 新大小 | 节省 | 尺寸变化 |",
        "|---|---|---|---|---|",
    ]
    for r in summary["results"]:
        ow, oh = r["original_dimensions"]
        nw, nh = r["new_dimensions"]
        dims = f"{ow}x{oh}" + (f" -> {nw}x{nh}" if r["resized"] else "")
        lines.append(
            f"| {Path(r['file']).name} | {_human(r['original_size'])} | {_human(r['new_size'])} "
            f"| {r['saved_ratio']:.1%} | {dims} |"
        )
    if summary["errors"]:
        lines += ["", "## 失败文件", ""]
        for e in summary["errors"]:
            lines.append(f"- {e['file']}：{e['error']}")
    lines += ["", "---", "由77工作室图片批量压缩工具生成 · https://github.com/bugfix77/free-tools"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="77工作室 图片批量压缩工具")
    parser.add_argument("input_dir", help="图片目录")
    parser.add_argument("-o", "--output-dir", default=None, help="输出目录（默认 <目录>/compressed）")
    parser.add_argument("-q", "--quality", type=int, default=80, help="压缩质量 1-100（默认80）")
    parser.add_argument("--max-width", type=int, default=None, help="最大宽度px，超宽等比缩小")
    parser.add_argument("--recursive", action="store_true", help="包含子目录")
    parser.add_argument("--in-place", action="store_true", help="原地压缩（原图备份到 _originals）")
    parser.add_argument("--report", default=None, help="把Markdown报告写入该文件")
    args = parser.parse_args(argv)
    try:
        summary = compress_dir(
            args.input_dir,
            output_dir=args.output_dir,
            quality=args.quality,
            max_width=args.max_width,
            recursive=args.recursive,
            in_place=args.in_place,
        )
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    report = render_report(summary)
    print(report)
    if args.report:
        Path(args.report).write_text(report, encoding="utf-8")
        print(f"\n报告已写入 {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
