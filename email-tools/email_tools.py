#!/usr/bin/env python3
"""邮件小工具：批量个性化邮件草稿生成（CSV驱动）、邮箱格式批量校验、邮件签名生成。

纯标准库。只生成草稿文件，不发送邮件、不联网——发送前请人工检查，
不要用它群发未经许可的营销邮件。
"""

import argparse
import csv
import html
import os
import re
import string
import sys

# ---------------------------------------------------------------- 邮箱校验

_LOCAL_ALLOWED = set(string.ascii_letters + string.digits + "!#$%&'*+-/=?^_`{|}~.")
_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?$")

_TYPO_DOMAINS = {
    "gamil.com": "gmail.com",
    "gmial.com": "gmail.com",
    "gmal.com": "gmail.com",
    "gmail.con": "gmail.com",
    "qq.con": "qq.com",
    "qq.cpm": "qq.com",
    "163.con": "163.com",
    "126.con": "126.com",
    "hotmail.con": "hotmail.com",
    "outlook.con": "outlook.com",
    "yahoo.con": "yahoo.com",
    "sina.con": "sina.com",
}


def check_email(addr):
    """校验单个邮箱地址格式。返回 (是否合法, 原因或提示)。只验格式，不联网。"""
    if addr is None:
        return False, "为空"
    addr = addr.strip()
    if not addr:
        return False, "为空"
    if len(addr) > 254:
        return False, "总长度超过254字符"
    if addr.count("@") != 1:
        return False, "应恰好包含一个 @"
    local, domain = addr.split("@")
    if not local:
        return False, "@ 前面为空"
    if len(local) > 64:
        return False, "@ 前面超过64字符"
    if local.startswith(".") or local.endswith("."):
        return False, "@ 前面不能以点开头或结尾"
    if ".." in local:
        return False, "@ 前面不能有连续的点"
    bad = [c for c in local if c not in _LOCAL_ALLOWED]
    if bad:
        return False, f"@ 前面含非法字符：{''.join(sorted(set(bad)))}"
    if not domain:
        return False, "@ 后面为空"
    if "." not in domain:
        return False, "域名缺少点（如 .com）"
    if domain.startswith(".") or domain.endswith(".") or ".." in domain:
        return False, "域名点的写法不对"
    labels = domain.split(".")
    for lab in labels:
        if not lab or len(lab) > 63 or not _LABEL_RE.match(lab):
            return False, f"域名段不合法：{lab}"
    tld = labels[-1]
    if len(tld) < 2 or not tld.isalpha():
        return False, "顶级域名应为至少2个字母（如 com/cn）"
    low = domain.lower()
    if low in _TYPO_DOMAINS:
        return False, f"疑似拼写错误，是否想写 {_TYPO_DOMAINS[low]}？"
    return True, "格式合法"


def read_addresses(path, column=None):
    """从文件读邮箱列表：.csv 按列读（默认找 email/邮箱 列或第一列），其余按行读。"""
    addrs = []
    if path.lower().endswith(".csv"):
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames or []
            col = column
            if col is None:
                for cand in ("email", "邮箱", "Email", "E-mail", "mail"):
                    if cand in fields:
                        col = cand
                        break
                if col is None:
                    col = fields[0] if fields else None
            if col is None or col not in fields:
                raise ValueError(f"CSV 里找不到邮箱列，可用列：{fields}")
            for row in reader:
                addrs.append((row.get(col) or "").strip())
    else:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line:
                    addrs.append(line)
    return addrs


# ---------------------------------------------------------------- 草稿生成

def template_fields(text):
    """提取模板中的 {字段} 占位符（按出现顺序去重）。"""
    fields = []
    for _, field, _, _ in string.Formatter().parse(text):
        if field and field not in fields:
            fields.append(field)
    return fields


def render(text, row):
    """用一行数据渲染模板；缺字段抛 KeyError 并带字段名。"""
    missing = [f for f in template_fields(text)
               if f not in row or row[f] is None or str(row[f]).strip() == ""]
    if missing:
        raise KeyError(missing[0])
    return string.Formatter().vformat(text, (), row)


def parse_template(raw):
    """模板首行可写 Subject: 主题（也支持「主题：」），其余为正文。"""
    lines = raw.splitlines()
    subject = None
    if lines:
        m = re.match(r"^(?:Subject|主题)\s*[:：]\s*(.*)$", lines[0].strip(), re.I)
        if m:
            subject = m.group(1).strip()
            lines = lines[1:]
            if lines and not lines[0].strip():
                lines = lines[1:]
    return subject, "\n".join(lines).strip("\n")


def safe_filename(email, index):
    local = email.split("@")[0] if "@" in email else email
    local = re.sub(r"[^A-Za-z0-9_.-]+", "_", local).strip("._") or "mail"
    return f"{index:03d}_{local}"


