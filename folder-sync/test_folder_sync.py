#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import folder_sync as fs


def write(path, content, mtime=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    if mtime is not None:
        os.utime(path, (mtime, mtime))


class TestFolderSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src = os.path.join(self.tmp.name, "src")
        self.dst = os.path.join(self.tmp.name, "dst")
        os.makedirs(self.src)

    def tearDown(self):
        self.tmp.cleanup()

    def test_initial_copy(self):
        write(os.path.join(self.src, "a.txt"), "hello")
        write(os.path.join(self.src, "sub", "b.txt"), "world")
        stats, conflicts, _ = fs.sync(self.src, self.dst)
        self.assertEqual(stats["copy_new"], 2)
        self.assertEqual(conflicts, [])
        with open(os.path.join(self.dst, "sub", "b.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "world")

    def test_incremental_update(self):
        write(os.path.join(self.src, "a.txt"), "v1", mtime=1000)
        fs.sync(self.src, self.dst)
        write(os.path.join(self.src, "a.txt"), "v2-longer", mtime=2000)
        stats, _, _ = fs.sync(self.src, self.dst)
        self.assertEqual(stats["copy_update"], 1)
        self.assertEqual(stats["copy_new"], 0)

    def test_unchanged_skipped(self):
        write(os.path.join(self.src, "a.txt"), "same", mtime=1000)
        fs.sync(self.src, self.dst)
        stats, _, _ = fs.sync(self.src, self.dst)
        self.assertEqual(stats["copy_new"] + stats["copy_update"], 0)

    def test_conflict_target_newer(self):
        write(os.path.join(self.src, "a.txt"), "src-old", mtime=1000)
        write(os.path.join(self.dst, "a.txt"), "dst-newer!", mtime=3000)
        stats, conflicts, _ = fs.sync(self.src, self.dst)
        self.assertEqual(conflicts, ["a.txt"])
        with open(os.path.join(self.dst, "a.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "dst-newer!")

    def test_mirror_delete(self):
        write(os.path.join(self.src, "a.txt"), "a", mtime=1000)
        write(os.path.join(self.dst, "gone.txt"), "x", mtime=1000)
        stats, _, _ = fs.sync(self.src, self.dst, mirror=True)
        self.assertEqual(stats["delete"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.dst, "gone.txt")))

    def test_no_mirror_keeps_extra(self):
        write(os.path.join(self.src, "a.txt"), "a", mtime=1000)
        write(os.path.join(self.dst, "extra.txt"), "x", mtime=1000)
        fs.sync(self.src, self.dst, mirror=False)
        self.assertTrue(os.path.exists(os.path.join(self.dst, "extra.txt")))

    def test_dry_run_no_changes(self):
        write(os.path.join(self.src, "a.txt"), "a", mtime=1000)
        stats, _, log = fs.sync(self.src, self.dst, dry_run=True)
        self.assertEqual(stats["copy_new"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.dst, "a.txt")))
        self.assertIn("[预览]", log)

    def test_missing_source(self):
        with self.assertRaises(FileNotFoundError):
            fs.sync(os.path.join(self.tmp.name, "nope"), self.dst)


if __name__ == "__main__":
    unittest.main()
