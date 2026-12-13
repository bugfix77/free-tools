#!/usr/bin/env python3
"""简历小工具：简历文本检查（关键词覆盖/量化成果提示）、简历转 Markdown、投递记录管理。

只做检查与格式整理，不代写、不编造经历：缺失的关键词与量化数据只提示，
请按自己的真实经历补写。纯标准库，简历文本本地处理。
"""
import argparse
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

# 常见技能词典（JD 关键词提取用，可按需扩展）
SKILL_DICT = [
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "sql", "mysql", "postgresql", "redis", "mongodb", "excel", "ppt", "word",
    "数据分析", "数据清洗", "数据可视化", "机器学习", "深度学习", "自然语言处理",
    "项目管理", "产品设计", "用户研究", "市场推广", "新媒体", "文案", "翻译",
    "英语", "日语", "法语", "财务", "会计", "审计", "人力资源", "招聘",
    "销售", "客服", "运营", "电商", "供应链", "物流", "测试", "自动化",
    "linux", "git", "docker", "kubernetes", "aws", "azure", "html", "css",
    "react", "vue", "node", "django", "flask", "spring", "pandas", "numpy",
    "photoshop", "figma", "剪辑", "摄影", "写作", "演讲", "沟通", "团队协作",
]

SECTION_HINTS = {
    "教育背景": ["教育", "学历", "毕业", "本科", "硕士", "博士", "学校"],
    "工作经历": ["工作经历", "工作经验", "任职", "实习"],
    "项目经历": ["项目", "作品"],
    "技能": ["技能", "熟练", "掌握", "证书"],
    "自我评价": ["自我评价", "个人评价", "优势"],
    "联系方式": ["邮箱", "电话", "手机", "@", "微信"],
}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
NUMBER_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:%|万|亿|元|人|个|次|天|月|年|倍|小时|分钟|份|条|页)?")


def read_text(path):
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def extract_jd_keywords(jd_text, limit=20):
    """从 JD 文本提取关键词：技能词典命中优先，其次英文术语词频。"""
    low = jd_text.lower()
    hits = []
    for kw in SKILL_DICT:
        if kw.lower() in low:
            hits.append(kw)
    words = re.findall(r"[A-Za-z][A-Za-z0-9+#.]{1,20}", jd_text)
    freq = Counter(w for w in words if w.lower() not in
                   {"the", "and", "for", "with", "you", "are", "will", "this", "that", "have", "from", "your"})
    for w, _ in freq.most_common(limit):
        if w not in hits and w.lower() not in [h.lower() for h in hits]:
            hits.append(w)
    return hits[:limit]


def check_resume(text, keywords):
    """检查简历：关键词覆盖、量化成果、板块完整性、联系方式。"""
    low = text.lower()
    found, missing = [], []
    for kw in keywords:
        (found if kw.lower() in low else missing).append(kw)
    coverage = round(len(found) / len(keywords) * 100, 1) if keywords else 100.0

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    quantified = [ln for ln in lines if NUMBER_RE.search(ln) and len(ln) >= 8]
    # 疑似经历描述行：较长且无数字（提示补量化，不替写）
    vague = [ln for ln in lines if len(ln) >= 15 and not NUMBER_RE.search(ln)
             and ln.count("、") < 3  # 排除技能罗列行
             and not any(ln.startswith(h) for h in ("教育", "技能", "自我", "做事", "性格"))][:5]

    sections = {}
    for name, hints in SECTION_HINTS.items():
        sections[name] = any(h in text for h in hints)
    contact = {
        "邮箱": bool(EMAIL_RE.search(text)),
        "手机号": bool(PHONE_RE.search(text)),
    }
    suggestions = []
    if missing:
        suggestions.append(f"缺失关键词 {len(missing)} 个：{', '.join(missing[:8])}（有真实经历再补，不要硬凑）")
    if len(quantified) < 3:
        suggestions.append(f"带数字的成果行只有 {len(quantified)} 行，建议把真实成果量化（如「处理 2000+ 行数据」「效率提升 30%」）")
    for name, ok in sections.items():
        if not ok and name != "联系方式":
            suggestions.append(f"未检测到「{name}」板块，可考虑补上")
    if not contact["邮箱"]:
        suggestions.append("未检测到邮箱，投递前请补联系方式")
    if not contact["手机号"]:
        suggestions.append("未检测到手机号，投递前请补联系方式")
    return {
        "keywords_total": len(keywords),
        "found": found,
        "missing": missing,
        "coverage_pct": coverage,
        "quantified_lines": len(quantified),
        "vague_examples": vague,
        "sections": sections,
        "contact": contact,
        "suggestions": suggestions,
    }


