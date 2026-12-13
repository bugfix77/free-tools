#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

import backup_tools as bt


class BackupToolsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "docs"
        (self.src / "sub").mkdir(parents=True)
        (self.src / "a.txt").write_text("hello", encoding="utf-8")
        (self.src / "sub" / "b.txt").write_text("world", encoding="utf-8")
        self.out = self.root / "backups"

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_backup_and_verify(self):
        res = bt.make_backup(str(self.src), str(self.out), now=datetime(2026, 12, 13, 10, 0, 0))
        self.assertEqual(res["included"], 2)
        self.assertTrue(Path(res["zip"]).exists())
        self.assertTrue(Path(res["manifest"]).exists())
        ok, problems = bt.verify_backup(res["zip"])
        self.assertTrue(ok, problems)
        with zipfile.ZipFile(res["zip"]) as z:
            self.assertIn("sub/b.txt", z.namelist())

    def test_incremental_only_changed(self):
        bt.make_backup(str(self.src), str(self.out), now=datetime(2026, 12, 13, 10, 0, 0))
        (self.src / "a.txt").write_text("hello v2", encoding="utf-8")
        (self.src / "c.txt").write_text("new", encoding="utf-8")
        res = bt.make_backup(str(self.src), str(self.out), incremental=True,
                             now=datetime(2026, 12, 13, 11, 0, 0))
        self.assertTrue(res["incremental"])
        self.assertEqual(res["included"], 2)  # a.txt 改了 + c.txt 新增
        self.assertEqual(res["unchanged"], 1)  # b.txt 没变
        ok, _ = bt.verify_backup(res["zip"])
        self.assertTrue(ok)

    def test_incremental_reports_deleted(self):
        bt.make_backup(str(self.src), str(self.out), now=datetime(2026, 12, 13, 10, 0, 0))
        (self.src / "sub" / "b.txt").unlink()
        res = bt.make_backup(str(self.src), str(self.out), incremental=True,
                             now=datetime(2026, 12, 13, 11, 0, 0))
        self.assertEqual(res["deleted"], ["sub/b.txt"])

    def test_restore_and_conflict_protection(self):
        res = bt.make_backup(str(self.src), str(self.out), now=datetime(2026, 12, 13, 10, 0, 0))
        dest = self.root / "restore"
        out = bt.restore_backup(res["zip"], str(dest))
        self.assertEqual(len(out["restored"]), 2)
        self.assertEqual((dest / "a.txt").read_text(encoding="utf-8"), "hello")
        # 改掉恢复出的文件，再恢复：默认不覆盖
        (dest / "a.txt").write_text("本地改过", encoding="utf-8")
        out2 = bt.restore_backup(res["zip"], str(dest))
        self.assertIn("a.txt", out2["conflicts"])
        self.assertEqual((dest / "a.txt").read_text(encoding="utf-8"), "本地改过")
        # --overwrite 才覆盖
        out3 = bt.restore_backup(res["zip"], str(dest), overwrite=True)
        self.assertIn("a.txt", out3["restored"])
        self.assertEqual((dest / "a.txt").read_text(encoding="utf-8"), "hello")

    def test_list_backups(self):
        bt.make_backup(str(self.src), str(self.out), now=datetime(2026, 12, 13, 10, 0, 0))
        items = bt.list_backups(str(self.out))
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["total_files"], 2)

    def test_missing_folder_raises(self):
        with self.assertRaises(ValueError):
            bt.make_backup(str(self.root / "nope"), str(self.out))

    def test_cli_backup_list_verify(self):
        self.assertEqual(bt.main(["backup", str(self.src), "-o", str(self.out)]), 0)
        self.assertEqual(bt.main(["list", str(self.out)]), 0)
        zips = list(self.out.glob("*.zip"))
        self.assertEqual(len(zips), 1)
        self.assertEqual(bt.main(["verify", str(zips[0])]), 0)


if __name__ == "__main__":
    unittest.main()
