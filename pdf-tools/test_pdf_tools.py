"""pdf_tools 单元测试：python -m unittest test_pdf_tools -v"""

import tempfile
import unittest
from pathlib import Path

import pdf_tools


def make_pdf(path: Path, texts: list[str]) -> None:
    """生成一个每页带一行文字的简单PDF（优先pypdf，否则用降级引擎拼装）。"""
    if pdf_tools.HAS_PYPDF:
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        writer = PdfWriter()
        for text in texts:
            page = writer.add_blank_page(width=300, height=200)
            font = DictionaryObject()
            font.update({
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            })
            font_ref = writer._add_object(font)
            resources = DictionaryObject()
            font_dict = DictionaryObject()
            font_dict[NameObject("/F1")] = font_ref
            resources[NameObject("/Font")] = font_dict
            page[NameObject("/Resources")] = resources
            content = DecodedStreamObject()
            content.set_data(f"BT /F1 14 Tf 20 150 Td ({text}) Tj ET".encode())
            page[NameObject("/Contents")] = writer._add_object(content)
        with open(path, "wb") as fh:
            writer.write(fh)
    else:
        # 无pypdf时手写经典xref PDF
        objects = []
        page_nums = []
        next_num = 3
        font_num = next_num
        next_num += 1
        for text in texts:
            content_num = next_num
            next_num += 1
            page_num = next_num
            next_num += 1
            stream = f"BT /F1 14 Tf 20 150 Td ({text}) Tj ET".encode()
            objects.append((content_num, b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream"))
            objects.append((page_num, f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents {content_num} 0 R /Resources << /Font << /F1 {font_num} 0 R >> >> >>".encode()))
            page_nums.append(page_num)
        objects.append((font_num, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))
        kids = " ".join(f"{n} 0 R" for n in page_nums)
        objects.append((2, f"<< /Type /Pages /Kids [{kids}] /Count {len(page_nums)} >>".encode()))
        objects.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
        buf = bytearray(b"%PDF-1.4\n")
        offsets = {}
        for num, body in sorted(objects):
            offsets[num] = len(buf)
            buf += f"{num} 0 obj\n".encode() + body + b"\nendobj\n"
        xref = len(buf)
        max_num = max(offsets)
        buf += f"xref\n0 {max_num + 1}\n0000000000 65535 f \n".encode()
        for num in range(1, max_num + 1):
            buf += f"{offsets.get(num, 0):010d} 00000 n \n".encode()
        buf += f"trailer\n<< /Size {max_num + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
        path.write_bytes(bytes(buf))


class TestPdfTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.a = self.dir / "a.pdf"
        self.b = self.dir / "b.pdf"
        make_pdf(self.a, ["Hello Page One", "Hello Page Two"])
        make_pdf(self.b, ["Second File Page"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_info(self):
        info = pdf_tools.pdf_info(self.a)
        self.assertEqual(info["pages"], 2)

    def test_merge(self):
        out = self.dir / "merged.pdf"
        result = pdf_tools.merge_pdfs([self.a, self.b], out)
        self.assertEqual(result["pages"], 3)
        self.assertTrue(out.is_file())
        self.assertEqual(pdf_tools.pdf_info(out)["pages"], 3)

    def test_merge_requires_input(self):
        with self.assertRaises(ValueError):
            pdf_tools.merge_pdfs([], self.dir / "x.pdf")

    def test_split_all(self):
        result = pdf_tools.split_pdf(self.a, self.dir / "out")
        self.assertEqual(result["pages"], 2)
        for out in result["outputs"]:
            self.assertTrue(Path(out).is_file())
            self.assertEqual(pdf_tools.pdf_info(out)["pages"], 1)

    def test_split_pages_spec(self):
        result = pdf_tools.split_pdf(self.a, self.dir / "out2", pages="2")
        self.assertEqual(result["pages"], 1)
        self.assertTrue(result["outputs"][0].endswith("-p2.pdf"))

    def test_split_out_of_range(self):
        with self.assertRaises(ValueError):
            pdf_tools.split_pdf(self.a, self.dir / "out3", pages="9")

    def test_extract_text(self):
        text = pdf_tools.extract_text(self.a)
        self.assertIn("Hello Page One", text)
        self.assertIn("Hello Page Two", text)

    def test_extract_text_to_file(self):
        out = self.dir / "text.txt"
        pdf_tools.extract_text(self.b, out)
        self.assertIn("Second File Page", out.read_text(encoding="utf-8"))

    def test_fallback_engine_roundtrip(self):
        doc = pdf_tools._FallbackPdf(self.a.read_bytes())
        self.assertEqual(len(doc.pages), 2)
        built = pdf_tools._build_pdf([(doc, doc.pages[0])])
        doc2 = pdf_tools._FallbackPdf(built)
        self.assertEqual(len(doc2.pages), 1)
        self.assertIn("Hello Page One", doc2.extract_text())

    def test_cli_merge_and_info(self):
        out = self.dir / "cli.pdf"
        self.assertEqual(pdf_tools.main(["merge", str(self.a), str(self.b), "-o", str(out)]), 0)
        self.assertEqual(pdf_tools.main(["info", str(out)]), 0)


if __name__ == "__main__":
    unittest.main()
