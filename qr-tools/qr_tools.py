#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""二维码生成与解析工具（77工作室免费工具）。

生成：内置纯标准库编码器（qr_encoder.py），零依赖出 PNG。
解析：依次尝试 pyzbar、OpenCV；两者都未安装时给出安装指引。

用法示例：
    python qr_tools.py gen "https://example.com" -o site.png
    python qr_tools.py wifi --ssid MyHome --password secret123 -o wifi.png
    python qr_tools.py batch links.csv --out-dir qrcodes
    python qr_tools.py decode site.png
"""

import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qr_encoder


def wifi_payload(ssid, password="", security="WPA", hidden=False):
    """按 ZXing 约定生成 WiFi 二维码内容，特殊字符自动转义。"""
    def esc(s):
        return "".join("\\" + c if c in '\\;,:\"' else c for c in s)

    parts = [f"T:{security}", f"S:{esc(ssid)}"]
    if security.upper() != "NOPASS":
        parts.append(f"P:{esc(password)}")
    if hidden:
        parts.append("H:true")
    return "WIFI:" + ";".join(parts) + ";;"


def save_qr(text, out_path, level="M", scale=10, border=4):
    matrix, version = qr_encoder.encode(text, level)
    with open(out_path, "wb") as f:
        f.write(qr_encoder.matrix_to_png_bytes(matrix, scale=scale, border=border))
    return version


def _safe_filename(name, fallback):
    cleaned = "".join(c if c.isalnum() or c in "-_" else "_" for c in name).strip("_")
    return cleaned or fallback


def batch_generate(csv_path, out_dir, level="M", scale=10):
    """读 CSV 批量出码。CSV 需含 content 列，可选 name 列作文件名。"""
    os.makedirs(out_dir, exist_ok=True)
    results = []
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None or "content" not in reader.fieldnames:
            raise ValueError("CSV 必须包含 content 列（可选 name 列作文件名）")
        for i, row in enumerate(reader, 1):
            content = (row.get("content") or "").strip()
            if not content:
                results.append((i, None, "content 为空，已跳过"))
                continue
            name = _safe_filename((row.get("name") or "").strip(), f"qr_{i:03d}")
            out_path = os.path.join(out_dir, name + ".png")
            try:
                version = save_qr(content, out_path, level=level, scale=scale)
                results.append((i, out_path, f"版本{version}"))
            except ValueError as e:
                results.append((i, None, str(e)))
    return results


def decode_qr(image_path):
    """解析图片中的二维码，返回文本列表。无可用解码库时抛 RuntimeError。"""
    errors = []
    try:
        from pyzbar.pyzbar import decode as _zbar_decode
        from PIL import Image

        results = _zbar_decode(Image.open(image_path))
        return [r.data.decode("utf-8", "replace") for r in results]
    except ImportError:
        errors.append("pyzbar 未安装")
    except Exception as e:  # zbar 动态库缺失等
        errors.append(f"pyzbar 不可用（{e}）")
    try:
        import cv2

        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise RuntimeError(f"无法读取图片：{image_path}")
        detector = cv2.QRCodeDetector()
        ok, texts, _points, _ = detector.detectAndDecodeMulti(img)
        if ok:
            return [t for t in texts if t]
        value, _pts, _ = detector.detectAndDecode(img)
        return [value] if value else []
    except ImportError:
        errors.append("opencv 未安装")
    raise RuntimeError(
        "没有可用的二维码解码库（" + "；".join(errors) + "）。\n"
        "任选其一安装后重试：\n"
        "  pip install pyzbar Pillow   （另需系统 zbar 库）\n"
        "  pip install opencv-python-headless")


def main(argv=None):
    parser = argparse.ArgumentParser(description="二维码生成与解析（77工作室）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("gen", help="生成单个二维码")
    p.add_argument("text", help="二维码内容（文本/网址）")
    p.add_argument("-o", "--output", default="qrcode.png")
    p.add_argument("--level", default="M", choices=["L", "M", "Q", "H"], help="纠错等级")
    p.add_argument("--scale", type=int, default=10, help="每模块像素数")
    p.add_argument("--preview", action="store_true", help="同时在终端预览")

    p = sub.add_parser("wifi", help="生成 WiFi 连接二维码")
    p.add_argument("--ssid", required=True)
    p.add_argument("--password", default="")
    p.add_argument("--security", default="WPA", choices=["WPA", "WEP", "NOPASS"])
    p.add_argument("--hidden", action="store_true", help="隐藏网络")
    p.add_argument("-o", "--output", default="wifi.png")
    p.add_argument("--level", default="M", choices=["L", "M", "Q", "H"])

    p = sub.add_parser("batch", help="读 CSV 批量生成（需 content 列）")
    p.add_argument("csv")
    p.add_argument("--out-dir", default="qrcodes")
    p.add_argument("--level", default="M", choices=["L", "M", "Q", "H"])
    p.add_argument("--scale", type=int, default=10)

    p = sub.add_parser("decode", help="解析图片中的二维码")
    p.add_argument("image")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "gen":
            version = save_qr(args.text, args.output, args.level, args.scale)
            print(f"已生成 {args.output}（版本{version}，纠错{args.level}）")
            if args.preview:
                matrix, _ = qr_encoder.encode(args.text, args.level)
                print(qr_encoder.matrix_to_text(matrix))
        elif args.cmd == "wifi":
            payload = wifi_payload(args.ssid, args.password, args.security, args.hidden)
            version = save_qr(payload, args.output, args.level)
            print(f"已生成 {args.output}（版本{version}），扫码即可连 WiFi「{args.ssid}」")
        elif args.cmd == "batch":
            results = batch_generate(args.csv, args.out_dir, args.level, args.scale)
            ok = sum(1 for _, path, _ in results if path)
            for i, path, note in results:
                print(f"第{i}行: {path or '失败'}（{note}）")
            print(f"完成：成功 {ok}/{len(results)}，输出目录 {args.out_dir}")
        elif args.cmd == "decode":
            texts = decode_qr(args.image)
            if texts:
                for t in texts:
                    print(t)
            else:
                print("未在图片中检测到二维码")
                return 1
    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
