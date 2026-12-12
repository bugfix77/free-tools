#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web_snapshot 测试（本地 HTTP 服务，不依赖外网）。运行：python -m unittest test_web_snapshot -v"""
import http.server
import os
import tempfile
import threading
import unittest

import web_snapshot as ws

SAMPLE_HTML = """<!DOCTYPE html><html><head><title>示例页面标题</title>
<style>.x{color:red}</style><script>alert(1)</script></head>
<body><h1>主标题</h1><p>第一段正文，讲工具用法。</p><p>第二段正文。</p></body></html>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/missing":
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"not found")
            return
        body = SAMPLE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class TestExtract(unittest.TestCase):
    def test_extract_text_and_title(self):
        text, title = ws.extract_text_and_title(SAMPLE_HTML)
        self.assertEqual(title, "示例页面标题")
        self.assertIn("第一段正文", text)
        self.assertNotIn("alert", text)
        self.assertNotIn("color:red", text)

    def test_safe_name(self):
        self.assertNotIn("/", ws.safe_name("https://example.com/a/b?x=1"))

    def test_reject_non_http(self):
        r = ws.fetch("ftp://example.com/file")
        self.assertIsNone(r["status"])
        self.assertIn("http", r["error"])


class TestWithLocalServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def url(self, path="/"):
        return f"http://127.0.0.1:{self.port}{path}"

    def test_fetch_ok(self):
        r = ws.fetch(self.url())
        self.assertEqual(r["status"], 200)
        self.assertEqual(r["title"], "示例页面标题")
        self.assertGreater(r["size"], 0)

    def test_fetch_404(self):
        r = ws.fetch(self.url("/missing"))
        self.assertEqual(r["status"], 404)
        self.assertIn("404", r["error"])

    def test_snapshot_saves_files(self):
        with tempfile.TemporaryDirectory() as d:
            r = ws.snapshot(self.url(), out_dir=d)
            self.assertTrue(os.path.exists(r["html_file"]))
            self.assertTrue(os.path.exists(r["txt_file"]))
            text = open(r["txt_file"], encoding="utf-8").read()
            self.assertIn("第二段正文", text)
            meta = open(r["meta_file"], encoding="utf-8").read()
            self.assertIn("状态码：200", meta)

    def test_check_report(self):
        results = ws.check_urls([self.url(), self.url("/missing")])
        report = ws.build_check_report(results)
        self.assertIn("正常（2xx/3xx）：1/2", report)
        self.assertIn("示例页面标题", report)

    def test_read_url_list(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("# 注释\nhttps://example.com\n\nhttps://example.org\n")
            path = f.name
        try:
            self.assertEqual(ws.read_url_list(path),
                             ["https://example.com", "https://example.org"])
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
