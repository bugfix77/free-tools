import tempfile
import unittest
from datetime import date
from pathlib import Path

import task_tools as tt


class TestTasks(unittest.TestCase):
    def setUp(self):
        self.store = {"next_id": 1, "tasks": [], "pomodoros": []}
        self.today = date(2026, 12, 13)  # 周日

    def test_add_and_sort_by_priority_then_due(self):
        tt.add_task(self.store, "低优先级", "低", "2026-12-14", today=self.today)
        tt.add_task(self.store, "高优先级晚", "高", "2026-12-20", today=self.today)
        tt.add_task(self.store, "高优先级早", "高", "2026-12-15", today=self.today)
        ordered = [t["title"] for t in tt.sort_tasks(self.store["tasks"])]
        self.assertEqual(ordered, ["高优先级早", "高优先级晚", "低优先级"])

    def test_bad_priority_rejected(self):
        with self.assertRaises(ValueError):
            tt.add_task(self.store, "x", "紧急", today=self.today)

    def test_ids_increment(self):
        a = tt.add_task(self.store, "一", today=self.today)
        b = tt.add_task(self.store, "二", today=self.today)
        self.assertEqual((a["id"], b["id"]), (1, 2))

    def test_store_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "tasks.json"
            tt.add_task(self.store, "存盘测试", "高", "2026-12-18", tag="工作",
                        today=self.today)
            tt.save_store(path, self.store)
            loaded = tt.load_store(path)
            self.assertEqual(loaded["tasks"][0]["title"], "存盘测试")
            self.assertEqual(loaded["next_id"], 2)


class TestPomodoroWeekly(unittest.TestCase):
    def setUp(self):
        self.store = {"next_id": 1, "tasks": [], "pomodoros": []}
        self.today = date(2026, 12, 13)  # 周日，本周一为 12-07

    def test_weekly_counts(self):
        t1 = tt.add_task(self.store, "本周完成", "高", "2026-12-10", today=self.today)
        t1["status"] = "done"
        t1["done_at"] = "2026-12-09"
        t2 = tt.add_task(self.store, "上周完成", "中", "2026-12-01", today=self.today)
        t2["status"] = "done"
        t2["done_at"] = "2026-12-03"
        tt.add_task(self.store, "已逾期", "高", "2026-12-11", today=self.today)
        tt.add_task(self.store, "下周到期", "低", "2026-12-16", today=self.today)
        tt.add_pomodoro(self.store, 25, task_id=t1["id"], at="2026-12-09")
        tt.add_pomodoro(self.store, 50, at="2026-12-12")
        tt.add_pomodoro(self.store, 25, at="2026-12-01")  # 上周，不计
        r = tt.weekly_report(self.store, self.today)
        self.assertEqual([t["title"] for t in r["done"]], ["本周完成"])
        self.assertEqual([t["title"] for t in r["overdue"]], ["已逾期"])
        self.assertEqual([t["title"] for t in r["upcoming"]], ["下周到期"])
        self.assertEqual(r["pomodoro_count"], 2)
        self.assertEqual(r["pomodoro_minutes"], 75)
        self.assertEqual(r["monday"].isoformat(), "2026-12-07")

    def test_pomodoro_bad_minutes(self):
        with self.assertRaises(ValueError):
            tt.add_pomodoro(self.store, 0)


class TestCli(unittest.TestCase):
    def test_full_flow(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "tasks.json")
            base = ["--file", f, "--today", "2026-12-13"]
            self.assertEqual(tt.main(base + ["add", "交周报", "--priority", "高",
                                             "--due", "2026-12-18"]), 0)
            self.assertEqual(tt.main(base + ["pomodoro", "--task", "1"]), 0)
            self.assertEqual(tt.main(base + ["done", "1"]), 0)
            store = tt.load_store(f)
            self.assertEqual(store["tasks"][0]["status"], "done")
            self.assertEqual(store["tasks"][0]["done_at"], "2026-12-13")
            self.assertEqual(len(store["pomodoros"]), 1)
            self.assertEqual(tt.main(base + ["weekly"]), 0)

    def test_done_missing_task(self):
        with tempfile.TemporaryDirectory() as d:
            f = str(Path(d) / "tasks.json")
            self.assertEqual(tt.main(["--file", f, "done", "99"]), 2)


if __name__ == "__main__":
    unittest.main()
