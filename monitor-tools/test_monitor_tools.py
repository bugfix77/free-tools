#!/usr/bin/env python3
"""monitor_tools 测试（本地HTTP服务实测，不依赖外网）。运行：python -m unittest test_monitor_tools -v"""

import http.server
import json
import os
import socket
import tempfile
import threading
import unittest

import monitor_tools as mt


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        elif self.path == "/slow":
            import time
            time.sleep(0.3)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"slow")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever,
                                      daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_check_ok_and_404(self):
        r = mt.check_url(self.base + "/ok", timeout=5)
        self.assertTrue(r["ok"])
        self.assertEqual(r["status"], 200)
        r = mt.check_url(self.base + "/missing", timeout=5)
        self.assertFalse(r["ok"])
        self.assertEqual(r["status"], 404)

    def test_check_expect(self):
        r = mt.check_url(self.base + "/missing", timeout=5, expect={404})
        self.assertTrue(r["ok"])

    def test_check_down(self):
        # 找一个没人监听的端口
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        dead = s.getsockname()[1]
        s.close()
        r = mt.check_url(f"http://127.0.0.1:{dead}/", timeout=2)
        self.assertFalse(r["ok"])
        self.assertIsNone(r["status"])
        self.assertTrue(r["error"])

    def test_port_open_and_closed(self):
        r = mt.check_port("127.0.0.1", self.port, timeout=2)
        self.assertTrue(r["ok"])
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        dead = s.getsockname()[1]
        s.close()
        r = mt.check_port("127.0.0.1", dead, timeout=2)
        self.assertFalse(r["ok"])

    def test_watch_rounds_and_alerts(self):
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "alerts.log")
            save = os.path.join(d, "results.jsonl")
            out = []
            rounds = mt.watch([self.base + "/missing"], interval=0, rounds=2,
                              timeout=5, alert_log=log, save=save,
                              sleep=lambda s: None, out=out.append)
            self.assertEqual(rounds, 2)
            # DOWN 只在状态变化时报一次
            self.assertEqual(sum("DOWN" in line for line in out), 1)
            with open(log, encoding="utf-8") as f:
                self.assertIn("[DOWN]", f.read())
            rows = mt.load_results(save)
            self.assertEqual(len(rows), 2)


class LogicTest(unittest.TestCase):
    def test_monitor_state_changes(self):
        mon = mt.Monitor(slow_ms=100)
        def res(ok, ms=50):
            return {"ts": "2026-12-13 08:00:00", "url": "https://x.example",
                    "status": 200 if ok else 500, "ms": ms,
                    "ok": ok, "error": "" if ok else "HTTP 500"}
        self.assertEqual([k for k, _ in mon.feed(res(True))], [])
        self.assertEqual([k for k, _ in mon.feed(res(False))], ["DOWN"])
        self.assertEqual([k for k, _ in mon.feed(res(False))], [])
        self.assertEqual([k for k, _ in mon.feed(res(True))], ["RECOVERED"])
        self.assertEqual([k for k, _ in mon.feed(res(True, ms=500))], ["SLOW"])

    def test_parse_host_port(self):
        self.assertEqual(mt.parse_host_port("8080"), ("127.0.0.1", 8080))
        self.assertEqual(mt.parse_host_port("example.com:443"),
                         ("example.com", 443))

    def test_report(self):
        rows = [
            {"ts": "2026-12-13 08:00:00", "url": "https://a.example",
             "status": 200, "ms": 100, "ok": True, "error": ""},
            {"ts": "2026-12-13 08:01:00", "url": "https://a.example",
             "status": 500, "ms": 200, "ok": False, "error": "HTTP 500"},
            {"ts": "2026-12-13 08:02:00", "url": "https://a.example",
             "status": 200, "ms": 300, "ok": True, "error": ""},
        ]
        text = mt.build_report(rows)
        self.assertIn("66.7%", text)
        self.assertIn("200ms", text)  # 平均耗时
        self.assertIn("故障记录", text)
        self.assertIn("HTTP 500", text)

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.jsonl")
            mt.save_results([{"ts": "t", "url": "u", "status": 200,
                              "ms": 1, "ok": True, "error": ""}], p)
            rows = mt.load_results(p)
            self.assertEqual(rows[0]["url"], "u")

    def test_read_url_list(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "u.txt")
            with open(p, "w", encoding="utf-8") as f:
                f.write("# 注释\nhttps://a.example\n\nhttps://b.example\n")
            self.assertEqual(mt.read_url_list(p),
                             ["https://a.example", "https://b.example"])


if __name__ == "__main__":
    unittest.main()
