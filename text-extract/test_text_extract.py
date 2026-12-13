#!/usr/bin/env python3
import os
import tempfile
import unittest

import text_extract as te

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "samples")


class TestExtract(unittest.TestCase):
    def test_docx(self):
        text, _engine = te.extract_file(os.path.join(SAMPLES, "sample_review.docx"))
        self.assertIn("季度运营复盘", text)
        self.assertIn("退款率", text)
        self.assertIn("营收", text)

    def test_xlsx(self):
        text, _engine = te.extract_file(os.path.join(SAMPLES, "sample_sales.xlsx"))
        self.assertIn("北京", text)
        self.assertIn("1026.5", text)

    def test_xlsx_stdlib_engine(self):
        text = te._xlsx_stdlib(os.path.join(SAMPLES, "sample_sales.xlsx"))
        self.assertIn("上海", text)

    def test_pdf(self):
        text, _engine = te.extract_file(os.path.join(SAMPLES, "sample_report.pdf"))
        self.assertGreater(len(text), 0)

    def test_unsupported(self):
        with self.assertRaises(ValueError):
            te.extract_file("whatever.xyz")


class TestBatchAndSearch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "all.txt")

    def tearDown(self):
        self.tmp.cleanup()

    def test_extract_all(self):
        report = te.extract_all([SAMPLES], self.out)
        self.assertEqual(len(report), 3)
        self.assertTrue(all(r["error"] is None for r in report))
        content = open(self.out, encoding="utf-8").read()
        self.assertIn("sample_review.docx", content)
        self.assertIn("季度运营复盘", content)

    def test_search_hit(self):
        hits = te.search_keyword([SAMPLES], "退款率")
        real = [h for h in hits if not h["error"]]
        self.assertGreaterEqual(len(real), 1)
        self.assertTrue(any("退款率" in h["text"] for h in real))

    def test_search_miss(self):
        hits = te.search_keyword([SAMPLES], "不存在的词xyz")
        self.assertEqual([h for h in hits if not h["error"]], [])

    def test_collect_recursive(self):
        files = te.collect_files([SAMPLES], recursive=False)
        self.assertEqual(len(files), 3)


if __name__ == "__main__":
    unittest.main()