def format_check(r):
    out = ["# 简历检查报告", ""]
    out.append(f"- 关键词覆盖：{len(r['found'])}/{r['keywords_total']}（{r['coverage_pct']}%）")
    if r["missing"]:
        out.append(f"- 缺失关键词：{', '.join(r['missing'])}")
    out.append(f"- 带数字的成果行：{r['quantified_lines']} 行")
    out.append("- 板块：" + "、".join(f"{k}{'✓' if v else '✗'}" for k, v in r["sections"].items()))
    out.append("- 联系方式：" + "、".join(f"{k}{'✓' if v else '✗'}" for k, v in r["contact"].items()))
    if r["vague_examples"]:
        out.append("")
        out.append("## 可考虑量化的描述（示例）")
        out.extend(f"- {ln}" for ln in r["vague_examples"])
    out.append("")
    out.append("## 建议")
    out.extend(f"- {s}" for s in r["suggestions"]) if r["suggestions"] else out.append("- 未发现明显问题")
    out.append("")
    out.append("> 本工具只做检查提示，不代写经历；补充内容请以真实经历为准。")
    return "\n".join(out)


HEADER_WORDS = ["教育背景", "教育经历", "工作经历", "工作经验", "实习经历", "项目经历",
                "项目经验", "技能", "专业技能", "自我评价", "个人评价", "荣誉", "证书",
                "联系方式", "求职意向", "个人总结", "获奖", "语言能力"]


def to_markdown(text):
    """纯文本简历转 Markdown：首行作标题，板块词作二级标题。"""
    lines = [ln.rstrip() for ln in text.splitlines()]
    out = []
    first_done = False
    for raw in lines:
        ln = raw.strip()
        if not ln:
            continue
        if not first_done:
            out.append(f"# {ln}")
            out.append("")
            first_done = True
            continue
        head = ln.rstrip("：:").strip()
        if head in HEADER_WORDS or (len(head) <= 8 and any(head.startswith(h) for h in HEADER_WORDS)):
            out.append(f"## {head}")
            out.append("")
        elif ln.startswith(("-", "•", "·", "*")):
            out.append(f"- {ln.lstrip('-•·* ').strip()}")
        else:
            out.append(ln)
            out.append("")
    return "\n".join(out).strip() + "\n"


STATUSES = ["已投递", "笔试", "面试", "offer", "拒绝", "无回复"]


def load_tracker(path):
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"records": []}


def save_tracker(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def tracker_add(data, company, role, when=None, status="已投递", channel=""):
    if status not in STATUSES:
        raise ValueError(f"状态须为 {'/'.join(STATUSES)}")
    rec = {"company": company, "role": role, "date": when or date.today().isoformat(),
           "status": status, "channel": channel}
    data["records"].append(rec)
    return rec


def tracker_stats(data):
    recs = data["records"]
    by_status = Counter(r["status"] for r in recs)
    responded = sum(by_status[s] for s in ("笔试", "面试", "offer", "拒绝"))
    rate = round(responded / len(recs) * 100, 1) if recs else 0.0
    return {"total": len(recs), "by_status": dict(by_status), "response_rate_pct": rate}


def main(argv=None):
    ap = argparse.ArgumentParser(description="简历小工具：检查 / 转 Markdown / 投递记录")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="检查简历关键词覆盖与量化成果")
    p.add_argument("resume")
    p.add_argument("--keywords", help="关键词，逗号分隔")
    p.add_argument("--jd", help="岗位描述文件，自动提取关键词")
    p.add_argument("--strict", action="store_true", help="覆盖率<60% 时退出码 1")
    p.add_argument("-o", "--output")

    p = sub.add_parser("to-md", help="简历转 Markdown")
    p.add_argument("resume")
    p.add_argument("-o", "--output")

    p = sub.add_parser("track", help="投递记录管理")
    p.add_argument("action", choices=["add", "list", "stats"])
    p.add_argument("--file", default="投递记录.json")
    p.add_argument("--company")
    p.add_argument("--role")
    p.add_argument("--date")
    p.add_argument("--status", default="已投递")
    p.add_argument("--channel", default="")

    args = ap.parse_args(argv)

    if args.cmd == "check":
        text = read_text(args.resume)
        keywords = []
        if args.keywords:
            keywords += [k.strip() for k in args.keywords.split(",") if k.strip()]
        if args.jd:
            keywords += extract_jd_keywords(read_text(args.jd))
        keywords = list(dict.fromkeys(keywords))
        r = check_resume(text, keywords)
        report = format_check(r)
        print(report)
        if args.output:
            Path(args.output).write_text(report, encoding="utf-8")
        return 1 if (args.strict and r["coverage_pct"] < 60) else 0

    if args.cmd == "to-md":
        md = to_markdown(read_text(args.resume))
        print(md)
        if args.output:
            Path(args.output).write_text(md, encoding="utf-8")
        return 0

    if args.cmd == "track":
        data = load_tracker(args.file)
        if args.action == "add":
            if not args.company or not args.role:
                print("add 需要 --company 与 --role", file=sys.stderr)
                return 2
            rec = tracker_add(data, args.company, args.role, args.date, args.status, args.channel)
            save_tracker(args.file, data)
            print(f"已记录：{rec['date']} {rec['company']} · {rec['role']}（{rec['status']}）")
        elif args.action == "list":
            for i, r in enumerate(data["records"], 1):
                print(f"{i}. {r['date']} {r['company']} · {r['role']} [{r['status']}] {r['channel']}")
            if not data["records"]:
                print("（暂无投递记录）")
        else:
            s = tracker_stats(data)
            print(f"共投递 {s['total']} 家，回复率 {s['response_rate_pct']}%")
            for k, v in s["by_status"].items():
                print(f"- {k}：{v}")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
