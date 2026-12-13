#!/usr/bin/env python3
"""email_tools 测试。运行：python -m unittest test_email_tools -v"""

import os
import tempfile
import unittest

import email_tools as et


class CheckEmailTest(unittest.TestCase):
    def test_valid(self):
        for a in ("zhangsan@example.com", "a.b+c@sub.example.co.cn",
                  "user_1@qq.com", "x@a-b.example.org"):
            ok, _ = et.check_email(a)
            self.assertTrue(ok, a)

    def test_invalid_reasons(self):
        cases = {
            "": "为空",
            "no-at.example.com": "恰好包含一个",
            "a@@b.com": "恰好包含一个",
            ".a@b.com": "开头或结尾",
            "a..b@c.com": "连续的点",
            "a b@c.com": "非法字符",
            "a@localhost": "缺少点",
            "a@b.c": "顶级域名",
            "a@-bad.com": "域名段不合法",
        }
        for addr, frag in cases.items():
            ok, reason = et.check_email(addr)
            self.assertFalse(ok, addr)
            self.assertIn(frag, reason, addr)

    def test_typo_suggestion(self):
        ok, reason = et.check_email("zhangsan@gamil.com")
        self.assertFalse(ok)
        self.assertIn("gmail.com", reason)

    def test_read_addresses_txt_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            txt = os.path.join(d, "a.txt")
            with open(txt, "w", encoding="utf-8") as f:
                f.write("a@example.com\n\nb@example.com\n")
            self.assertEqual(et.read_addresses(txt),
                             ["a@example.com", "b@example.com"])
            csvp = os.path.join(d, "a.csv")
            with open(csvp, "w", encoding="utf-8") as f:
                f.write("姓名,邮箱\n张三,c@example.com\n")
            self.assertEqual(et.read_addresses(csvp), ["c@example.com"])


class DraftsTest(unittest.TestCase):
    TEMPLATE = ("Subject: {name}你好，{product}已发货\n"
                "\n"
                "{name}您好：\n您的订单 {order_id} 已发货，单号 {tracking}。\n")

    def test_generate_and_problems(self):
        rows = [
            {"name": "张三", "email": "zhangsan@example.com",
             "product": "保温杯", "order_id": "A1001", "tracking": "SF123"},
            {"name": "李四", "email": "lisi@gamil.com",
             "product": "保温杯", "order_id": "A1002", "tracking": "SF124"},
            {"name": "王五", "email": "wangwu@example.com",
             "product": "保温杯", "order_id": "A1003"},  # 缺 tracking
        ]
        with tempfile.TemporaryDirectory() as d:
            made, problems = et.generate_drafts(self.TEMPLATE, rows, d)
            self.assertEqual(len(made), 1)
            self.assertEqual(len(problems), 2)
            with open(made[0], encoding="utf-8") as f:
                text = f.read()
            self.assertIn("收件人：zhangsan@example.com", text)
            self.assertIn("主题：张三你好，保温杯已发货", text)
            self.assertIn("订单 A1001 已发货，单号 SF123", text)
            reasons = " ".join(r for _, _, r in problems)
            self.assertIn("邮箱不合法", reasons)
            self.assertIn("缺少模板字段：tracking", reasons)

    def test_eml_format_and_subject_override(self):
        rows = [{"name": "张三", "email": "zhangsan@example.com"}]
        with tempfile.TemporaryDirectory() as d:
            made, problems = et.generate_drafts(
                "正文 {name}", rows, d,
                subject_override="给{name}的通知", fmt="eml")
            self.assertEqual(problems, [])
            with open(made[0], encoding="utf-8") as f:
                text = f.read()
            self.assertIn("To: zhangsan@example.com", text)
            self.assertIn("Subject: 给张三的通知", text)

    def test_parse_template_chinese_subject(self):
        subject, body = et.parse_template("主题：你好\n\n正文第一行")
        self.assertEqual(subject, "你好")
        self.assertEqual(body, "正文第一行")


class SignatureTest(unittest.TestCase):
    def test_text(self):
        sig = et.make_signature("张三", title="运营", company="77工作室",
                                phone="13800000000", email="a@example.com",
                                website="https://example.com")
        self.assertIn("张三", sig)
        self.assertIn("运营 · 77工作室", sig)
        self.assertIn("13800000000 | a@example.com | https://example.com", sig)

    def test_html_escapes(self):
        sig = et.make_signature("<script>", company="A&B", fmt="html")
        self.assertIn("&lt;script&gt;", sig)
        self.assertIn("A&amp;B", sig)
        self.assertNotIn("<script>", sig)

    def test_name_only(self):
        self.assertEqual(et.make_signature("张三"), "张三")


if __name__ == "__main__":
    unittest.main()
