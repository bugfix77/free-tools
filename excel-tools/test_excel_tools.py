import csv
import tempfile
import unittest
from pathlib import Path

from excel_tools import (
    parse_number,
    pivot,
    read_table,
    sanitize_filename,
    split_by_column,
    split_sheets,
)


def _write_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


class TestExcelTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_sanitize_filename(self):
        self.assertEqual(sanitize_filename("上海/浦东"), "上海_浦东")
        self.assertEqual(sanitize_filename('a:b*c?"<>|'), "a_b_c_____")
        self.assertEqual(sanitize_filename(""), "未命名")
        self.assertLessEqual(len(sanitize_filename("x" * 100)), 50)

    def test_parse_number(self):
        self.assertEqual(parse_number("1,499.00"), 1499.0)
        self.assertEqual(parse_number("¥66"), 66.0)
        self.assertEqual(parse_number("12.5%"), 0.125)
        self.assertEqual(parse_number(42), 42.0)
        self.assertIsNone(parse_number("abc"))
        self.assertIsNone(parse_number(""))
        self.assertIsNone(parse_number(None))

    def test_pivot_sum(self):
        rows = [
            {"城市": "上海", "金额": "100"},
            {"城市": "上海", "金额": 50.5},
            {"城市": "北京", "金额": "1,000"},
        ]
        headers, out = pivot(rows, ["城市"], "金额", "sum")
        self.assertEqual(headers, ["城市", "金额_求和"])
        result = {r["城市"]: r["金额_求和"] for r in out}
        self.assertEqual(result["上海"], 150.5)
        self.assertEqual(result["北京"], 1000)

    def test_pivot_count_and_avg(self):
        rows = [
            {"品类": "食品", "金额": "10"},
            {"品类": "食品", "金额": "20"},
            {"品类": "食品", "金额": "坏数据"},
            {"品类": "数码", "金额": "100"},
        ]
        _, out_count = pivot(rows, ["品类"], None, "count")
        counts = {r["品类"]: r["计数"] for r in out_count}
        self.assertEqual(counts, {"食品": 3, "数码": 1})
        _, out_avg = pivot(rows, ["品类"], "金额", "avg")
        avgs = {r["品类"]: r["金额_平均"] for r in out_avg}
        self.assertEqual(avgs["食品"], 15)  # 坏数据跳过，(10+20)/2
        self.assertEqual(avgs["数码"], 100)

    def test_pivot_two_group_cols_min_max(self):
        rows = [
            {"城市": "上海", "品类": "食品", "金额": "30"},
            {"城市": "上海", "品类": "食品", "金额": "70"},
            {"城市": "上海", "品类": "数码", "金额": "500"},
        ]
        headers, out = pivot(rows, ["城市", "品类"], "金额", "max")
        self.assertEqual(headers, ["城市", "品类", "金额_最大"])
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["金额_最大"], 70)

    def test_pivot_bad_agg(self):
        with self.assertRaises(ValueError):
            pivot([], ["城市"], "金额", "median")

    def test_split_by_column_csv(self):
        src = self.dir / "orders.csv"
        _write_csv(src, ["订单号", "城市", "金额"], [
            ["A1", "上海", "10"],
            ["A2", "北京", "20"],
            ["A3", "上海", "30"],
            ["A4", "", "40"],
        ])
        outdir = self.dir / "out"
        results = split_by_column(src, "城市", outdir, fmt="csv")
        labels = {label: n for label, _, n in results}
        self.assertEqual(labels, {"上海": 2, "北京": 1, "未分类": 1})
        for _, path, _ in results:
            self.assertTrue(path.exists())
        headers, rows = read_table(outdir / "orders_上海.csv")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["订单号"], "A1")

    def test_split_by_missing_column(self):
        src = self.dir / "orders.csv"
        _write_csv(src, ["订单号"], [["A1"]])
        with self.assertRaises(ValueError):
            split_by_column(src, "城市", self.dir / "out")

    def test_split_sheets_xlsx(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("openpyxl 未安装")
        src = self.dir / "book.xlsx"
        wb = Workbook()
        ws = wb.active
        ws.title = "一月"
        ws.append(["产品", "销量"])
        ws.append(["茶", 10])
        ws.append(["咖啡", 5])
        ws2 = wb.create_sheet("二月")
        ws2.append(["产品", "销量"])
        ws2.append(["茶", 12])
        wb.save(src)
        results = split_sheets(src, self.dir / "out", fmt="xlsx")
        self.assertEqual(len(results), 2)
        by_sheet = {sheet: n for sheet, _, n in results}
        self.assertEqual(by_sheet, {"一月": 2, "二月": 1})
        _, rows = read_table(self.dir / "out" / "book_一月.xlsx")
        self.assertEqual(rows[0]["产品"], "茶")

    def test_split_sheets_rejects_csv(self):
        src = self.dir / "orders.csv"
        _write_csv(src, ["a"], [["1"]])
        with self.assertRaises(ValueError):
            split_sheets(src, self.dir / "out")

    def test_read_table_xlsx_sheet_choice(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("openpyxl 未安装")
        src = self.dir / "book.xlsx"
        wb = Workbook()
        wb.active.title = "甲"
        wb.active.append(["x"])
        wb.active.append(["1"])
        ws2 = wb.create_sheet("乙")
        ws2.append(["y"])
        ws2.append(["2"])
        wb.save(src)
        headers, rows = read_table(src, sheet="乙")
        self.assertEqual(headers, ["y"])
        self.assertEqual(rows[0]["y"], "2")
        with self.assertRaises(ValueError):
            read_table(src, sheet="不存在")


if __name__ == "__main__":
    unittest.main()
