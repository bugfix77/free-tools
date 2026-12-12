"""file_organizer 测试：python -m unittest test_file_organizer -v"""
import os
import tempfile
import time
import unittest

import file_organizer as fo


def touch(path, mtime=None):
    with open(path, "w", encoding="utf-8") as f:
        f.write("x")
    if mtime:
        os.utime(path, (mtime, mtime))


class TestFileOrganizer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        for name in ("照片.jpg", "报告.pdf", "数据.xlsx", "视频.mp4",
                     "歌.mp3", "备份.zip", "未知.xyz", ".隐藏文件"):
            touch(os.path.join(self.dir, name))
        os.makedirs(os.path.join(self.dir, "子文件夹"))
        touch(os.path.join(self.dir, "子文件夹", "内文件.jpg"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_category_for(self):
        self.assertEqual(fo.category_for("a.JPG"), "图片")
        self.assertEqual(fo.category_for("a.pdf"), "文档")
        self.assertEqual(fo.category_for("a.xyz"), "其他")
        ts = time.mktime((2026, 12, 5, 0, 0, 0, 0, 0, -1))
        self.assertEqual(fo.category_for("a.jpg", by="date", mtime=ts), "2026-12")

    def test_plan_skips_hidden_and_subdirs(self):
        plan = fo.plan_moves(self.dir)
        names = {os.path.basename(s) for s, _ in plan}
        self.assertEqual(len(plan), 7)
        self.assertNotIn(".隐藏文件", names)
        self.assertNotIn("内文件.jpg", names)

    def test_plan_conflict_gets_suffix(self):
        os.makedirs(os.path.join(self.dir, "图片"))
        touch(os.path.join(self.dir, "图片", "照片.jpg"))
        plan = dict((os.path.basename(s), d) for s, d in fo.plan_moves(self.dir))
        self.assertTrue(plan["照片.jpg"].endswith("照片 (1).jpg"))

    def test_apply_and_undo(self):
        plan = fo.plan_moves(self.dir)
        fo.apply_moves(plan, self.dir)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "图片", "照片.jpg")))
        self.assertTrue(os.path.exists(os.path.join(self.dir, "文档", "报告.pdf")))
        self.assertTrue(os.path.exists(os.path.join(self.dir, "其他", "未知.xyz")))
        self.assertTrue(os.path.exists(os.path.join(self.dir, fo.LOG_NAME)))
        n = fo.undo_last(self.dir)
        self.assertEqual(n, 7)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "照片.jpg")))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "图片")))

    def test_by_date(self):
        ts = time.mktime((2026, 11, 20, 0, 0, 0, 0, 0, -1))
        touch(os.path.join(self.dir, "旧照片.png"), mtime=ts)
        plan = dict((os.path.basename(s), d) for s, d in fo.plan_moves(self.dir, by="date"))
        self.assertIn("2026-11", plan["旧照片.png"])

    def test_main_preview_does_not_move(self):
        rc = fo.main([self.dir])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "照片.jpg")))

    def test_main_apply_then_undo(self):
        self.assertEqual(fo.main([self.dir, "--apply"]), 0)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "表格", "数据.xlsx")))
        self.assertEqual(fo.main(["undo", self.dir]), 0)
        self.assertTrue(os.path.exists(os.path.join(self.dir, "数据.xlsx")))

    def test_undo_without_log(self):
        with self.assertRaises(FileNotFoundError):
            fo.undo_last(self.dir)


if __name__ == "__main__":
    unittest.main()
