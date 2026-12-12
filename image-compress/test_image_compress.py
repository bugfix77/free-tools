"""image_compress 单元测试：python -m unittest test_image_compress -v"""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

import image_compress


def make_image(path: Path, size=(800, 600), color=(120, 80, 200), mode="RGB") -> None:
    img = Image.new(mode, size, color)
    # 加点噪点让文件不至于太小、压缩效果可测
    px = img.load()
    for x in range(0, size[0], 7):
        for y in range(0, size[1], 7):
            px[x, y] = (x % 256, y % 256, (x + y) % 256) if mode == "RGB" else (x % 256, y % 256, (x + y) % 256, 255)
    img.save(path)


class TestImageCompress(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.src = self.dir / "photos"
        self.src.mkdir()
        make_image(self.src / "a.jpg")
        make_image(self.src / "b.png", size=(400, 300))
        (self.src / "note.txt").write_text("not an image", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_compress_dir_default_output(self):
        summary = image_compress.compress_dir(self.src, quality=70)
        self.assertEqual(len(summary["results"]), 2)
        self.assertEqual(summary["errors"], [])
        out = self.src / "compressed"
        self.assertTrue((out / "a.jpg").is_file())
        self.assertTrue((out / "b.png").is_file())
        # 原图未被改动
        self.assertGreater((self.src / "a.jpg").stat().st_size, 0)

    def test_max_width_resize(self):
        summary = image_compress.compress_dir(self.src, quality=80, max_width=200)
        for r in summary["results"]:
            self.assertLessEqual(r["new_dimensions"][0], 200)
        big = [r for r in summary["results"] if r["file"].endswith("a.jpg")][0]
        self.assertTrue(big["resized"])
        self.assertEqual(big["new_dimensions"], (200, 150))

    def test_report_totals(self):
        summary = image_compress.compress_dir(self.src, quality=60)
        self.assertEqual(
            summary["total_saved"], summary["total_original"] - summary["total_new"]
        )
        report = image_compress.render_report(summary)
        self.assertIn("图片压缩报告", report)
        self.assertIn("a.jpg", report)

    def test_in_place_keeps_backup(self):
        original_size = (self.src / "a.jpg").stat().st_size
        summary = image_compress.compress_dir(self.src, quality=50, in_place=True)
        backup = self.src / "_originals" / "a.jpg"
        self.assertTrue(backup.is_file())
        self.assertEqual(backup.stat().st_size, original_size)
        self.assertTrue(summary["in_place"])

    def test_empty_dir_raises(self):
        empty = self.dir / "empty"
        empty.mkdir()
        with self.assertRaises(ValueError):
            image_compress.compress_dir(empty)

    def test_bad_quality_raises(self):
        with self.assertRaises(ValueError):
            image_compress.compress_dir(self.src, quality=0)

    def test_cli(self):
        report_path = self.dir / "report.md"
        code = image_compress.main(
            [str(self.src), "-q", "70", "--max-width", "320", "--report", str(report_path)]
        )
        self.assertEqual(code, 0)
        self.assertIn("图片压缩报告", report_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
