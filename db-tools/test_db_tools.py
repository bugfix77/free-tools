#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""db_tools 测试。"""

import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import db_tools

HERE = Path(__file__).parent
SAMPLE = HERE / "sample_orders.csv"


class TestDbTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        self.conn = db_tools.connect(self.db)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_import_and_types(self):
        result = db_tools.import_csv(self.conn, SAMPLE, table="订单")
        self.assertEqual(result["rows"], 6)
        types = dict(result["columns"])
        self.assertEqual(types["订单号"], "TEXT")   # 前导零保持文本
        self.assertEqual(types["金额"], "REAL")
        self.assertEqual(types["数量"], "INTEGER")
        row = self.conn.execute(
            'SELECT 订单号 FROM "订单" ORDER BY 订单号 LIMIT 1').fetchone()
        self.assertEqual(row[0], "00123")

    def test_tables_and_schema(self):
        db_tools.import_csv(self.conn, SAMPLE, table="订单")
        tables = db_tools.list_tables(self.conn)
        self.assertEqual(tables[0]["name"], "订单")
        self.assertEqual(tables[0]["rows"], 6)
        schema = db_tools.table_schema(self.conn, "订单")
        self.assertEqual(len(schema["columns"]), 5)
        self.assertIsNone(db_tools.table_schema(self.conn, "不存在"))

    def test_query_aggregate(self):
        db_tools.import_csv(self.conn, SAMPLE, table="订单")
        headers, rows, _ = db_tools.run_query(
            self.conn,
            'SELECT 城市, SUM(金额*数量) AS 总额 FROM "订单" '
            'GROUP BY 城市 ORDER BY 总额 DESC')
        self.assertEqual(headers, ["城市", "总额"])
        self.assertEqual(rows[0][0], "北京")  # 459.5+189*3=1026.5 最高
        self.assertAlmostEqual(rows[0][1], 1026.5)

    def test_append_mode(self):
        db_tools.import_csv(self.conn, SAMPLE, table="订单")
        db_tools.import_csv(self.conn, SAMPLE, table="订单", mode="append")
        count = self.conn.execute('SELECT COUNT(*) FROM "订单"').fetchone()[0]
        self.assertEqual(count, 12)

    def test_export_roundtrip(self):
        db_tools.import_csv(self.conn, SAMPLE, table="订单")
        out = Path(self.tmp.name) / "out.csv"
        count = db_tools.export_table(self.conn, "订单", out)
        self.assertEqual(count, 6)
        with open(out, encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ["订单号", "城市", "商品", "金额", "数量"])
        self.assertEqual(rows[1][0], "00123")

    def test_cli_flow(self):
        db = str(Path(self.tmp.name) / "cli.db")
        r = subprocess.run(
            [sys.executable, str(HERE / "db_tools.py"), "import", db,
             str(SAMPLE), "--table", "订单"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("导入完成", r.stdout)
        r = subprocess.run(
            [sys.executable, str(HERE / "db_tools.py"), "query", db,
             'SELECT 城市 FROM "订单" WHERE 金额>400'],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("北京", r.stdout)
        self.assertIn("共 2 行", r.stdout)
        out = str(Path(self.tmp.name) / "q.csv")
        r = subprocess.run(
            [sys.executable, str(HERE / "db_tools.py"), "query", db,
             'SELECT * FROM "订单"', "-o", out], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(Path(out).exists())


if __name__ == "__main__":
    unittest.main()
