#!/usr/bin/env python3
import os
import tempfile
import unittest

from PIL import Image

import image_tools as it


def make_img(path, size=(400, 200), color=(30, 120, 200), fmt=None):
    Image.new("RGB", size, color).save(path, format=fmt)


class TestComputeSize(unittest.TestCase):
    def test_scale(self):
        self.assertEqual(it.compute_size(400, 200, scale=0.5), (200, 100))

    def test_width_only(self):
        self.assertEqual(it.compute_size(400, 200, width=100), (100, 50))

    def test_fit_box(self):
        self.assertEqual(it.compute_size(400, 200, width=100, height=100), (100, 50))

    def test_stretch(self):
        self.assertEqual(it.compute_size(400, 200, width=100, height=100,
                                         keep_aspect=False), (100, 100))


class TestOps(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "src")
        os.makedirs(self.src)
        make_img(os.path.join(self.src, "a.jpg"), (400, 200))
        make_img(os.path.join(self.src, "b.png"), (300, 300), (200, 60, 60))
        open(os.path.join(self.src, "note.txt"), "w").write("not image")

    def tearDown(self):
        self.tmp.cleanup()

    def test_collect_skips_non_images(self):
        files = it.collect_images([self.src])
        self.assertEqual(len(files), 2)

    def test_resize(self):
        out = os.path.join(self.tmp.name, "out")
        res = it.resize_images(it.collect_images([self.src]), out, width=100)
        self.assertEqual(len(res), 2)
        sizes = {os.path.basename(r["out"]): r["to"] for r in res}
        self.assertEqual(sizes["a.jpg"], (100, 50))
        self.assertEqual(sizes["b.png"], (100, 100))
        with Image.open(os.path.join(out, "a.jpg")) as im:
            self.assertEqual(im.size, (100, 50))

    def test_convert_png_to_jpg(self):
        out = os.path.join(self.tmp.name, "conv")
        res = it.convert_images([os.path.join(self.src, "b.png")], out, "jpg")
        self.assertTrue(res[0]["out"].endswith(".jpg"))
        with Image.open(res[0]["out"]) as im:
            self.assertEqual(im.format, "JPEG")

    def test_convert_no_overwrite(self):
        out = os.path.join(self.tmp.name, "conv2")
        it.convert_images([os.path.join(self.src, "b.png")], out, "jpg")
        res = it.convert_images([os.path.join(self.src, "b.png")], out, "jpg")
        self.assertIn("(1)", res[0]["out"])

    def test_info(self):
        info = it.image_info(os.path.join(self.src, "a.jpg"))
        self.assertEqual(info["尺寸"], "400x200")
        self.assertEqual(info["格式"], "JPEG")
        self.assertGreater(info["大小"], 0)


if __name__ == "__main__":
    unittest.main()
