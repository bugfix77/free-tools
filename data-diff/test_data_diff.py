import tempfile
import unittest
from pathlib import Path

import data_diff as dd

OLD = "订单号,商品,金额,状态\nA001,苹果,10,已付款\nA002,香蕉,20,已付款\nA003,橙子,30,待发货\n"
NEW = "订单号,商品,金额,状态,备注\nA001,苹果,10,已付款,\nA002,香蕉,25,已付款,涨价\nA004,葡萄,40,已付款,\n"


class TestCsvDiffKey(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        base = Path(self.d.name)
        self.old = base / "old.csv"
        self.new = base / "new.csv"
        self.old.write_text(OLD, encoding="utf-8")
        self.new.write_text(NEW, encoding="utf-8")

    def tearDown(self):
        self.d.cleanup()

    def test_added_removed_changed(self):
        r = dd.diff_csv(self.old, self.new, key="订单号")
        self.assertEqual([x["订单号"] for x in r["added"]], ["A004"])
        self.assertEqual([x["订单号"] for x in r["removed"]], ["A003"])
        self.assertEqual(len(r["changed"]), 1)
        self.assertEqual(r["changed"][0]["key"], "A002")
        ch = r["changed"][0]["changes"]
        self.assertEqual(ch, [{"field": "金额", "old": "20", "new": "25"}])
        self.assertEqual(r["added_columns"], ["备注"])
        self.assertEqual(r["unchanged"], 1)

    def test_report_mentions_changes(self):
        r = dd.diff_csv(self.old, self.new, key="订单号")
        report = dd.csv_report(r, "old.csv", "new.csv")
        self.assertIn("金额: 20 → 25", report)
        self.assertIn("新增列：备注", report)

    def test_duplicate_key_rejected(self):
        dup = Path(self.d.name) / "dup.csv"
        dup.write_text("订单号,金额\nA001,1\nA001,2\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            dd.diff_csv(dup, self.new, key="订单号")

    def test_missing_key_rejected(self):
        with self.assertRaises(ValueError):
            dd.diff_csv(self.old, self.new, key="不存在列")


class TestCsvDiffNoKey(unittest.TestCase):
    def test_multiset_diff(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            old = base / "o.csv"
            new = base / "n.csv"
            old.write_text("a,b\n1,x\n2,y\n2,y\n", encoding="utf-8")
            new.write_text("a,b\n1,x\n2,y\n3,z\n", encoding="utf-8")
            r = dd.diff_csv(old, new)
            self.assertEqual(len(r["added"]), 1)
            self.assertEqual(r["added"][0]["a"], "3")
            self.assertEqual(len(r["removed"]), 1)
            self.assertEqual(r["changed"], [])

    def test_identical_files(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            old = base / "o.csv"
            new = base / "n.csv"
            old.write_text(OLD, encoding="utf-8")
            new.write_text(OLD, encoding="utf-8")
            r = dd.diff_csv(old, new, key="订单号")
            self.assertFalse(dd._has_diff(r))
            self.assertIn("内容一致", dd.csv_report(r, "o", "n"))


class TestFolderDiff(unittest.TestCase):
    def test_added_removed_changed(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            old, new = base / "old", base / "new"
            (old / "sub").mkdir(parents=True)
            (new / "sub").mkdir(parents=True)
            (old / "same.txt").write_text("same", encoding="utf-8")
            (new / "same.txt").write_text("same", encoding="utf-8")
            (old / "gone.txt").write_text("gone", encoding="utf-8")
            (new / "fresh.txt").write_text("fresh", encoding="utf-8")
            (old / "sub" / "c.txt").write_text("v1", encoding="utf-8")
            (new / "sub" / "c.txt").write_text("v2-longer", encoding="utf-8")
            r = dd.diff_folders(old, new)
            self.assertEqual(r["added"], ["fresh.txt"])
            self.assertEqual(r["removed"], ["gone.txt"])
            self.assertEqual([c["path"] for c in r["changed"]], ["sub/c.txt"])
            self.assertEqual(r["unchanged"], 1)

    def test_same_size_different_content_detected(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            old, new = base / "old", base / "new"
            old.mkdir()
            new.mkdir()
            (old / "a.txt").write_text("aaa", encoding="utf-8")
            (new / "a.txt").write_text("bbb", encoding="utf-8")
            r = dd.diff_folders(old, new)
            self.assertEqual(len(r["changed"]), 1)


class TestCli(unittest.TestCase):
    def test_csv_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            old, new = base / "o.csv", base / "n.csv"
            old.write_text(OLD, encoding="utf-8")
            new.write_text(NEW, encoding="utf-8")
            self.assertEqual(dd.main(["csv", str(old), str(new), "--key", "订单号"]), 1)
            self.assertEqual(dd.main(["csv", str(old), str(new), "--key", "订单号",
                                      "--exit-zero"]), 0)
            self.assertEqual(dd.main(["csv", str(old), str(old), "--key", "订单号"]), 0)


if __name__ == "__main__":
    unittest.main()
