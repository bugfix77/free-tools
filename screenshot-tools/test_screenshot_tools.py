#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""screenshot_tools 测试：去边框、区域裁剪、拼长图、水印、CLI。"""

import os
import tempfile
import unittest

from PIL import Image, ImageDraw

import screenshot_tools as st


def make_bordered(path, w=200, h=300, border=20, bg=(0, 0, 0), fg=(200, 60, 60)):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    d.rectangle([border, border, w - border - 1, h - border - 1], fill=fg)
    img.save(path)
    return path


def make_plain(path, w, h, color=(80, 140, 220)):
    Image.new("RGB", (w, h), color).save(path)
    return path


class TestTrim(unittest.TestCase):
    def test_trim_removes_border(self):
        with tempfile.TemporaryDirectory() as d:
            p = make_bordered(os.path.join(d, "a.png"))
            with Image.open(p) as img:
                out, changed = st.trim_border(img)
            self.assertTrue(changed)
            self.assertEqual(out.size, (160, 260))

    def test_trim_no_border(self):
        img = Image.new("RGB", (100, 100), (10, 20, 30))
        out, changed = st.trim_border(img)
        self.assertFalse(changed)
        self.assertEqual(out.size, (100, 100))


class TestCropBox(unittest.TestCase):
    def test_basic(self):
        img = Image.new("RGB", (200, 300), (0, 0, 0))
        self.assertEqual(st.crop_box(img, (10, 20, 110, 220)).size, (100, 200))

    def test_clamped(self):
        img = Image.new("RGB", (200, 300), (0, 0, 0))
        self.assertEqual(st.crop_box(img, (-50, -50, 999, 999)).size, (200, 300))


class TestStitch(unittest.TestCase):
    def test_scale_mode(self):
        imgs = [Image.new("RGB", (100, 50), (255, 0, 0)),
                Image.new("RGB", (200, 80), (0, 255, 0))]
        out = st.stitch_vertical(imgs, gap=10, mode="scale")
        # 窄图放大到 200 宽 → 高 100；总高 100+10+80
        self.assertEqual(out.size, (200, 190))

    def test_pad_mode(self):
        imgs = [Image.new("RGB", (100, 50), (255, 0, 0)),
                Image.new("RGB", (200, 80), (0, 255, 0))]
        out = st.stitch_vertical(imgs, gap=0, mode="pad")
        self.assertEqual(out.size, (200, 130))
        # 窄图居中：左边应是白色填充
        self.assertEqual(out.getpixel((5, 25)), (255, 255, 255))
        self.assertEqual(out.getpixel((100, 25)), (255, 0, 0))

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            st.stitch_vertical([])


class TestWatermark(unittest.TestCase):
    def test_watermark_changes_pixels(self):
        img = Image.new("RGB", (300, 200), (30, 30, 30))
        out = st.add_watermark(img, "TEST", position="bottom-right", opacity=255)
        self.assertEqual(out.size, img.size)
        # 右下角区域应出现白色水印像素
        region = out.crop((200, 150, 300, 200))
        bright = sum(1 for px in region.getdata() if sum(px) > 600)
        self.assertGreater(bright, 0)

    def test_tile(self):
        img = Image.new("RGB", (400, 300), (30, 30, 30))
        out = st.add_watermark(img, "77", position="tile", opacity=200)
        self.assertEqual(out.size, (400, 300))

    def test_center(self):
        img = Image.new("RGB", (300, 200), (30, 30, 30))
        out = st.add_watermark(img, "CENTER", position="center", opacity=255)
        self.assertEqual(out.size, (300, 200))


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = self.tmp.name
        make_bordered(os.path.join(self.folder, "shot1.png"))
        make_bordered(os.path.join(self.folder, "shot2.png"), w=240, h=320)

    def tearDown(self):
        self.tmp.cleanup()

    def test_crop_trim_keeps_originals(self):
        rc = st.main(["crop", self.folder, "--trim"])
        self.assertEqual(rc, 0)
        out = os.path.join(self.folder, "cropped", "shot1_cropped.png")
        self.assertTrue(os.path.exists(out))
        with Image.open(out) as img:
            self.assertEqual(img.size, (160, 260))
        with Image.open(os.path.join(self.folder, "shot1.png")) as img:
            self.assertEqual(img.size, (200, 300))  # 原图未动

    def test_crop_box(self):
        rc = st.main(["crop", self.folder, "--box", "0,50,200,250"])
        self.assertEqual(rc, 0)
        with Image.open(os.path.join(self.folder, "cropped", "shot1_cropped.png")) as img:
            self.assertEqual(img.size, (200, 200))

    def test_crop_needs_mode(self):
        self.assertEqual(st.main(["crop", self.folder]), 2)

    def test_stitch_folder(self):
        out = os.path.join(self.folder, "long.png")
        rc = st.main(["stitch", self.folder, "-o", out, "--gap", "5"])
        self.assertEqual(rc, 0)
        with Image.open(out) as img:
            self.assertEqual(img.width, 240)
            # shot1 放大到240宽→高360；总高 360+5+320
            self.assertEqual(img.height, 685)

    def test_watermark_folder(self):
        rc = st.main(["watermark", self.folder, "--text", "77工作室"])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(
            os.path.join(self.folder, "watermarked", "shot1_wm.png")))


if __name__ == "__main__":
    unittest.main()
