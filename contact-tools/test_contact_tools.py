#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""contact_tools 测试：格式统一、去重合并、vCard、报告、CLI。"""

import csv
import os
import tempfile
import unittest

import contact_tools as ct


class TestNormalizePhone(unittest.TestCase):
    def test_plain_mobile(self):
        self.assertEqual(ct.normalize_phone("13800138000"), "+8613800138000")

    def test_dashes_spaces(self):
        self.assertEqual(ct.normalize_phone("138-0013-8000"), "+8613800138000")
        self.assertEqual(ct.normalize_phone("138 0013 8000"), "+8613800138000")

    def test_0086(self):
        self.assertEqual(ct.normalize_phone("008613800138000"), "+8613800138000")

    def test_already_plus(self):
        self.assertEqual(ct.normalize_phone("+8613800138000"), "+8613800138000")

    def test_86_prefix(self):
        self.assertEqual(ct.normalize_phone("8613800138000"), "+8613800138000")

    def test_empty(self):
        self.assertEqual(ct.normalize_phone(""), "")


class TestNormalizeEmail(unittest.TestCase):
    def test_lower_and_trim(self):
        self.assertEqual(ct.normalize_email("  ZhangSan@Example.COM "),
                         "zhangsan@example.com")

    def test_valid(self):
        self.assertTrue(ct.is_valid_email("a@b.com"))
        self.assertFalse(ct.is_valid_email("a@b"))
        self.assertFalse(ct.is_valid_email("not-an-email"))
        self.assertFalse(ct.is_valid_email(""))


SAMPLE = """姓名,电话,邮箱,公司,备注
张三,138-0013-8000,ZhangSan@Example.com,,
张三,+8613800138000,zhangsan@example.com,星辰科技,老客户
李四,13912345678,lisi@test.cn,云帆贸易,
王五,,wangwu@test.cn,,
王五,,,,
赵六,13700001111,bad-email,,
"""


class TestReadAndDedupe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "contacts.csv")
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(SAMPLE)

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_normalizes(self):
        contacts = ct.read_contacts(self.path)
        self.assertEqual(len(contacts), 6)
        self.assertEqual(contacts[0]["phone"], "+8613800138000")
        self.assertEqual(contacts[0]["email"], "zhangsan@example.com")

    def test_dedupe_by_phone_merges(self):
        contacts, merges = ct.dedupe_contacts(ct.read_contacts(self.path))
        # 张三按电话合并；王五两条（一条有邮箱一条只有姓名）键不同，不合并
        names = [c["name"] for c in contacts]
        self.assertEqual(names.count("张三"), 1)
        zhang = [c for c in contacts if c["name"] == "张三"][0]
        self.assertEqual(zhang["company"], "星辰科技")  # 空字段被补全
        self.assertEqual(zhang["note"], "老客户")
        self.assertEqual(len(merges), 1)

    def test_dedupe_by_email_case_insensitive(self):
        rows = [
            {"name": "甲", "phone": "", "email": "a@b.com", "company": "", "address": "", "note": ""},
            {"name": "甲", "phone": "", "email": "a@b.com", "company": "甲公司", "address": "", "note": ""},
        ]
        contacts, merges = ct.dedupe_contacts(rows)
        self.assertEqual(len(contacts), 1)
        self.assertEqual(contacts[0]["company"], "甲公司")

    def test_english_headers(self):
        path = os.path.join(self.tmp.name, "en.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("name,phone,email,company\nAlice,13800138000,alice@x.com,ACME\n")
        contacts = ct.read_contacts(path)
        self.assertEqual(contacts[0]["name"], "Alice")
        self.assertEqual(contacts[0]["phone"], "+8613800138000")

    def test_bad_headers_raise(self):
        path = os.path.join(self.tmp.name, "bad.csv")
        with open(path, "w", encoding="utf-8") as f:
            f.write("foo,bar\n1,2\n")
        with self.assertRaises(ValueError):
            ct.read_contacts(path)


class TestOutputs(unittest.TestCase):
    def test_vcard(self):
        c = {"name": "张三", "phone": "+8613800138000", "email": "z@x.com",
             "company": "星辰,科技", "address": "", "note": "老客户"}
        v = ct.to_vcard(c)
        self.assertIn("BEGIN:VCARD", v)
        self.assertIn("FN:张三", v)
        self.assertIn("TEL;TYPE=CELL:+8613800138000", v)
        self.assertIn("ORG:星辰\\,科技", v)  # 逗号已转义
        self.assertIn("END:VCARD", v)

    def test_process_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "contacts.csv")
            with open(src, "w", encoding="utf-8") as f:
                f.write(SAMPLE)
            r = ct.process(src, os.path.join(d, "out"))
            self.assertEqual(r["total_in"], 6)
            self.assertEqual(r["kept"], 5)
            self.assertEqual(r["merges"], 1)
            self.assertEqual(r["invalid"], 1)  # bad-email
            with open(r["csv"], encoding="utf-8-sig") as f:
                rows = list(csv.reader(f))
            self.assertEqual(rows[0], ["姓名", "电话", "邮箱", "公司", "地址", "备注"])
            self.assertEqual(len(rows), 6)  # 表头 + 5 人
            with open(r["vcf"], encoding="utf-8") as f:
                self.assertEqual(f.read().count("BEGIN:VCARD"), 5)
            with open(r["report"], encoding="utf-8") as f:
                report = f.read()
            self.assertIn("bad-email", report)
            self.assertIn("张三", report)


class TestCLI(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "c.csv")
            with open(src, "w", encoding="utf-8") as f:
                f.write(SAMPLE)
            self.assertEqual(ct.main([src]), 0)
            self.assertTrue(os.path.exists(os.path.join(d, "c_clean.csv")))
            self.assertTrue(os.path.exists(os.path.join(d, "c.vcf")))
            self.assertTrue(os.path.exists(os.path.join(d, "c_report.md")))

    def test_cli_no_vcard(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "c.csv")
            with open(src, "w", encoding="utf-8") as f:
                f.write(SAMPLE)
            self.assertEqual(ct.main([src, "--no-vcard"]), 0)
            self.assertFalse(os.path.exists(os.path.join(d, "c.vcf")))

    def test_missing_file(self):
        self.assertEqual(ct.main(["/nonexistent-xyz.csv"]), 2)


if __name__ == "__main__":
    unittest.main()
