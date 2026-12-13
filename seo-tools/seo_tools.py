#!/usr/bin/env python3
"""SEO 小工具：网页标题/描述/关键词提取检查、sitemap 生成、robots.txt 检查。

只做常规抓取与公开信息检查，请检查自己的站点或公开页面。
纯标准库，零依赖。

用法：
    python seo_tools.py check https://example.com/page.html
    python seo_tools.py check 本地页面.html --json
    python seo_tools.py sitemap 网址清单.txt -o sitemap.xml
    python seo_tools.py robots https://example.com --path /private/page
    python seo_tools.py robots robots.txt --agent Googlebot --path /admin
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urlparse

UA = "77Studio-SEOTools/1.0 (+https://github.com/bugfix77/free-tools)"
MAX_BYTES = 2 * 1024 * 1024


def fetch(url, timeout=10):
    """抓取页面，返回 (状态码, 文本, 最终地址)。"""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(MAX_BYTES)
        charset = resp.headers.get_content_charset() or "utf-8"
        try:
            text = raw.decode(charset, errors="replace")
        except LookupError:
            text = raw.decode("utf-8", errors="replace")
        return resp.status, text, resp.geturl()


class SEOParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.meta = {}
        self.canonical = ""
        self.h1 = []
        self.h2_count = 0
        self._heading = None
        self._heading_buf = []
        self.img_total = 0
        self.img_no_alt = 0
        self.links_internal = 0
        self.links_external = 0
        self.text_len = 0
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = (a.get("name") or a.get("property") or "").lower()
            if name:
                self.meta[name] = a.get("content", "")
        elif tag == "link" and (a.get("rel") or "").lower() == "canonical":
            self.canonical = a.get("href", "")
        elif tag in ("h1", "h2"):
            self._heading = tag
            self._heading_buf = []
        elif tag == "img":
            self.img_total += 1
            if not (a.get("alt") or "").strip():
                self.img_no_alt += 1
        elif tag == "a":
            href = (a.get("href") or "").strip()
            if href.startswith(("http://", "https://")):
                self.links_external += 1
            elif href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
                self.links_internal += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in ("h1", "h2") and self._heading == tag:
            text = "".join(self._heading_buf).strip()
            if tag == "h1":
                self.h1.append(text)
            else:
                self.h2_count += 1
            self._heading = None

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
        if self._heading:
            self._heading_buf.append(data)
        self.text_len += len(data.strip())


def analyze(html):
    """分析 HTML，返回 (信息字典, 问题列表[(级别, 说明)], 分数)。"""
    p = SEOParser()
    p.feed(html)
    title = p.title.strip()
    desc = (p.meta.get("description") or "").strip()
    keywords = (p.meta.get("keywords") or "").strip()
    info = {
        "title": title,
        "title_len": len(title),
        "description": desc,
        "description_len": len(desc),
        "keywords": keywords,
        "canonical": p.canonical,
        "h1": p.h1,
        "h2_count": p.h2_count,
        "img_total": p.img_total,
        "img_no_alt": p.img_no_alt,
        "links_internal": p.links_internal,
        "links_external": p.links_external,
        "text_len": p.text_len,
        "viewport": bool(p.meta.get("viewport")),
        "robots_meta": p.meta.get("robots", ""),
    }
    issues = []  # (级别: error/warn/info, 说明, 扣分)
    if not title:
        issues.append(("error", "缺少 <title> 标题", 30))
    elif len(title) > 60:
        issues.append(("warn", f"标题偏长（{len(title)} 字，建议 ≤60，搜索结果可能截断）", 8))
    elif len(title) < 10:
        issues.append(("warn", f"标题偏短（{len(title)} 字，建议 10-60，写清页面主题）", 8))
    if not desc:
        issues.append(("error", "缺少 meta description（搜索结果摘要靠它）", 25))
    elif len(desc) > 160:
        issues.append(("warn", f"描述偏长（{len(desc)} 字，建议 ≤160）", 6))
    elif len(desc) < 50:
        issues.append(("warn", f"描述偏短（{len(desc)} 字，建议 50-160）", 6))
    if not keywords:
        issues.append(("info", "未设置 meta keywords（现代搜索引擎权重低，可不填）", 0))
    if len(p.h1) == 0:
        issues.append(("warn", "页面没有 H1 标题", 10))
    elif len(p.h1) > 1:
        issues.append(("warn", f"页面有 {len(p.h1)} 个 H1，建议只保留 1 个主标题", 6))
    if p.img_no_alt:
        issues.append(("warn", f"{p.img_no_alt}/{p.img_total} 张图片缺少 alt 文本", min(10, p.img_no_alt * 2)))
    if not p.canonical:
        issues.append(("info", "未设置 canonical 链接（多版本页面建议加上）", 3))
    if not info["viewport"]:
        issues.append(("warn", "未设置 viewport（移动端显示可能异常）", 6))
    if p.text_len < 100:
        issues.append(("warn", f"正文文字偏少（约 {p.text_len} 字，搜索引擎可抓内容有限）", 6))
    score = max(0, 100 - sum(d for _, _, d in issues))
    return info, [(lv, msg) for lv, msg, _ in issues], score


def cmd_check(args):
    target = args.target
    if target.startswith(("http://", "https://")):
        try:
            status, html, final = fetch(target, timeout=args.timeout)
        except Exception as e:
            print(f"抓取失败：{e}", file=sys.stderr)
            return 1
        source = final
        print(f"状态码：{status}  地址：{final}")
    else:
        with open(target, encoding="utf-8", errors="replace") as f:
            html = f.read()
        source = target
    info, issues, score = analyze(html)
    if args.json:
        print(json.dumps({"source": source, "score": score, "info": info,
                          "issues": issues}, ensure_ascii=False, indent=2))
    else:
        print(f"标题：{info['title'] or '（无）'}（{info['title_len']} 字）")
        print(f"描述：{info['description'] or '（无）'}（{info['description_len']} 字）")
        print(f"关键词：{info['keywords'] or '（无）'}")
        print(f"H1：{info['h1'] or '（无）'}  H2：{info['h2_count']} 个")
        print(f"图片：{info['img_total']} 张（缺 alt {info['img_no_alt']} 张）"
              f"  内链 {info['links_internal']}  外链 {info['links_external']}")
        print(f"正文约 {info['text_len']} 字  canonical：{info['canonical'] or '（无）'}")
        print(f"\nSEO 分：{score}/100")
        if issues:
            print("问题清单：")
            for lv, msg in issues:
                print(f"  [{lv}] {msg}")
        else:
            print("未发现问题。")
    has_error = any(lv == "error" for lv, _ in issues)
    return 1 if has_error else 0


def build_sitemap(urls, lastmod=None, changefreq=None, priority=None):
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{u}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
        if changefreq:
            lines.append(f"    <changefreq>{changefreq}</changefreq>")
        if priority is not None:
            lines.append(f"    <priority>{priority}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def read_urls(path):
    urls, bad = [], []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith(("http://", "https://")):
                urls.append(line)
            else:
                bad.append((i, line))
    return urls, bad


def cmd_sitemap(args):
    urls, bad = read_urls(args.file)
    for i, line in bad:
        print(f"第 {i} 行不是网址，已跳过：{line}", file=sys.stderr)
    if not urls:
        print("没有可用网址。", file=sys.stderr)
        return 1
    lastmod = args.lastmod or date.today().isoformat()
    xml = build_sitemap(urls, lastmod=lastmod,
                        changefreq=args.changefreq, priority=args.priority)
    out = args.output or "sitemap.xml"
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"已生成 {out}，共 {len(urls)} 个网址（lastmod={lastmod}）。")
    print("提醒：把 sitemap.xml 放到网站根目录，并在 robots.txt 加一行 Sitemap: 指向它。")
    return 0


def parse_robots(text):
    """解析 robots.txt，返回 (规则字典{agent: [(allow?, 路径)]}, sitemap列表)。"""
    rules, sitemaps = {}, []
    agents = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        key, val = line.split(":", 1)
        key, val = key.strip().lower(), val.strip()
        if key == "user-agent":
            agents = [a.strip().lower() for a in val.split(",") if a.strip()]
            for a in agents:
                rules.setdefault(a, [])
        elif key in ("allow", "disallow") and agents:
            for a in agents:
                rules[a].append((key == "allow", val))
        elif key == "sitemap":
            sitemaps.append(val)
    return rules, sitemaps


def _path_matches(pattern, path):
    if not pattern:
        return False
    regex = re.escape(pattern).replace(r"\*", ".*")
    if pattern.endswith("$"):
        regex = regex[:-2] + "$"
    else:
        regex += ".*"
    return re.match(regex, path) is not None


def is_allowed(rules, agent, path):
    """按最长匹配规则判断（Allow 与 Disallow 同长时 Allow 优先）。"""
    agent = (agent or "*").lower()
    candidates = rules.get(agent, []) + (rules.get("*", []) if agent != "*" else [])
    best_len, allowed = -1, True
    for is_allow, pattern in candidates:
        if _path_matches(pattern, path):
            if len(pattern) > best_len or (len(pattern) == best_len and is_allow):
                best_len, allowed = len(pattern), is_allow
    return allowed


def cmd_robots(args):
    target = args.target
    if target.startswith(("http://", "https://")):
        parsed = urlparse(target)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        try:
            status, text, _ = fetch(robots_url, timeout=args.timeout)
        except Exception as e:
            print(f"抓取 {robots_url} 失败：{e}", file=sys.stderr)
            return 1
        print(f"robots.txt：{robots_url}（状态码 {status}）")
        if status != 200:
            print("站点没有可用的 robots.txt（搜索引擎默认全站可抓）。")
            return 0
    else:
        with open(target, encoding="utf-8", errors="replace") as f:
            text = f.read()
        print(f"robots.txt：{target}")
    rules, sitemaps = parse_robots(text)
    if sitemaps:
        print("声明的 Sitemap：")
        for s in sitemaps:
            print(f"  {s}")
    else:
        print("未声明 Sitemap（建议加一行 Sitemap: https://你的域名/sitemap.xml）。")
    print("规则概览：")
    for agent, rs in rules.items():
        dis = [p for ok, p in rs if not ok]
        alw = [p for ok, p in rs if ok]
        print(f"  User-agent: {agent} — Disallow {len(dis)} 条，Allow {len(alw)} 条")
        for p in dis:
            print(f"    Disallow: {p}")
        for p in alw:
            print(f"    Allow: {p}")
    if args.path:
        path = args.path if args.path.startswith("/") else "/" + args.path
        ok = is_allowed(rules, args.agent, path)
        print(f"\n检查路径 {path}（agent={args.agent}）：{'允许抓取' if ok else '禁止抓取'}")
        return 0 if ok else 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="SEO 小工具：页面检查 / sitemap 生成 / robots.txt 检查")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="检查网页标题/描述/关键词等")
    p.add_argument("target", help="网址或本地 HTML 文件")
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("sitemap", help="由网址清单生成 sitemap.xml")
    p.add_argument("file", help="网址清单（一行一个）")
    p.add_argument("-o", "--output", help="输出文件（默认 sitemap.xml）")
    p.add_argument("--lastmod", help="最后修改日期 YYYY-MM-DD（默认今天）")
    p.add_argument("--changefreq", choices=["always", "hourly", "daily", "weekly",
                                            "monthly", "yearly", "never"])
    p.add_argument("--priority", type=float, help="优先级 0.0-1.0")
    p.set_defaults(func=cmd_sitemap)

    p = sub.add_parser("robots", help="检查 robots.txt")
    p.add_argument("target", help="站点网址或本地 robots.txt 文件")
    p.add_argument("--path", help="检查某路径是否允许抓取，如 /admin")
    p.add_argument("--agent", default="*", help="爬虫名（默认 *）")
    p.add_argument("--timeout", type=float, default=10)
    p.set_defaults(func=cmd_robots)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
