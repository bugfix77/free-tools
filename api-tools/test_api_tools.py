import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from api_tools import request, fmt_body, cmd_test, cmd_check


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            body = json.dumps({"status": "ok", "n": 42}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404); self.end_headers()
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length)
        body = json.dumps({"echo": data.decode()}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a):
        pass


class Args:
    pass


class TestApiTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_get_ok(self):
        r = request("GET", f"{self.base}/ok")
        self.assertTrue(r["ok"]); self.assertEqual(r["status"], 200)
        self.assertEqual(json.loads(r["body"])["n"], 42)

    def test_404(self):
        r = request("GET", f"{self.base}/missing")
        self.assertFalse(r["ok"]); self.assertEqual(r["status"], 404)

    def test_post(self):
        r = request("POST", f"{self.base}/ok", data='{"a":1}')
        self.assertTrue(r["ok"])
        self.assertIn('"a":1', json.loads(r["body"])["echo"])

    def test_fmt(self):
        self.assertIn("\n", fmt_body('{"a":1}'))
        self.assertEqual(fmt_body("plain"), "plain")

    def test_check_report(self):
        f = Path(tempfile.mkdtemp()) / "urls.txt"
        f.write_text(f"{self.base}/ok\n{self.base}/missing\n", encoding="utf-8")
        a = Args(); a.file = str(f); a.out = str(f) + ".md"; a.timeout = 5; a.slow_ms = 3000
        self.assertEqual(cmd_check(a), 1)  # 一个异常
        self.assertIn("正常 1 个", Path(a.out).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
