import tempfile
import unittest
import zipfile
from pathlib import Path

import zip_tools


class TestZipTools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "docs"
        (self.src / "sub").mkdir(parents=True)
        (self.src / "a.txt").write_text("hello " * 100, encoding="utf-8")
        (self.src / "sub" / "b.txt").write_text("world", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_compress_and_list(self):
        out, count = zip_tools.compress(self.src)
        self.assertEqual(count, 2)
        self.assertTrue(out.exists())
        rows = zip_tools.list_contents(out)
        names = [r[0] for r in rows]
        self.assertIn("a.txt", names)
        self.assertIn("sub/b.txt", names)
        self.assertFalse(any(r[3] for r in rows))

    def test_extract_roundtrip(self):
        out, _ = zip_tools.compress(self.src)
        dest = self.root / "out"
        done, skipped = zip_tools.extract(out, dest)
        self.assertEqual(done, 2)
        self.assertEqual(skipped, [])
        self.assertEqual((dest / "a.txt").read_text(encoding="utf-8"), "hello " * 100)
        self.assertEqual((dest / "sub" / "b.txt").read_text(encoding="utf-8"), "world")

    def test_extract_no_overwrite(self):
        out, _ = zip_tools.compress(self.src)
        dest = self.root / "out"
        zip_tools.extract(out, dest)
        done, _ = zip_tools.extract(out, dest)
        self.assertEqual(done, 2)
        self.assertTrue((dest / "a(1).txt").exists())

    def test_path_traversal_blocked(self):
        evil = self.root / "evil.zip"
        with zipfile.ZipFile(evil, "w") as zf:
            zf.writestr("../evil.txt", "pwned")
            zf.writestr("good.txt", "ok")
        dest = self.root / "safe"
        done, skipped = zip_tools.extract(evil, dest)
        self.assertEqual(done, 1)
        self.assertEqual(skipped, ["../evil.txt"])
        self.assertFalse((self.root / "evil.txt").exists())
        self.assertTrue((dest / "good.txt").exists())

    def test_compress_no_overwrite(self):
        out1, _ = zip_tools.compress(self.src)
        out2, _ = zip_tools.compress(self.src)
        self.assertNotEqual(out1, out2)
        self.assertTrue(out1.exists() and out2.exists())

    def test_invalid_zip(self):
        bad = self.root / "bad.zip"
        bad.write_text("not a zip", encoding="utf-8")
        with self.assertRaises(SystemExit):
            zip_tools.list_contents(bad)


if __name__ == "__main__":
    unittest.main()
