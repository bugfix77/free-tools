import unittest

from meeting_tools import (build_stats_report, build_template,
                           extract_actions, meeting_stats, parse_duration_text)

MINUTES = """# 周会纪要
- 开始时间：10:00
- 结束时间：11:30

## 讨论记录
- 本周营收增长，退款率下降

## 待办事项
- [ ] 整理销售数据并发出，负责人：张三，截止 2026-12-18
- [ ] 更新产品页文案 @李四
- [x] 已完成的旧事项

## 其他
- 王五负责跟进供应商报价，12月20日前完成
"""

ROWS = [
    {"日期": "2026-12-07", "标题": "周会", "开始": "10:00", "结束": "11:30", "参会人数": "5"},
    {"日期": "2026-12-14", "标题": "周会", "开始": "10:00", "结束": "10:45", "参会人数": "4"},
    {"日期": "2026-11-30", "标题": "月度复盘", "开始": "", "结束": "", "时长分钟": "120", "参会人数": "6"},
    {"日期": "2026-12-15", "标题": "坏记录", "开始": "", "结束": "", "参会人数": "3"},
]


class TestMeetingTools(unittest.TestCase):
    def test_template(self):
        text = build_template("周会", "2026-12-14", ["张三", "李四"], ["复盘", "排期"])
        self.assertIn("# 周会", text)
        self.assertIn("张三, 李四", text)
        self.assertIn("1. 复盘", text)
        self.assertIn("## 待办事项", text)

    def test_extract_actions(self):
        actions = extract_actions(MINUTES, default_year=2026)
        tasks = [a["task"] for a in actions]
        self.assertEqual(len(actions), 3)  # 已勾选项不提取
        self.assertIn("整理销售数据并发出", tasks)
        a0 = actions[0]
        self.assertEqual(a0["owner"], "张三")
        self.assertEqual(a0["due"], "2026-12-18")
        self.assertEqual(actions[1]["owner"], "李四")
        self.assertEqual(actions[2]["owner"], "王五")
        self.assertEqual(actions[2]["due"], "2026-12-20")
        self.assertEqual(actions[2]["task"], "跟进供应商报价")

    def test_extract_table(self):
        text = "| 事项 | 负责人 | 截止日期 |\n|---|---|---|\n| 发周报 | 赵六 | 2026-12-19 |\n"
        actions = extract_actions(text)
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0]["owner"], "赵六")

    def test_duration_text(self):
        self.assertEqual(parse_duration_text(MINUTES), 90)
        self.assertEqual(parse_duration_text("时长：1.5小时"), 90)
        self.assertIsNone(parse_duration_text("没有时间信息"))

    def test_stats(self):
        stats = meeting_stats(ROWS)
        self.assertEqual(stats["count"], 3)
        self.assertEqual(stats["skipped"], 1)
        self.assertEqual(stats["total_minutes"], 255)
        self.assertEqual(stats["person_minutes"], 90 * 5 + 45 * 4 + 120 * 6)
        self.assertEqual(stats["longest"]["title"], "月度复盘")
        self.assertEqual(stats["by_month"]["2026-12"]["count"], 2)

    def test_stats_report(self):
        report = build_stats_report(meeting_stats(ROWS))
        self.assertIn("会议时长统计", report)
        self.assertIn("人时成本", report)


if __name__ == "__main__":
    unittest.main()
