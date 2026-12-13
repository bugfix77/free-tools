import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from word_tools import load_docx, cmd_to_txt, cmd_replace, cmd_tables, cmd_info


class Args:
    pass


def make_docx(path):
    from docx import Document
    doc = Document()
    doc.add_paragraph("77工作室周报：本周营收创新高。")
    doc.add_paragraph("旧名称占位符 需要替换。")
    t = doc.add_table(rows=2, cols=2)
    t.rows[0].cells[0].text = "商品"; t.rows[0].cells[1].text = "销量"
    t.rows[1].cells[0].text = "苹果"; t.rows[1].cells[1].text = "120"
    doc.save(path)


class TestWordTools(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.doc = str(Path(self.dir) / "sample.docx")
        make_docx(self.doc)

    def test_load(self):
        paras, tables, engine = load_docx(self.doc)
        self.assertIn("77工作室周报：本周营收创新高。", paras)
        self.assertEqual(tables[0][1], ["苹果", "120"])

    def test_to_txt(self):
        a = Args(); a.input = self.doc; a.out = str(Path(self.dir) / "out.txt")
        self.assertEqual(cmd_to_txt(a), 0)
        self.assertIn("营收创新高", Path(a.out).read_text(encoding="utf-8"))

    def test_replace(self):
        a = Args(); a.input = self.doc; a.out = str(Path(self.dir) / "new.docx")
        a.pairs = ["旧名称占位符=77工作室"]
        self.assertEqual(cmd_replace(a), 0)
        paras, _, _ = load_docx(a.out)
        self.assertTrue(any("77工作室 需要替换" in p for p in paras))

    def test_tables(self):
        a = Args(); a.input = self.doc; a.out_prefix = str(Path(self.dir) / "t")
        self.assertEqual(cmd_tables(a), 0)
        rows = list(csv.reader(open(f"{a.out_prefix}_table1.csv", encoding="utf-8-sig")))
        self.assertEqual(rows[0], ["商品", "销量"])

    def test_info(self):
        a = Args(); a.input = self.doc
        self.assertEqual(cmd_info(a), 0)


if __name__ == "__main__":
    unittest.main()
