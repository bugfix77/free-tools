"""log_analyzer 单元测试：python -m unittest test_log_analyzer -v"""

import tempfile
import unittest
from pathlib import Path

import log_analyzer

SAMPLE_LOG = """2026-12-13 05:01:12 INFO service started on port 8080
2026-12-13 05:02:03 DEBUG cache warmup done in 120ms
2026-12-13 05:15:44 ERROR connection to 10.0.0.5:3306 failed after 3 retries
2026-12-13 05:16:01 ERROR connection to 10.0.0.9:3306 failed after 5 retries
2026-12-13 05:20:30 WARN disk usage at 85%
2026-12-13 06:03:11 ERROR timeout waiting for user 12345 response
2026-12-13 06:04:55 CRITICAL database unreachable: 192.168.1.10
2026-12-13 06:30:00 INFO request handled in 42ms
this line has no level or time
2026-12-13 06:45:20 FATAL worker crashed with code 137
"""


class TestLogAnalyzer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "app.log"
        self.log.write_text(SAMPLE_LOG, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_line(self):
        entry = log_analyzer.parse_line("2026-12-13 05:15:44 ERROR something broke")
        self.assertEqual(entry["level"], "ERROR")
        self.assertEqual(entry["hour"], 5)
        self.assertEqual(entry["message"], "something broke")

    def test_level_aliases(self):
        self.assertEqual(log_analyzer.parse_line("WARN hi")["level"], "WARNING")
        self.assertEqual(log_analyzer.parse_line("FATAL hi")["level"], "CRITICAL")
        self.assertEqual(log_analyzer.parse_line("no level here")["level"], "UNKNOWN")

    def test_normalize_aggregates(self):
        a = log_analyzer.normalize_message("connection to 10.0.0.5:3306 failed after 3 retries")
        b = log_analyzer.normalize_message("connection to 10.0.0.9:3306 failed after 5 retries")
        self.assertEqual(a, b)

    def test_analyze_counts(self):
        result = log_analyzer.analyze_log(self.log)
        self.assertEqual(result["total_lines"], 10)
        self.assertEqual(result["level_counts"]["INFO"], 2)
        self.assertEqual(result["level_counts"]["ERROR"], 3)
        self.assertEqual(result["level_counts"]["CRITICAL"], 2)
        self.assertEqual(result["error_total"], 5)
        self.assertEqual(result["unknown_lines"], 1)

    def test_top_errors(self):
        result = log_analyzer.analyze_log(self.log, top_n=3)
        self.assertEqual(result["top_errors"][0]["count"], 2)
        self.assertIn("connection", result["top_errors"][0]["message"])

    def test_hourly(self):
        result = log_analyzer.analyze_log(self.log)
        self.assertEqual(result["hourly_total"][5], 5)
        self.assertEqual(result["hourly_errors"][5], 2)
        self.assertEqual(result["hourly_errors"][6], 3)

    def test_report_render(self):
        report = log_analyzer.render_report(log_analyzer.analyze_log(self.log))
        self.assertIn("级别分布", report)
        self.assertIn("Top错误信息", report)
        self.assertIn("按小时流量", report)

    def test_missing_file_raises(self):
        with self.assertRaises(ValueError):
            log_analyzer.analyze_log(Path(self.tmp.name) / "nope.log")

    def test_cli(self):
        out = Path(self.tmp.name) / "report.md"
        self.assertEqual(log_analyzer.main([str(self.log), "-o", str(out)]), 0)
        self.assertIn("日志分析报告", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
