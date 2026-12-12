#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
screenshot_tools.py — 截图整理工具（77工作室免费小工具）

功能：
  1. crop       批量裁剪：自动去纯色边框，或按指定区域裁剪
  2. stitch     多张截图纵向拼接成长图（宽度自动对齐）
  3. watermark  批量加文字水印（位置、透明度、字号可调）

所有操作输出到新文件夹/新文件，原图永远不动。

用法：
  python screenshot_tools.py crop 截图文件夹 --trim
  python screenshot_tools.py crop 截图文件夹 --box 0,80,1080,2000
  python screenshot_tools.py stitch 截图文件夹 -o 长图.png
  python screenshot_tools.py stitch a.png b.png c.png -o 长图.png --gap 10
  python screenshot_tools.py watermark 截图文件夹 --text "77工作室"
  python screenshot_tools.py watermark 截图文件夹 --text "仅供参考" --position center --opacity 90

依赖：Pillow（pip install Pillow）。Python 3.8+。
"""

import argparse
import os
import sys

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFont
except ImportError:
    print("缺少 Pillow，请先安装：pip install Pillow", file=sys.stderr)
    sys.exit(2)

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
POSITIONS = ("bottom-right", "bottom-left", "top-right", "top-left", "center", "tile")


def list_images(paths):
    """把文件/文件夹参数展开成图片路径列表（文件夹按文件名排序）。"""
    result = []
    for p in paths:
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                full = os.path.join(p, name)
                if os.path.isfile(full) and os.path.splitext(name)[1].lower() in IMAGE_EXTS:
                    result.append(full)
        elif os.path.isfile(p):
            result.append(p)
        else:
            print(f"跳过（不存在）：{p}")
    return result


def load_font(size):
    """尽量加载带中文支持的字体，找不到就用 Pillow 默认字体。"""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "C:\\Windows\\Fonts\\msyh.ttc",
        "C:\\Windows\\Fonts\\arial.ttf",
        "/System/Library/Fonts/PingFang.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def trim_border(img, tolerance=12):
    """自动裁掉四周纯色边框（以左上角像素为背景色）。无边框可裁时返回原图。"""
    rgb = img.convert("RGB")
    bg_color = rgb.getpixel((0, 0))
    bg = Image.new("RGB", rgb.size, bg_color)
    diff = ImageChops.difference(rgb, bg).convert("L")
    mask = diff.point(lambda v: 255 if v > tolerance else 0)
    bbox = mask.getbbox()
    if bbox is None:
        return img, False
    if bbox == (0, 0, img.width, img.height):
        return img, False
    return img.crop(bbox), True


def crop_box(img, box):
    """按 (left, top, right, bottom) 裁剪，自动夹到图片范围内。"""
    left, top, right, bottom = box
    left = max(0, min(left, img.width - 1))
    top = max(0, min(top, img.height - 1))
    right = max(left + 1, min(right, img.width))
    bottom = max(top + 1, min(bottom, img.height))
    return img.crop((left, top, right, bottom))


def stitch_vertical(images, gap=0, mode="scale", bg=(255, 255, 255)):
    """纵向拼接：scale=窄图等比放大到最宽；pad=居中贴到最宽画布。"""
    if not images:
        raise ValueError("没有可拼接的图片")
    width = max(im.width for im in images)
    prepared = []
    for im in images:
        im = im.convert("RGB")
        if im.width == width:
            prepared.append(im)
        elif mode == "scale":
            new_h = max(1, round(im.height * width / im.width))
            prepared.append(im.resize((width, new_h), Image.LANCZOS))
        else:  # pad
            canvas = Image.new("RGB", (width, im.height), bg)
            canvas.paste(im, ((width - im.width) // 2, 0))
            prepared.append(canvas)
    total_h = sum(im.height for im in prepared) + gap * (len(prepared) - 1)
    out = Image.new("RGB", (width, total_h), bg)
    y = 0
    for im in prepared:
        out.paste(im, (0, y))
        y += im.height + gap
    return out


def add_watermark(img, text, position="bottom-right", opacity=128, size=None,
                  color=(255, 255, 255), margin=16):
    """加文字水印：半透明叠加；tile=斜向平铺满图。"""
    base = img.convert("RGBA")
    if size is None:
        size = max(14, base.width // 25)
    font = load_font(size)
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    fill = color + (max(0, min(255, opacity)),)
    if position == "tile":
        step_x, step_y = tw + size * 3, th + size * 3
        tile = Image.new("RGBA", (step_x, step_y), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.text((0, 0), text, font=font, fill=fill)
        tile = tile.rotate(30, expand=True)
        for yy in range(-tile.height, base.height + tile.height, tile.height):
            for xx in range(-tile.width, base.width + tile.width, tile.width):
                overlay.alpha_composite(tile, (xx, yy))
    else:
        positions = {
            "bottom-right": (base.width - tw - margin, base.height - th - margin),
            "bottom-left": (margin, base.height - th - margin),
            "top-right": (base.width - tw - margin, margin),
            "top-left": (margin, margin),
            "center": ((base.width - tw) // 2, (base.height - th) // 2),
        }
        x, y = positions[position]
        draw.text((x - bbox[0], y - bbox[1]), text, font=font, fill=fill)
    return Image.alpha_composite(base, overlay).convert("RGB")


def save_image(img, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    if path.lower().endswith((".jpg", ".jpeg")):
        img.convert("RGB").save(path, quality=92)
    else:
        img.save(path)


def cmd_crop(args):
    paths = list_images([args.folder])
    if not paths:
        print("文件夹里没有图片。")
        return 1
    box = None
    if args.box:
        try:
            box = tuple(int(x) for x in args.box.split(","))
            assert len(box) == 4
        except (ValueError, AssertionError):
            print("--box 格式应为 left,top,right,bottom（像素）", file=sys.stderr)
            return 2
    out_dir = args.output or os.path.join(args.folder, "cropped")
    done, skipped = 0, 0
    for path in paths:
        with Image.open(path) as img:
            img.load()
            before = img.size
            if args.trim:
                result, changed = trim_border(img)
                if not changed:
                    skipped += 1
                    print(f"无边框可裁，跳过：{os.path.basename(path)}")
                    continue
            else:
                result = crop_box(img, box)
            name, ext = os.path.splitext(os.path.basename(path))
            out_path = os.path.join(out_dir, f"{name}_cropped{ext}")
            save_image(result, out_path)
            done += 1
            print(f"{os.path.basename(path)}：{before[0]}x{before[1]} → "
                  f"{result.width}x{result.height}")
    print(f"\n完成：裁剪 {done} 张，跳过 {skipped} 张，输出目录：{out_dir}（原图未动）")
    return 0


def cmd_stitch(args):
    paths = list_images(args.inputs)
    if len(paths) < 2:
        print("至少需要 2 张图片才能拼接。")
        return 1
    images = []
    for p in paths:
        with Image.open(p) as img:
            img.load()
            images.append(img.copy())
    out = stitch_vertical(images, gap=args.gap, mode=args.mode)
    save_image(out, args.output)
    print(f"已拼接 {len(images)} 张 → {args.output}（{out.width}x{out.height}）")
    return 0


def cmd_watermark(args):
    paths = list_images([args.folder])
    if not paths:
        print("文件夹里没有图片。")
        return 1
    out_dir = args.output or os.path.join(args.folder, "watermarked")
    for path in paths:
        with Image.open(path) as img:
            img.load()
            result = add_watermark(img, args.text, position=args.position,
                                   opacity=args.opacity, size=args.size)
            name, ext = os.path.splitext(os.path.basename(path))
            save_image(result, os.path.join(out_dir, f"{name}_wm{ext}"))
    print(f"完成：{len(paths)} 张已加水印，输出目录：{out_dir}（原图未动）")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="截图整理：批量裁剪、拼长图、加水印")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("crop", help="批量裁剪（--trim 去边框 或 --box 指定区域）")
    c.add_argument("folder")
    c.add_argument("--trim", action="store_true", help="自动裁掉四周纯色边框")
    c.add_argument("--box", help="裁剪区域 left,top,right,bottom（像素）")
    c.add_argument("-o", "--output", help="输出目录（默认：文件夹内 cropped/）")
    c.set_defaults(func=cmd_crop)

    s = sub.add_parser("stitch", help="纵向拼接成长图")
    s.add_argument("inputs", nargs="+", help="图片文件或文件夹（文件夹按文件名排序）")
    s.add_argument("-o", "--output", required=True, help="长图输出路径")
    s.add_argument("--gap", type=int, default=0, help="图片间隔像素，默认 0")
    s.add_argument("--mode", choices=["scale", "pad"], default="scale",
                   help="宽度对齐方式：scale 等比缩放（默认）/ pad 居中填充")
    s.set_defaults(func=cmd_stitch)

    w = sub.add_parser("watermark", help="批量加文字水印")
    w.add_argument("folder")
    w.add_argument("--text", required=True, help="水印文字")
    w.add_argument("--position", choices=POSITIONS, default="bottom-right",
                   help="水印位置（默认右下角；tile=斜向平铺）")
    w.add_argument("--opacity", type=int, default=128, help="不透明度 0-255，默认 128")
    w.add_argument("--size", type=int, help="字号像素（默认按图宽自动）")
    w.add_argument("-o", "--output", help="输出目录（默认：文件夹内 watermarked/）")
    w.set_defaults(func=cmd_watermark)

    args = p.parse_args(argv)
    if args.cmd == "crop" and not args.trim and not args.box:
        print("crop 需要 --trim 或 --box 二选一", file=sys.stderr)
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
