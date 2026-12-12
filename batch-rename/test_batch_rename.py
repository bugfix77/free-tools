#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""batch_rename.py 的测试。运行：python -m unittest test_batch_rename -v"""

import tempfile
import unittest
from pathlib import Path

import batch_rename as br


class BatchRenameTestCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)
        for name in ["IMG_003.jpg", "IMG_001.jpg", "IMG_002.JPG", "说明.txt"]:
            (self.dir / name).write_text("x", encoding="utf-8")

    def tearDown(self):
        self._td.cleanup()

    def names(self):
        return sorted(p.name for p in self.dir.iterdir())


class TestPlan(BatchRenameTestCase):
    def test_basic_plan_sorted(self):
        plan, skipped = br.plan_renames(self.dir, "产品图", ext_filter=".jpg")
        targets = [dst.name for _, dst in plan]
        self.assertEqual(targets, ["产品图_001.jpg", "产品图_002.jpg", "产品图_003.jpg"])
        # 顺序按原文件名排序：IMG_001 先改
        self.assertEqual(plan[0][0].name, "IMG_001.jpg")

    def test_date_and_start_digits(self):
        plan, _ = br.plan_renames(
            self.dir, "产品图", start=10, digits=4, use_date=True,
            ext_filter="jpg", date_str="20260112",
        )
        self.assertEqual(plan[0][1].name, "产品图_20260112_0010.jpg")

    def test_conflict_skip(self):
        # 目标名被一个同名文件夹占用（不在改名集合内）→ 应跳过并报告
        (self.dir / "产品图_001.jpg").mkdir()
        plan, skipped = br.plan_renames(self.dir, "产品图", ext_filter=".jpg")
        self.assertTrue(any("已存在" in r for _, r in skipped))
        self.assertNotIn("产品图_001.jpg", [dst.name for _, dst in plan])

    def test_illegal_prefix(self):
        with self.assertRaises(ValueError):
            br.plan_renames(self.dir, "///")


class TestApplyAndUndo(BatchRenameTestCase):
    def test_apply_and_undo(self):
        plan, _ = br.plan_renames(self.dir, "产品图", ext_filter=".jpg")
        log = self.dir / "log.json"
        done, failed, log_path = br.apply_renames(plan, log_path=log)
        self.assertEqual(len(done), 3)
        self.assertEqual(failed, [])
        self.assertIn("产品图_001.jpg", self.names())
        self.assertIn("说明.txt", self.names())  # 非 jpg 不动

        restored, ufailed = br.undo_renames(log_path)
        self.assertEqual(restored, 3)
        self.assertEqual(ufailed, [])
        self.assertIn("IMG_001.jpg", self.names())

    def test_chain_rename_no_clobber(self):
        # 链式场景：已有 产品图_002.jpg 也在改名集合内，
        # 两阶段改名应保证任何文件内容都不被覆盖丢失
        (self.dir / "产品图_002.jpg").write_text("原有内容", encoding="utf-8")
        plan, skipped = br.plan_renames(self.dir, "产品图", ext_filter=".jpg")
        done, failed, _ = br.apply_renames(plan, log_path=self.dir / "log.json")
        self.assertEqual(failed, [])
        self.assertEqual(len(done), 4)
        contents = {
            p.name: p.read_text(encoding="utf-8")
            for p in self.dir.iterdir() if p.suffix.lower() == ".jpg"
        }
        self.assertEqual(
            sorted(contents), ["产品图_001.jpg", "产品图_002.jpg", "产品图_003.jpg", "产品图_004.jpg"]
        )
        self.assertIn("原有内容", contents.values())


class TestMain(BatchRenameTestCase):
    def test_dry_run_changes_nothing(self):
        before = self.names()
        rc = br.main([str(self.dir), "--prefix", "产品图", "--ext", ".jpg", "--dry-run"])
        self.assertEqual(rc, 0)
        self.assertEqual(self.names(), before)


if __name__ == "__main__":
    unittest.main()
