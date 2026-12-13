#!/usr/bin/env python3
"""image_tools.py — 图片进阶工具（77工作室免费工具）

功能：
  resize   批量改尺寸：指定宽/高/缩放比例，等比缩放可选
  convert  批量格式转换：JPG / PNG / WebP 互转（可设质量）
  info     图片信息：尺寸、文件大小、模式、EXIF 基础字段

需要 Pillow：pip install Pillow
输出默认写到新目录，原图不动；同名冲突自动加序号，绝不覆盖。
"""
import argparse
import os
import sys

SUPPORTED = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
FORMAT_EXT = {"jpg": ".jpg", "jpeg": ".jpg", "png": ".png", "webp": ".webp"}
FORMAT_NAME = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG", "webp": "WEBP"}


def _load_pil():
    try:
        from PIL import Image
        return Image
    except ImportError:
        print("需要 Pillow：pip install Pillow", file=sys.stderr)
        raise SystemExit(2)


def collect_images(paths, recursive=False):
    """把文件/目录参数展开成图片文件列表。"""
    files = []
    for p in paths:
        if os.path.isfile(p):
            if os.path.splitext(p)[1].lower() in SUPPORTED:
                files.append(p)
        elif os.path.isdir(p):
            if recursive:
                for root, _dirs, names in os.walk(p):
                    for n in sorted(names):
                        if os.path.splitext(n)[1].lower() in SUPPORTED:
                            files.append(os.path.join(root, n))
            else:
                for n in sorted(os.listdir(p)):
                    fp = os.path.join(p, n)
                    if os.path.isfile(fp) and os.path.splitext(n)[1].lower() in SUPPORTED:
                        files.append(fp)
    return files


def unique_path(path):
    """同名冲突时加 (1)(2) 后缀，绝不覆盖。"""
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 1
    while os.path.exists(f"{base}({i}){ext}"):
        i += 1
    return f"{base}({i}){ext}"


def compute_size(w, h, width=None, height=None, scale=None, keep_aspect=True):
    """算目标尺寸。keep_aspect 时按更紧的一边等比缩放，不放大超过原图的一边除非显式指定。"""
    if scale is not None:
        return max(1, round(w * scale)), max(1, round(h * scale))
    if width and height:
        if not keep_aspect:
            return width, height
        r = min(width / w, height / h)
        return max(1, round(w * r)), max(1, round(h * r))
    if width:
        r = width / w
        return width, max(1, round(h * r))
    if height:
        r = height / h
        return max(1, round(w * r)), height
    return w, h


def _prepare_for_format(img, fmt_name):
    """JPEG 不支持透明通道，先铺白底转 RGB。"""
    if fmt_name == "JPEG" and img.mode in ("RGBA", "LA", "P"):
        from PIL import Image
        bg = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        return bg
    if fmt_name == "JPEG" and img.mode != "RGB":
        return img.convert("RGB")
    return img


def resize_images(files, out_dir, width=None, height=None, scale=None,
                  keep_aspect=True, quality=90):
    Image = _load_pil()
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for fp in files:
        with Image.open(fp) as img:
            ow, oh = img.size
            nw, nh = compute_size(ow, oh, width, height, scale, keep_aspect)
            out = img.resize((nw, nh), Image.LANCZOS) if (nw, nh) != (ow, oh) else img.copy()
            ext = os.path.splitext(fp)[1].lower()
            fmt_name = FORMAT_NAME.get(ext.lstrip("."), "PNG")
            out = _prepare_for_format(out, fmt_name)
            out_path = unique_path(os.path.join(out_dir, os.path.basename(fp)))
            save_kw = {"quality": quality} if fmt_name in ("JPEG", "WEBP") else {}
            out.save(out_path, format=fmt_name, **save_kw)
            results.append({"src": fp, "out": out_path,
                            "from": (ow, oh), "to": (nw, nh)})
    return results


