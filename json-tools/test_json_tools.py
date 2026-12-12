import json
import unittest

from json_tools import (
    csv_to_json_data,
    extract_path,
    format_json_text,
    json_to_csv_text,
    minify_json_text,
    parse_path,
    validate_json_text,
)


class TestJsonTools(unittest.TestCase):
    def test_format(self):
        out = format_json_text('{"a":1,"b":[1,2]}')
        data = json.loads(out)
        self.assertEqual(data, {"a": 1, "b": [1, 2]})
        self.assertIn("\n", out)

    def test_format_chinese_not_escaped(self):
        out = format_json_text('{"名":"茶"}')
        self.assertIn("茶", out)

    def test_minify(self):
        out = minify_json_text('{ "a" : 1, "b" : [1, 2] }')
        self.assertEqual(out, '{"a":1,"b":[1,2]}')

    def test_validate_ok(self):
        ok, info = validate_json_text('{"a": 1}')
        self.assertTrue(ok)
        self.assertIn("对象", info["detail"])

    def test_validate_error_locates(self):
        ok, info = validate_json_text('{\n  "a": 1,\n  "b": }')
        self.assertFalse(ok)
        self.assertEqual(info["line"], 3)
        self.assertGreaterEqual(info["col"], 1)
        self.assertIn("^", info["pointer"])

    def test_json_to_csv(self):
        data = [{"name": "茶", "price": 10}, {"name": "杯", "price": 5, "extra": "x"}]
        text = json_to_csv_text(data)
        lines = text.strip().splitlines()
        self.assertEqual(lines[0], "name,price,extra")
        self.assertEqual(lines[1], "茶,10,")
        self.assertEqual(lines[2], "杯,5,x")

    def test_json_to_csv_nested(self):
        data = [{"a": {"b": 1}, "tags": ["x", "y"]}]
        text = json_to_csv_text(data)
        self.assertIn("a.b", text)
        self.assertIn("x;y", text)

    def test_csv_to_json_infer(self):
        data = csv_to_json_data("name,price,ok\n茶,10,true\n杯,5.5,false\n")
        self.assertEqual(data[0], {"name": "茶", "price": 10, "ok": True})
        self.assertEqual(data[1]["price"], 5.5)

    def test_csv_to_json_no_infer(self):
        data = csv_to_json_data("a\n10\n", infer=False)
        self.assertEqual(data[0]["a"], "10")

    def test_roundtrip_csv_json_csv(self):
        data = csv_to_json_data("name,price\n茶,10\n")
        text = json_to_csv_text(data)
        self.assertIn("茶,10", text)

    def test_parse_path(self):
        self.assertEqual(parse_path("a.b[0].c"), ["a", "b", 0, "c"])
        self.assertEqual(parse_path("$.a.1"), ["a", 1])
        self.assertEqual(parse_path("a['x y']"), ["a", "x y"])

    def test_extract_path(self):
        data = {"data": {"items": [{"name": "茶"}]}}
        self.assertEqual(extract_path(data, "data.items[0].name"), "茶")
        self.assertEqual(extract_path(data, "$.data.items.0.name"), "茶")

    def test_extract_path_missing(self):
        with self.assertRaises(KeyError):
            extract_path({"a": 1}, "b.c")


if __name__ == "__main__":
    unittest.main()
