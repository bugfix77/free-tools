#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text_dedupe as td


class TestDedupe(unittest.TestCase):
    def test_exact_dedupe_keeps_order(self):
        kept, stats = td.dedupe_lines(["a", "b", "a", "c", "b"])
        self.assertEqual(kept, ["a", "b", "c"])
        self.assertEqual(stats["exact_dupes"], 2)

    def test_empty_and_whitespace(self):
        kept, stats = td.dedupe_lines(["  a  ", "", "   ", "a"])
        self.assertEqual(kept, ["a"])
        self.assertEqual(stats["empty_dropped"], 2)
        self.assertEqual(stats["exact_dupes"], 1)

    def test_case_insensitive(self):
        kept, _ = td.dedupe_lines(["Apple", "apple", "APPLE"], case_sensitive=False)
        self.assertEqual(kept, ["Apple"])

    def test_similar_merge(self):
        lines = ["北京市朝阳区建国路88号", "北京市朝阳区建国路88号 ", "北京市朝阳区建国路89号", "上海市浦东新区"]
        kept, stats = td.dedupe_lines(lines, similar_threshold=0.9)
        self.assertEqual(len(kept), 2)
        self.assertEqual(stats["similar_merged"], 1)
        self.assertEqual(stats["merged_pairs"][0][1], "北京市朝阳区建国路88号")

    def test_strip_special(self):
        kept, _ = td.dedupe_lines(["你好★世界", "你好世界"], strip_special=True)
        self.assertEqual(kept, ["你好世界"])

    def test_report(self):
        _, stats = td.dedupe_lines(["a", "a", ""])
        report = td.build_report(stats)
        self.assertIn("总行数：3", report)
        self.assertIn("精确重复删除：1", report)

    def test_process_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "list.txt")
            with open(src, "w", encoding="utf-8") as f:
                f.write("张三\n李四\n张三\n\n王五\n")
            out, stats, _ = td.process_file(src)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), "张三\n李四\n王五\n")
            self.assertEqual(stats["kept"], 3)


if __name__ == "__main__":
    unittest.main()
