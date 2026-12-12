#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
contact_tools.py — 通讯录整理工具（77工作室免费小工具）

功能：
  1. CSV 联系人去重：按手机号/邮箱识别同一个人（格式不同也认得）
  2. 格式统一：手机号加国家区号、邮箱转小写、字段去首尾空格
  3. 合并补全：重复记录合并时，空字段自动用另一条补上
  4. 导出 vCard（.vcf），可直接导入手机通讯录
  5. 生成整理报告：去重多少、合并了谁、哪些邮箱格式可疑

用法：
  python contact_tools.py 通讯录.csv
  python contact_tools.py 通讯录.csv -o 整理后
  python contact_tools.py 通讯录.csv --no-vcard

输入 CSV 表头中英文都行：姓名/name、电话/手机/phone/mobile、邮箱/email、
公司/company、地址/address、备注/note。纯标准库，Python 3.8+，不联网。
"""

import argparse
import csv
import os
import re
import sys

FIELD_ALIASES = {
    "姓名": "name", "名字": "name", "name": "name", "联系人": "name",
    "电话": "phone", "手机": "phone", "手机号": "phone", "联系电话": "phone",
    "phone": "phone", "mobile": "phone", "tel": "phone", "telephone": "phone",
    "邮箱": "email", "邮件": "email", "电子邮箱": "email",
    "email": "email", "mail": "email", "e-mail": "email",
    "公司": "company", "单位": "company", "company": "company", "org": "company",
    "地址": "address", "address": "address",
    "备注": "note", "note": "note", "remark": "note", "notes": "note",
}
FIELDS = ["name", "phone", "email", "company", "address", "note"]
FIELD_CN = {"name": "姓名", "phone": "电话", "email": "邮箱",
            "company": "公司", "address": "地址", "note": "备注"}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_phone(raw, country="86"):
    """统一手机号格式：去空格/横线/括号；11 位大陆手机号加 +86。"""
    if not raw:
        return ""
    s = re.sub(r"[\s\-()（）]", "", str(raw).strip())
    if s.startswith("0086"):
        s = "+86" + s[4:]
    elif s.startswith("+"):
        pass
    elif re.fullmatch(r"1\d{10}", s):
        s = f"+{country}" + s
    elif s.startswith(country) and len(s) == len(country) + 11:
        s = "+" + s
    return s


def normalize_email(raw):
    return str(raw or "").strip().lower()


def is_valid_email(email):
    return bool(EMAIL_RE.match(email or ""))


def dedupe_key(contact):
    """去重键：优先手机号，其次邮箱，再次 姓名+公司。"""
    if contact["phone"]:
        return ("phone", contact["phone"])
    if contact["email"]:
        return ("email", contact["email"])
    return ("name", contact["name"], contact["company"])


def read_contacts(path, country="86"):
    """读 CSV 并做格式统一，返回联系人列表。"""
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV 没有表头")
        fieldmap = {}
        for h in reader.fieldnames:
            key = FIELD_ALIASES.get((h or "").strip().lower())
            if key:
                fieldmap[h] = key
        if "name" not in fieldmap.values() and "phone" not in fieldmap.values() \
                and "email" not in fieldmap.values():
            raise ValueError("表头里找不到姓名/电话/邮箱列，请检查表头")
        contacts = []
        for row in reader:
            c = {f: "" for f in FIELDS}
            for h, key in fieldmap.items():
                c[key] = (row.get(h) or "").strip()
            c["phone"] = normalize_phone(c["phone"], country)
            c["email"] = normalize_email(c["email"])
            if any(c.values()):
                contacts.append(c)
    return contacts


def dedupe_contacts(contacts):
    """去重合并。返回 (去重后列表, 合并记录列表[(保留, 被合并, 补全字段)])。"""
    kept = {}
    order = []
    merges = []
    for c in contacts:
        key = dedupe_key(c)
        if key not in kept:
            kept[key] = dict(c)
            order.append(key)
        else:
            target = kept[key]
            filled = []
            for f in FIELDS:
                if not target[f] and c[f]:
                    target[f] = c[f]
                    filled.append(FIELD_CN[f])
                elif target[f] and c[f] and target[f] != c[f] and f == "note":
                    target[f] = target[f] + "；" + c[f]
                    filled.append("备注合并")
            merges.append((target, c, filled))
    return [kept[k] for k in order], merges


def write_csv(contacts, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([FIELD_CN[f] for f in FIELDS])
        for c in contacts:
            w.writerow([c[f] for f in FIELDS])


def _vcard_escape(text):
    return (str(text).replace("\\", "\\\\").replace(",", "\\,")
            .replace(";", "\\;").replace("\n", "\\n"))


def to_vcard(contact):
    lines = ["BEGIN:VCARD", "VERSION:3.0"]
    name = contact["name"] or "未命名"
    lines.append(f"FN:{_vcard_escape(name)}")
    lines.append(f"N:{_vcard_escape(name)};;;;")
    if contact["phone"]:
        lines.append(f"TEL;TYPE=CELL:{contact['phone']}")
    if contact["email"]:
        lines.append(f"EMAIL:{contact['email']}")
    if contact["company"]:
        lines.append(f"ORG:{_vcard_escape(contact['company'])}")
    if contact["address"]:
        lines.append(f"ADR:;;{_vcard_escape(contact['address'])};;;;")
    if contact["note"]:
        lines.append(f"NOTE:{_vcard_escape(contact['note'])}")
    lines.append("END:VCARD")
    return "\r\n".join(lines)


def write_vcards(contacts, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        for c in contacts:
            f.write(to_vcard(c) + "\r\n")


def build_report(total_in, contacts, merges, invalid_emails):
    lines = ["# 通讯录整理报告", ""]
    lines.append(f"- 输入记录：{total_in} 条")
    lines.append(f"- 去重后：{len(contacts)} 人（合并重复 {len(merges)} 条）")
    lines.append(f"- 有手机号：{sum(1 for c in contacts if c['phone'])} 人")
    lines.append(f"- 有邮箱：{sum(1 for c in contacts if c['email'])} 人")
    lines.append("")
    if merges:
        lines.append("## 合并明细")
        lines.append("")
        for target, merged, filled in merges:
            who = target["name"] or target["phone"] or target["email"]
            extra = f"（补全：{'、'.join(filled)}）" if filled else "（无新信息）"
            lines.append(f"- 「{who}」合并了一条重复记录{extra}")
        lines.append("")
    if invalid_emails:
        lines.append("## 邮箱格式可疑（已保留，请人工核对）")
        lines.append("")
        for name, email in invalid_emails:
            lines.append(f"- {name or '（无名）'}：{email}")
        lines.append("")
    no_contact = [c for c in contacts if not c["phone"] and not c["email"]]
    if no_contact:
        lines.append("## 无电话无邮箱（仅姓名记录）")
        lines.append("")
        for c in no_contact:
            lines.append(f"- {c['name'] or '（无名）'}")
        lines.append("")
    lines.append("由 77工作室 contact_tools.py 生成。")
    return "\n".join(lines) + "\n"


def process(in_path, out_prefix, country="86", make_vcard=True):
    contacts_in = read_contacts(in_path, country)
    contacts, merges = dedupe_contacts(contacts_in)
    invalid = [(c["name"], c["email"]) for c in contacts
               if c["email"] and not is_valid_email(c["email"])]
    csv_path = out_prefix + "_clean.csv"
    report_path = out_prefix + "_report.md"
    write_csv(contacts, csv_path)
    vcf_path = None
    if make_vcard:
        vcf_path = out_prefix + ".vcf"
        write_vcards(contacts, vcf_path)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(build_report(len(contacts_in), contacts, merges, invalid))
    return {"total_in": len(contacts_in), "kept": len(contacts),
            "merges": len(merges), "invalid": len(invalid),
            "csv": csv_path, "vcf": vcf_path, "report": report_path}


def main(argv=None):
    p = argparse.ArgumentParser(description="通讯录整理：去重、格式统一、导出 vCard")
    p.add_argument("input", help="输入 CSV（表头：姓名/电话/邮箱/公司/地址/备注，中英文均可）")
    p.add_argument("-o", "--output", help="输出前缀（默认：输入文件名去扩展名）")
    p.add_argument("--country", default="86", help="默认国家区号，默认 86")
    p.add_argument("--no-vcard", action="store_true", help="不生成 .vcf 文件")
    args = p.parse_args(argv)
    if not os.path.isfile(args.input):
        print(f"文件不存在：{args.input}", file=sys.stderr)
        return 2
    prefix = args.output or os.path.splitext(args.input)[0]
    try:
        r = process(args.input, prefix, args.country, not args.no_vcard)
    except ValueError as e:
        print(f"处理失败：{e}", file=sys.stderr)
        return 1
    print(f"输入 {r['total_in']} 条 → 去重后 {r['kept']} 人（合并重复 {r['merges']} 条）")
    if r["invalid"]:
        print(f"注意：{r['invalid']} 个邮箱格式可疑，已保留并在报告中列出。")
    print(f"整理后 CSV：{r['csv']}")
    if r["vcf"]:
        print(f"vCard 导出：{r['vcf']}（可导入手机通讯录）")
    print(f"整理报告：{r['report']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
