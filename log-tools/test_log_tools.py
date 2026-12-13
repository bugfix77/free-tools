#!/usr/bin/env python3
import os
import tempfile
import time
import unittest

import log_tools as lt

LOG_A = """2026-12-12 09:00:01 INFO service started
2026-12-12 09:05:00 ERROR connection refused
2026-12-13 10:00:00 INFO request ok
"""
LOG_B = """2026-12-12 09:03:00 WARNING slow query
2026-12-13 10:01:00 ERROR timeout
plain line without date or level
"""


class TestParse(unittest.TestCase):
    def test_datetime(self):
        self.assertIsNotNone(lt.parse_datetime("2026-12-12 09:00:01 INFO x"))
        self.assertIsNotNone(lt.parse_datetime("[2026/12/12 09:00:01] x"))
        self.assertIsNone(lt.parse_datetime("no date here"))

    def test_level(self):
        self.assertEqual(lt.parse_level("WARN slow"), "WARNING")
        self.assertEqual(lt.parse_level("FATAL boom"), "CRITICAL")
        self.assertEqual(lt.parse_level("error happened"), "ERROR")
        self.assertIsNone(lt.parse_level("nothing"))


class TestMergeTrend(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.a = os.path.join(self.tmp.name, "a.log")
        self.b = os.path.join(self.tmp.name, "b.log")
        open(self.a, "w", encoding="utf-8").write(LOG_A)
        open(self.b, "w", encoding="utf-8").write(LOG_B)

    def tearDown(self):
        self.tmp.cleanup()

    def test_merge_sorted_with_tags(self):
        out = os.path.join(self.tmp.name, "merged.log")
        s = lt.merge_logs([self.a, self.b], out)
        self.assertEqual(s["total"], 6)
        self.assertEqual(s["undated"], 1)
        lines = open(out, encoding="utf-8").read().strip().split("\n")
        self.assertIn("09:00:01", lines[0])
        self.assertIn("09:03:00", lines[1])
        self.assertIn("09:05:00", lines[2])
        self.assertTrue(lines[0].startswith("[a.log]"))
        self.assertIn("plain line", lines[-1])

    def test_merge_no_tag(self):
        out = os.path.join(self.tmp.name, "merged2.log")
        lt.merge_logs([self.a], out, tag_source=False)
        first = open(out, encoding="utf-8").readline()
        self.assertFalse(first.startswith("[a.log]"))

    def test_trend(self):
        days = lt.trend_by_day([self.a, self.b])
        self.assertEqual(days["2026-12-12"]["total"], 3)
        self.assertEqual(days["2026-12-12"]["errors"], 1)
        self.assertEqual(days["2026-12-13"]["errors"], 1)
        self.assertEqual(days["无日期"]["total"], 1)
        md = lt.trend_markdown(days)
        self.assertIn("2026-12-12", md)
        self.assertIn("33.3%", md)


class TestRotate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        now = time.time()
        self.old = os.path.join(self.tmp.name, "app-2026-11-01.log")
        self.new = os.path.join(self.tmp.name, "app.log")
        self.other = os.path.join(self.tmp.name, "readme.txt")
        for p in (self.old, self.new, self.other):
            open(p, "w", encoding="utf-8").write("x" * 100)
        os.utime(self.old, (now - 40 * 86400, now - 40 * 86400))
        os.utime(self.other, (now - 40 * 86400, now - 40 * 86400))

    def tearDown(self):
        self.tmp.cleanup()

    def test_preview_does_not_delete(self):
        res = lt.rotate_logs(self.tmp.name, days=30, apply=False)
        self.assertEqual([i["name"] for i in res["candidates"]],
                         ["app-2026-11-01.log"])
        self.assertTrue(os.path.exists(self.old))

    def test_apply_deletes_only_old_logs(self):
        res = lt.rotate_logs(self.tmp.name, days=30, apply=True)
        self.assertEqual(len(res["deleted"]), 1)
        self.assertFalse(os.path.exists(self.old))
        self.assertTrue(os.path.exists(self.new))
        self.assertTrue(os.path.exists(self.other))


if __name__ == "__main__":
    unittest.main()
