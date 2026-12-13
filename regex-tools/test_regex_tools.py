import unittest

from regex_tools import (
    PATTERNS,
    check_value,
    compile_pattern,
    extract_items,
    find_matches,
    highlight_text,
    validate_id_card,
)


class TestRegexTools(unittest.TestCase):
    def test_find_matches_positions(self):
        matches = find_matches("a1b22c333", r"\d+")
        self.assertEqual([m["match"] for m in matches], ["1", "22", "333"])
        self.assertEqual((matches[1]["start"], matches[1]["end"]), (3, 5))

    def test_find_matches_groups(self):
        matches = find_matches("2026-12-13", r"(\d{4})-(\d{2})-(\d{2})")
        self.assertEqual(matches[0]["groups"], ["2026", "12", "13"])

    def test_highlight(self):
        out, count = highlight_text("电话13800138000备用", PATTERNS["mobile"][0])
        self.assertEqual(count, 1)
        self.assertIn("【13800138000】", out)

    def test_flags_ignore_case(self):
        self.assertEqual(len(find_matches("AbC", "abc", "i")), 1)
        self.assertEqual(len(find_matches("AbC", "abc")), 0)

    def test_bad_pattern_raises(self):
        with self.assertRaises(ValueError):
            compile_pattern("([")
        with self.assertRaises(ValueError):
            compile_pattern("a", "z")

    def test_extract_emails_dedupe(self):
        text = "联系 a@x.com 或 b@y.cn，再发 a@x.com 一次"
        self.assertEqual(extract_items(text, "emails"), ["a@x.com", "b@y.cn"])

    def test_extract_urls_trim_punct(self):
        text = "看 https://example.com/help。还有 http://a.b/c,"
        items = extract_items(text, "urls")
        self.assertEqual(items, ["https://example.com/help", "http://a.b/c"])

    def test_extract_numbers(self):
        items = extract_items("共 1,299.00 元，3 件，温度 -5 度", "numbers")
        self.assertEqual(items, ["1,299.00", "3", "-5"])

    def test_extract_mobiles_and_ips(self):
        text = "13800138000 从 192.168.1.10 登录，13800138000 重复"
        self.assertEqual(extract_items(text, "mobiles"), ["13800138000"])
        self.assertEqual(extract_items(text, "ips"), ["192.168.1.10"])

    def test_extract_bad_kind(self):
        with self.assertRaises(ValueError):
            extract_items("x", "videos")

    def test_check_mobile(self):
        self.assertTrue(check_value("mobile", "13800138000")[0])
        self.assertFalse(check_value("mobile", "12345678901")[0])
        self.assertFalse(check_value("mobile", "1380013800")[0])

    def test_check_email(self):
        self.assertTrue(check_value("email", "a.b+c@example.com")[0])
        self.assertFalse(check_value("email", "a@b")[0])
        self.assertFalse(check_value("email", "a b@c.com")[0])

    def test_validate_id_card_checksum(self):
        ok, _ = validate_id_card("11010519491231002X")
        self.assertTrue(ok)
        ok, detail = validate_id_card("110105194912310021")
        self.assertFalse(ok)
        self.assertIn("X", detail)
        ok, _ = validate_id_card("110105491231002")
        self.assertTrue(ok)  # 15 位旧版只验格式
        self.assertFalse(validate_id_card("12345")[0])

    def test_check_id_card_via_check_value(self):
        self.assertTrue(check_value("id_card", "11010519491231002X")[0])
        self.assertFalse(check_value("id_card", "110105194912310021")[0])

    def test_check_ipv4(self):
        self.assertTrue(check_value("ipv4", "192.168.0.1")[0])
        self.assertFalse(check_value("ipv4", "999.1.1.1")[0])


if __name__ == "__main__":
    unittest.main()
