#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""password_tools 单元测试：python -m unittest test_password_tools -v"""
import string
import unittest

import password_tools as pt


class TestGenerate(unittest.TestCase):
    def test_length(self):
        pwd = pt.generate_password(length=20)
        self.assertEqual(len(pwd), 20)

    def test_each_type_present(self):
        for _ in range(20):
            pwd = pt.generate_password(length=16)
            self.assertTrue(any(c.islower() for c in pwd))
            self.assertTrue(any(c.isupper() for c in pwd))
            self.assertTrue(any(c.isdigit() for c in pwd))
            self.assertTrue(any(not c.isalnum() for c in pwd))

    def test_no_symbols(self):
        pwd = pt.generate_password(length=16, use_symbols=False)
        self.assertTrue(all(c.isalnum() for c in pwd))

    def test_exclude_ambiguous(self):
        for _ in range(20):
            pwd = pt.generate_password(length=24, exclude_ambiguous=True)
            self.assertFalse(set(pwd) & set("l1IO0o"))

    def test_randomness(self):
        pwds = {pt.generate_password(length=16) for _ in range(50)}
        self.assertEqual(len(pwds), 50)

    def test_invalid_length(self):
        with self.assertRaises(ValueError):
            pt.generate_password(length=3)

    def test_readable(self):
        pwd = pt.generate_readable(word_count=3, digits=2)
        parts = pwd.split("-")
        self.assertEqual(len(parts), 4)
        self.assertTrue(parts[-1].isdigit())
        self.assertTrue(all(p in pt.WORDS for p in parts[:3]))


class TestCheck(unittest.TestCase):
    def test_weak_password_detected(self):
        result = pt.check_password("123456")
        self.assertEqual(result["level"], "极弱")
        self.assertTrue(any("弱口令" in i for i in result["issues"]))

    def test_pure_digits_flagged(self):
        result = pt.check_password("87654321")
        self.assertTrue(any("纯数字" in i for i in result["issues"]))

    def test_keyboard_sequence_flagged(self):
        result = pt.check_password("qwerty99x")
        self.assertTrue(any("序列" in i for i in result["issues"]))

    def test_strong_password(self):
        result = pt.check_password("X9#kL2$mQ7!vR4&p")
        self.assertIn(result["level"], ("强", "很强"))
        self.assertGreater(result["entropy_bits"], 65)

    def test_entropy_ordering(self):
        weak = pt.estimate_entropy("abc123")
        strong = pt.estimate_entropy("X9#kL2$mQ7!vR4&pZ8")
        self.assertGreater(strong, weak)

    def test_repeated_chars_flagged(self):
        result = pt.check_password("aaaBBB111ccc")
        self.assertTrue(any("重复" in i for i in result["issues"]))

    def test_year_flagged(self):
        result = pt.check_password("Zhang1995abc")
        self.assertTrue(any("年份" in i for i in result["issues"]))


if __name__ == "__main__":
    unittest.main()
