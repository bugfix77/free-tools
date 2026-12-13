#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import tempfile
import unittest
from pathlib import Path

import text_tools as tt


class TextToolsTest(unittest.TestCase):
    def test_count_mixed(self):
        stats = tt.count_stats("你好 world\n第二行 test 123")
        self.assertEqual(stats["中文字符"], 5)
        self.assertEqual(stats["英文单词"], 2)
        self.assertEqual(stats["数字字符"], 3)
        self.assertEqual(stats["行数"], 2)

    def test_count_paragraphs(self):
        stats = tt.count_stats("第一段。\n\n第二段。")
        self.assertEqual(stats["段落数"], 2)

    def test_convert_to_simplified(self):
        out, changed = tt.convert_text("這是一個測試，學習計算機與數據分析。", "simplified")
        self.assertEqual(out, "这是一个测试，学习计算机与数据分析。")
        self.assertGreater(changed, 0)

    def test_convert_to_traditional(self):
        out, _ = tt.convert_text("学习计算机", "traditional")
        self.assertEqual(out, "學習計算機")

    def test_convert_keeps_plain_text(self):
        out, changed = tt.convert_text("Hello 123", "simplified")
        self.assertEqual(out, "Hello 123")
        self.assertEqual(changed, 0)

    def test_case_modes(self):
        self.assertEqual(tt.apply_case("Hello World", "upper"), "HELLO WORLD")
        self.assertEqual(tt.apply_case("Hello World", "lower"), "hello world")
        self.assertEqual(tt.apply_case("hello world", "title"), "Hello World")
        self.assertEqual(tt.apply_case("AbC", "swap"), "aBc")

    def test_diff(self):
        diff, added, removed, ratio = tt.diff_texts("第一行\n第二行\n", "第一行\n改过的行\n第三行\n")
        self.assertEqual(added, 2)
        self.assertEqual(removed, 1)
        self.assertIn("改过的行", diff)
        self.assertLess(ratio, 1.0)

    def test_diff_identical(self):
        diff, added, removed, ratio = tt.diff_texts("一样\n", "一样\n")
        self.assertEqual(diff, "")
        self.assertEqual(ratio, 1.0)

    def test_cli_count_and_convert(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.txt"
            p.write_text("繁體中文測試", encoding="utf-8")
            out = Path(d) / "b.txt"
            self.assertEqual(tt.main(["convert", str(p), "--to", "simplified", "-o", str(out)]), 0)
            self.assertEqual(out.read_text(encoding="utf-8"), "繁体中文测试")
            self.assertEqual(tt.main(["count", str(p)]), 0)


if __name__ == "__main__":
    unittest.main()
