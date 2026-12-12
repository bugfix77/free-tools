import unittest
from datetime import date, datetime, timezone

from time_tools import (
    add_workdays,
    convert_tz,
    count_workdays,
    countdown_parts,
    dt_to_timestamp,
    parse_datetime,
    parse_holidays,
    timestamp_to_dt,
)


class TestTimeTools(unittest.TestCase):
    def test_convert_shanghai_to_utc(self):
        dt = convert_tz("2026-12-13 10:30", "Asia/Shanghai", "UTC")
        self.assertEqual(dt.hour, 2)
        self.assertEqual(dt.minute, 30)
        self.assertEqual(dt.date(), date(2026, 12, 13))

    def test_convert_alias_and_offset(self):
        dt = convert_tz("2026-01-01 00:00", "北京", "UTC+9")
        self.assertEqual(dt.hour, 1)

    def test_parse_chinese_date(self):
        dt = parse_datetime("2026年12月13日 10:30")
        self.assertEqual((dt.year, dt.month, dt.day, dt.hour), (2026, 12, 13, 10))

    def test_ts_roundtrip(self):
        ts = dt_to_timestamp("2026-12-13 10:30:00", tz="Asia/Shanghai")
        dt = timestamp_to_dt(ts, tz="Asia/Shanghai")
        self.assertEqual(dt.strftime("%Y-%m-%d %H:%M:%S"), "2026-12-13 10:30:00")

    def test_ts_ms_auto(self):
        ts = dt_to_timestamp("2026-12-13 10:30:00", tz="UTC", ms=True)
        dt = timestamp_to_dt(ts, tz="UTC")
        self.assertEqual(dt.hour, 10)

    def test_known_timestamp(self):
        # 2026-01-01 00:00:00 UTC = 1767225600
        self.assertEqual(dt_to_timestamp("2026-01-01 00:00:00", tz="UTC"), 1767225600)

    def test_count_workdays_week(self):
        # 2026-12-07 周一 至 2026-12-13 周日：5 个工作日
        self.assertEqual(count_workdays(date(2026, 12, 7), date(2026, 12, 13)), 5)

    def test_count_workdays_with_holiday(self):
        holidays = parse_holidays("2026-12-07,2026-12-08")
        self.assertEqual(count_workdays(date(2026, 12, 7), date(2026, 12, 13), holidays), 3)

    def test_add_workdays_skip_weekend(self):
        # 2026-12-11 周五 +1 工作日 = 12-14 周一
        self.assertEqual(add_workdays(date(2026, 12, 11), 1), date(2026, 12, 14))

    def test_add_workdays_negative(self):
        self.assertEqual(add_workdays(date(2026, 12, 14), -1), date(2026, 12, 11))

    def test_add_workdays_holiday(self):
        holidays = {date(2026, 12, 14)}
        self.assertEqual(add_workdays(date(2026, 12, 11), 1, holidays), date(2026, 12, 15))

    def test_countdown(self):
        target = datetime(2026, 12, 14, 10, 30, tzinfo=timezone.utc)
        now = datetime(2026, 12, 13, 9, 30, tzinfo=timezone.utc)
        parts = countdown_parts(target, now)
        self.assertEqual((parts["days"], parts["hours"], parts["past"]), (1, 1, False))

    def test_countdown_past(self):
        target = datetime(2026, 12, 12, tzinfo=timezone.utc)
        now = datetime(2026, 12, 13, tzinfo=timezone.utc)
        self.assertTrue(countdown_parts(target, now)["past"])


if __name__ == "__main__":
    unittest.main()