def convert_images(files, out_dir, target="jpg", quality=90):
    Image = _load_pil()
    target = target.lower()
    if target not in FORMAT_EXT:
        raise ValueError(f"不支持的目标格式：{target}（支持 jpg/png/webp）")
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for fp in files:
        with Image.open(fp) as img:
            if getattr(img, "is_animated", False):
                img.seek(0)
            out = _prepare_for_format(img.copy(), FORMAT_NAME[target])
            name = os.path.splitext(os.path.basename(fp))[0] + FORMAT_EXT[target]
            out_path = unique_path(os.path.join(out_dir, name))
            save_kw = {"quality": quality} if FORMAT_NAME[target] in ("JPEG", "WEBP") else {}
            out.save(out_path, format=FORMAT_NAME[target], **save_kw)
            results.append({"src": fp, "out": out_path,
                            "from_size": os.path.getsize(fp),
                            "to_size": os.path.getsize(out_path)})
    return results


EXIF_TAGS = {271: "相机厂商", 272: "相机型号", 306: "修改时间",
             36867: "拍摄时间", 33434: "曝光时间", 33437: "光圈",
             34855: "ISO", 37386: "焦距"}


def image_info(path):
    Image = _load_pil()
    with Image.open(path) as img:
        info = {
            "文件": path,
            "格式": img.format or os.path.splitext(path)[1].lstrip(".").upper(),
            "尺寸": f"{img.width}x{img.height}",
            "模式": img.mode,
            "大小": os.path.getsize(path),
        }
        exif = {}
        try:
            raw = img.getexif()
            if raw:
                for tag_id, name in EXIF_TAGS.items():
                    if tag_id in raw:
                        exif[name] = str(raw[tag_id])
        except Exception:
            pass
        info["EXIF"] = exif
        return info


def fmt_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f}{unit}" if unit == "B" else f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def main(argv=None):
    p = argparse.ArgumentParser(description="图片进阶工具：改尺寸 / 格式转换 / 信息查看")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("resize", help="批量改尺寸")
    r.add_argument("paths", nargs="+", help="图片文件或文件夹")
    r.add_argument("--width", type=int)
    r.add_argument("--height", type=int)
    r.add_argument("--scale", type=float, help="缩放比例，如 0.5")
    r.add_argument("--stretch", action="store_true", help="不保持比例，拉伸到指定宽高")
    r.add_argument("-o", "--out", default="resized", help="输出目录（默认 resized）")
    r.add_argument("-q", "--quality", type=int, default=90)
    r.add_argument("--recursive", action="store_true")

    c = sub.add_parser("convert", help="批量格式转换")
    c.add_argument("paths", nargs="+")
    c.add_argument("--to", default="jpg", choices=["jpg", "png", "webp"])
    c.add_argument("-o", "--out", default="converted")
    c.add_argument("-q", "--quality", type=int, default=90)
    c.add_argument("--recursive", action="store_true")

    i = sub.add_parser("info", help="查看图片信息")
    i.add_argument("paths", nargs="+")
    i.add_argument("--recursive", action="store_true")

    args = p.parse_args(argv)
    files = collect_images(args.paths, recursive=getattr(args, "recursive", False))
    if not files:
        print("没有找到支持的图片（jpg/png/webp/bmp/gif）。", file=sys.stderr)
        return 1

    if args.cmd == "resize":
        if not (args.width or args.height or args.scale):
            print("请指定 --width / --height / --scale 之一。", file=sys.stderr)
            return 1
        res = resize_images(files, args.out, args.width, args.height, args.scale,
                            keep_aspect=not args.stretch, quality=args.quality)
        for x in res:
            print(f"{os.path.basename(x['src'])}：{x['from'][0]}x{x['from'][1]} → "
                  f"{x['to'][0]}x{x['to'][1]}  → {x['out']}")
        print(f"共处理 {len(res)} 张，输出目录 {args.out}")
        return 0

    if args.cmd == "convert":
        res = convert_images(files, args.out, args.to, args.quality)
        for x in res:
            print(f"{os.path.basename(x['src'])} → {os.path.basename(x['out'])}"
                  f"（{fmt_size(x['from_size'])} → {fmt_size(x['to_size'])}）")
        print(f"共转换 {len(res)} 张，输出目录 {args.out}")
        return 0

    if args.cmd == "info":
        for fp in files:
            info = image_info(fp)
            print(f"{os.path.basename(fp)}：{info['格式']} {info['尺寸']} "
                  f"{info['模式']} {fmt_size(info['大小'])}")
            for k, v in info["EXIF"].items():
                print(f"    {k}：{v}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
