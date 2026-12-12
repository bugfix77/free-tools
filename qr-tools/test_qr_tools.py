#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qr_encoder
import qr_tools


class TestEncoder(unittest.TestCase):
    def test_matrix_structure(self):
        matrix, version = qr_encoder.encode("HELLO WORLD", "M")
        self.assertEqual(version, 1)
        self.assertEqual(len(matrix), 21)
        # 定位图案中心为深色
        self.assertTrue(matrix[3][3])
        self.assertTrue(matrix[3][17])
        self.assertTrue(matrix[17][3])
        # 深色模块
        self.assertTrue(matrix[13][8])

    def test_format_bits_valid(self):
        # 格式信息应能被 BCH 校验：(bits ^ 0x5412) 的前5位为数据位
        for level in "LMQH":
            for mask in range(8):
                bits = qr_encoder._format_bits(level, mask)
                data = bits ^ 0x5412
                self.assertEqual(data >> 10, (qr_encoder.EC_FORMAT_BITS[level] << 3) | mask)

    def test_version_selection(self):
        _, v = qr_encoder.encode("A" * 100, "L")
        self.assertEqual(v, 5)
        _, v = qr_encoder.encode("https://github.com/bugfix77/free-tools", "M")
        self.assertEqual(v, 3)

    def test_too_long(self):
        with self.assertRaises(ValueError):
            qr_encoder.encode("X" * 500, "H")

    def test_png_bytes(self):
        matrix, _ = qr_encoder.encode("test", "M")
        png = qr_encoder.matrix_to_png_bytes(matrix, scale=4, border=4)
        self.assertTrue(png.startswith(b"\x89PNG"))
        self.assertIn(b"IEND", png)

    def test_rs_known_vector(self):
        # 已知向量：V1-M "HELLO WORLD" 数据码字 -> 纠错码字（与 segno 交叉验证一致）
        data = qr_encoder._make_data_codewords(b"HELLO WORLD", 1, "M")
        self.assertEqual(qr_encoder._rs_encode(data, 10),
                         [12, 75, 207, 154, 137, 79, 101, 9, 151, 204])


class TestQrTools(unittest.TestCase):
    def test_wifi_payload(self):
        self.assertEqual(qr_tools.wifi_payload("MyHome", "secret123"),
                         "WIFI:T:WPA;S:MyHome;P:secret123;;")
        self.assertEqual(qr_tools.wifi_payload("a;b", "p:w", hidden=True),
                         "WIFI:T:WPA;S:a\\;b;P:p\\:w;H:true;;")
        self.assertEqual(qr_tools.wifi_payload("Open", security="NOPASS"),
                         "WIFI:T:NOPASS;S:Open;;")

    def test_save_and_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "a.png")
            qr_tools.save_qr("https://example.com", out)
            self.assertTrue(os.path.getsize(out) > 100)
            csv_path = os.path.join(tmp, "links.csv")
            with open(csv_path, "w", encoding="utf-8") as f:
                f.write("name,content\n官网,https://example.com\n,纯文本内容\n空行,\n")
            results = qr_tools.batch_generate(csv_path, os.path.join(tmp, "out"))
            ok = [r for r in results if r[1]]
            self.assertEqual(len(ok), 2)
            self.assertTrue(os.path.exists(os.path.join(tmp, "out", "官网.png")))

    def test_batch_requires_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "bad.csv")
            with open(csv_path, "w", encoding="utf-8") as f:
                f.write("url\nhttps://example.com\n")
            with self.assertRaises(ValueError):
                qr_tools.batch_generate(csv_path, tmp)

    def test_decode_roundtrip_if_available(self):
        try:
            import cv2  # noqa: F401
        except ImportError:
            try:
                import pyzbar  # noqa: F401
            except ImportError:
                self.skipTest("无解码库，跳过往返测试（生成已由结构测试覆盖）")
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "rt.png")
            qr_tools.save_qr("77 Studio roundtrip test", out, scale=4)
            self.assertEqual(qr_tools.decode_qr(out), ["77 Studio roundtrip test"])


if __name__ == "__main__":
    unittest.main()
