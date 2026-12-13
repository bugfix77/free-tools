#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""notify_tools 测试。"""

import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import notify_tools as nt

HERE = Path(__file__).parent
NOW = datetime(2026, 12, 13, 10, 0)


class TestParseTime(unittest.TestCase):
    def test_full_datetime(self):
        self.assertEqual(nt.parse_time("2026-12-14 09:00", NOW),
                         datetime(2026, 12, 14, 9, 0))

    def test_relative(self):
        self.assertEqual(nt.parse_time("+30m", NOW),
                         datetime(2026, 12, 13, 10, 30))
        self.assertEqual(nt.parse_time("+2h", NOW),
                         datetime(2026, 12, 13, 12, 0))
        self.assertEqual(nt.parse_time("+1d", NOW),
                         datetime(2026, 12, 14, 10, 0))

    def test_clock_today_or_tomorrow(self):
        self.assertEqual(nt.parse_time("11:00", NOW),
                         datetime(2026, 12, 13, 11, 0))
        self.assertEqual(nt.parse_time("09:00", NOW),
                         datetime(2026, 12, 14, 9, 0))  # 已过→明天

    def test_tomorrow_prefix(self):
        self.assertEqual(nt.parse_time("明天09:00", NOW),
                         datetime(2026, 12, 14, 9, 0))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            nt.parse_time("下周三", NOW)


class TestStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = Path(self.tmp.name) / "data.json"
        self.store = nt.Store(self.file)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_due(self):
        self.store.add_reminder("交周报", datetime(2026, 12, 13, 9, 0))
        self.store.add_reminder("开会", datetime(2026, 12, 13, 11, 0))
        due = self.store.due_reminders(NOW)
        self.assertEqual([d["text"] for d in due], ["交周报"])

    def test_fire_once_and_log(self):
        item = self.store.add_reminder("交周报", datetime(2026, 12, 13, 9, 0))
        self.store.fire(item, NOW)
        self.assertTrue(item["done"])
        log = self.store.read_log()
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["text"], "交周报")
        self.assertEqual(log[0]["scheduled"], "2026-12-13 09:00")

    def test_fire_daily_reschedules(self):
        item = self.store.add_reminder(
            "喝水", datetime(2026, 12, 11, 9, 0), repeat="daily")
        self.store.fire(item, NOW)
        self.assertFalse(item["done"])
        self.assertEqual(item["at"], "2026-12-14 09:00")  # 跳过已过去的日子

    def test_todo_done_del(self):
        a = self.store.add_todo("整理发票", priority="高")
        b = self.store.add_todo("备份照片")
        self.assertEqual(a["id"] + 1, b["id"])
        self.store.mark_done(a["id"])
        self.assertTrue(self.store.find(a["id"])["done"])
        self.store.delete(b["id"])
        self.assertIsNone(self.store.find(b["id"]))
        self.assertIsNone(self.store.mark_done(999))

    def test_persistence(self):
        self.store.add_todo("持久化测试")
        again = nt.Store(self.file)
        self.assertEqual(len(again.data["items"]), 1)


class TestCli(unittest.TestCase):
    def test_cli_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = str(Path(tmp) / "d.json")
            base = [sys.executable, str(HERE / "notify_tools.py"),
                    "--file", f, "--now", "2026-12-13 10:00"]
            r = subprocess.run(base + ["add", "交周报", "--at", "+30m"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("2026-12-13 10:30", r.stdout)
            r = subprocess.run(base + ["todo", "add", "整理发票",
                                       "--priority", "高"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            r = subprocess.run(base + ["list"], capture_output=True, text=True)
            self.assertIn("交周报", r.stdout)
            self.assertIn("[高] 整理发票", r.stdout)
            # 把时间推进到到期后 check
            base2 = [sys.executable, str(HERE / "notify_tools.py"),
                     "--file", f, "--now", "2026-12-13 11:00"]
            r = subprocess.run(base2 + ["check", "--no-desktop"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("提醒：交周报", r.stdout)
            r = subprocess.run(base2 + ["log"], capture_output=True, text=True)
            self.assertIn("交周报", r.stdout)
            r = subprocess.run(base2 + ["done", "2"],
                               capture_output=True, text=True)
            self.assertIn("已完成", r.stdout)


if __name__ == "__main__":
    unittest.main()