def generate_drafts(template_text, rows, out_dir, email_col="email",
                    subject_override=None, fmt="txt"):
    """批量生成草稿。返回 (生成文件列表, 问题列表[(行号, 邮箱, 原因)])。

    只写文件，不发送。邮箱不合法或缺字段的行跳过并记入问题列表。
    """
    subject_tpl, body_tpl = parse_template(template_text)
    if subject_override:
        subject_tpl = subject_override
    if subject_tpl is None:
        subject_tpl = "(无主题)"
    os.makedirs(out_dir, exist_ok=True)
    made, problems = [], []
    for i, row in enumerate(rows, start=1):
        email = (row.get(email_col) or "").strip()
        ok, reason = check_email(email)
        if not ok:
            problems.append((i, email or "(空)", f"邮箱不合法：{reason}"))
            continue
        try:
            subject = render(subject_tpl, row)
            body = render(body_tpl, row)
        except KeyError as e:
            problems.append((i, email, f"缺少模板字段：{e.args[0]}"))
            continue
        ext = "eml" if fmt == "eml" else "txt"
        path = os.path.join(out_dir, safe_filename(email, i) + "." + ext)
        if fmt == "eml":
            content = (f"To: {email}\nSubject: {subject}\n"
                       f"Content-Type: text/plain; charset=utf-8\n\n{body}\n")
        else:
            content = f"收件人：{email}\n主题：{subject}\n\n{body}\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        made.append(path)
    return made, problems


# ---------------------------------------------------------------- 邮件签名

def make_signature(name, title="", company="", phone="", email="",
                   website="", fmt="text"):
    """生成邮件签名。fmt=text 纯文本 / html 简单内联样式 HTML（值已转义）。"""
    lines = [name]
    sub = " · ".join(x for x in (title, company) if x)
    if sub:
        lines.append(sub)
    contact = " | ".join(x for x in (phone, email, website) if x)
    if contact:
        lines.append(contact)
    if fmt == "html":
        parts = [f'<div style="font-family:Arial,sans-serif;font-size:14px;'
                 f'color:#222;line-height:1.5">']
        parts.append(f'<div style="font-weight:bold">{html.escape(name)}</div>')
        if sub:
            parts.append(f'<div style="color:#555">{html.escape(sub)}</div>')
        if contact:
            parts.append(f'<div style="color:#555">{html.escape(contact)}</div>')
        parts.append("</div>")
        return "\n".join(parts)
    return "\n".join(lines)


# ---------------------------------------------------------------- 命令行

def cmd_drafts(args):
    with open(args.template, encoding="utf-8-sig") as f:
        template_text = f.read()
    with open(args.csv, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if rows and args.email_col not in rows[0]:
        print(f"CSV 里没有邮箱列「{args.email_col}」，可用列：{list(rows[0])}",
              file=sys.stderr)
        return 2
    made, problems = generate_drafts(template_text, rows, args.out,
                                     email_col=args.email_col,
                                     subject_override=args.subject,
                                     fmt=args.format)
    print(f"已生成草稿 {len(made)} 份 → {args.out}/")
    for p in made:
        print(f"  {p}")
    if problems:
        print(f"\n跳过 {len(problems)} 行：")
        for i, email, reason in problems:
            print(f"  第{i}行 {email}：{reason}")
    print("\n提醒：本工具只生成草稿，不发送。发送前请人工检查内容与收件人。")
    return 1 if problems else 0


def cmd_check(args):
    addrs = list(args.emails or [])
    if args.file:
        addrs += read_addresses(args.file, column=args.column)
    if not addrs:
        print("没有要校验的邮箱：给邮箱参数或用 -f 文件", file=sys.stderr)
        return 2
    bad = 0
    for a in addrs:
        ok, reason = check_email(a)
        print(f"{'OK ' if ok else 'BAD'} {a}  {reason}")
        bad += 0 if ok else 1
    print(f"\n共 {len(addrs)} 个，合法 {len(addrs) - bad}，不合法 {bad}（仅格式校验，不验证邮箱是否存在）")
    return 1 if bad else 0


def cmd_signature(args):
    sig = make_signature(args.name, title=args.title, company=args.company,
                         phone=args.phone, email=args.email,
                         website=args.website, fmt=args.format)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(sig + "\n")
        print(f"签名已写入 {args.out}")
    else:
        print(sig)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="邮件小工具：草稿生成/邮箱校验/签名生成（只生成不发送）")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("drafts", help="CSV驱动批量生成个性化邮件草稿")
    d.add_argument("--template", required=True, help="模板文件（首行可写 Subject: 主题，正文用 {字段} 占位）")
    d.add_argument("--csv", required=True, help="收件人CSV（需含邮箱列与模板字段列）")
    d.add_argument("--email-col", default="email", help="邮箱列名（默认 email）")
    d.add_argument("--subject", default=None, help="覆盖模板主题（可用 {字段}）")
    d.add_argument("--format", choices=("txt", "eml"), default="txt", help="草稿格式")
    d.add_argument("-o", "--out", default="drafts", help="输出目录（默认 drafts）")
    d.set_defaults(func=cmd_drafts)

    c = sub.add_parser("check", help="批量校验邮箱格式")
    c.add_argument("emails", nargs="*", help="直接给邮箱地址")
    c.add_argument("-f", "--file", default=None, help="邮箱列表文件（txt按行 / csv按列）")
    c.add_argument("--column", default=None, help="CSV邮箱列名（默认自动找 email/邮箱）")
    c.set_defaults(func=cmd_check)

    s = sub.add_parser("signature", help="生成邮件签名")
    s.add_argument("--name", required=True, help="姓名")
    s.add_argument("--title", default="", help="职位")
    s.add_argument("--company", default="", help="公司/工作室")
    s.add_argument("--phone", default="", help="电话")
    s.add_argument("--email", default="", help="邮箱")
    s.add_argument("--website", default="", help="网址")
    s.add_argument("--format", choices=("text", "html"), default="text", help="签名格式")
    s.add_argument("-o", "--out", default=None, help="写入文件（默认打印）")
    s.set_defaults(func=cmd_signature)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
