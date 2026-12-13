import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calendar_tools as ct

HERE = os.path.dirname(os.path.abspath(__file__))


class TestEvents(unittest.TestCase):
    def setUp(self):
        self.events, self.problems = ct.load_events(
            os.path.join(HERE, "sample_schedule.csv"))

    def test_load(self):
        self.assertEqual(len(self.events), 4)
        self.assertEqual(self.problems, [])
        annual = [e for e in self.events if e["title"] == "公司年会"][0]
        self.assertTrue(annual["all_day"])

    def test_conflict_found(self):
        pairs = ct.find_conflicts(self.events)
        self.assertEqual(len(pairs), 1)
        a, b, minutes = pairs[0]
        self.assertEqual({a["title"], b["title"]}, {"团队周会", "客户电话"})
        self.assertEqual(minutes, 30)

    def test_conflicts_cli_exit_1(self):
        self.assertEqual(ct.main(["conflicts",
                                  os.path.join(HERE, "sample_schedule.csv")]), 1)

    def test_invalid_range_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bad.csv")
            with open(p, "w", encoding="utf-8") as f:
                f.write("标题,开始,结束\n坏日程,2026-12-14 10:00,2026-12-14 09:00\n")
            events, problems = ct.load_events(p)
            self.assertEqual(events, [])
            self.assertEqual(len(problems), 1)


class TestICS(unittest.TestCase):
    def test_ics_content(self):
        events, _ = ct.load_events(os.path.join(HERE, "sample_schedule.csv"))
        from datetime import datetime, timezone
        ics = ct.build_ics(events, now=datetime(2026, 12, 13, 0, 0, tzinfo=timezone.utc))
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("SUMMARY:团队周会", ics)
        self.assertIn("DTSTART:20261214T090000", ics)
        self.assertIn("DTSTART;VALUE=DATE:20261220", ics)
        self.assertIn("DTEND;VALUE=DATE:20261221", ics)  # 全天结束为次日
        self.assertIn("DTSTAMP:20261213T000000Z", ics)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 4)

    def test_escape(self):
        self.assertEqual(ct.ics_escape("a;b,c"), "a\\;b\\,c")


class TestCountdown(unittest.TestCase):
    def test_next_occurrence(self):
        today = date(2026, 12, 13)
        self.assertEqual(ct.next_occurrence(12, 13, today), date(2026, 12, 13))
        self.assertEqual(ct.next_occurrence(12, 12, today), date(2027, 12, 12))
        self.assertEqual(ct.next_occurrence(2, 29, today), date(2027, 2, 28))

    def test_load_and_cli(self):
        items, problems = ct.load_anniversaries(
            os.path.join(HERE, "sample_anniversaries.csv"))
        self.assertEqual(len(items), 4)
        self.assertEqual(problems, [])
        rc = ct.main(["countdown", os.path.join(HERE, "sample_anniversaries.csv"),
                      "--today", "2026-12-13"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
