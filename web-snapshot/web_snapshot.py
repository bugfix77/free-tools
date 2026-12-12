#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web_snapshot.py — 网页快照与巡检工具（77工作室免费工具）

功能：
- snapshot：抓取单个网页，保存原始 HTML + 提取纯文本 + 元信息（标题/状态码/响应时间）
- check：批量巡检网址清单，生成 Markdown 报告（状态码 / 标题 / 响应时间 / 大小 / 错误）

合规边界：只做常规 HTTP 抓取（标准 User-Agent、不绕验证码、不绕登录、不伪造身份），
适用于巡检自有网站或保存公开页面。纯标准库，Python 3.8+。
"""

import argparse
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from urllib.parse import urlparse

USER_AGENT = "77Studio-WebSnapshot/1.0 (+https://github.com/bugfix77/free-tools)"
MAX_BYTES = 5 * 1024 * 1024  # 单页最多保存 5MB


class TextExtractor(HTMLParser):
    """提取可见文本与标题，跳过 script/style。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.title = ""
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag in ("p", "div", "br", "li", "h1", "h2", "h3", "h4", "tr"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
        text = data.strip()
        if text:
            self.parts.append(text)

    def text(self):
        raw = " ".join(self.parts)
        raw = re.sub(r"[ \t]+", " ", raw)
        raw = re.sub(r"\n\s*\n+", "\n\n", raw)
        return raw.strip()


def extract_text_and_title(html):
    parser = TextExtractor()
    try:
        parser.feed(html)
    except Exception:
        pass
    return parser.text(), parser.title.strip()


def fetch(url, timeout=15):
    """抓取一个网址，返回 dict。失败时 error 字段有原因，不抛异常。"""
    if urlparse(url).scheme not in ("http", "https"):
        return {"url": url, "status": None, "title": "", "ms": 0, "size": 0,
                "final_url": url, "html": "", "error": "只支持 http/https 网址"}
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT,
                                               "Accept": "text/html,*/*"})
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(MAX_BYTES + 1)
            truncated = len(raw) > MAX_BYTES
            raw = raw[:MAX_BYTES]
            charset = resp.headers.get_content_charset() or "utf-8"
            html = raw.decode(charset, errors="replace")
            ms = int((time.time() - start) * 1000)
            _text, title = extract_text_and_title(html)
            return {"url": url, "status": resp.status, "title": title, "ms": ms,
                    "size": len(raw), "final_url": resp.geturl(), "html": html,
                    "error": "内容超过5MB，已截断保存" if truncated else ""}
    except urllib.error.HTTPError as e:
        ms = int((time.time() - start) * 1000)
        return {"url": url, "status": e.code, "title": "", "ms": ms, "size": 0,
                "final_url": url, "html": "", "error": f"HTTP {e.code} {e.reason}"}
    except Exception as e:  # URLError / timeout / ssl 等
        ms = int((time.time() - start) * 1000)
        return {"url": url, "status": None, "title": "", "ms": ms, "size": 0,
                "final_url": url, "html": "", "error": f"{type(e).__name__}: {e}"}


def safe_name(url):
    p = urlparse(url)
    name = (p.netloc + p.path).strip("/")
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name) or "page"
    return name[:80]


def snapshot(url, out_dir="snapshots", timeout=15):
    """抓取并保存 HTML + 文本 + 元信息，返回结果 dict（含文件路径）。"""
    result = fetch(url, timeout)
    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = os.path.join(out_dir, f"{safe_name(url)}_{stamp}")
    if result["html"]:
        text, _title = extract_text_and_title(result["html"])
        with open(base + ".html", "w", encoding="utf-8") as f:
            f.write(result["html"])
        with open(base + ".txt", "w", encoding="utf-8") as f:
            f.write(text)
        result["html_file"] = base + ".html"
        result["txt_file"] = base + ".txt"
    meta = [
        f"网址：{result['url']}",
        f"最终地址：{result['final_url']}",
        f"状态码：{result['status']}",
        f"标题：{result['title']}",
        f"响应时间：{result['ms']} ms",
        f"内容大小：{result['size']} 字节",
        f"抓取时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"备注：{result['error'] or '无'}",
    ]
    with open(base + "_meta.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(meta))
    result["meta_file"] = base + "_meta.txt"
    return result


def check_urls(urls, timeout=15):
    return [fetch(u, timeout) for u in urls]


def build_check_report(results):
    lines = ["# 网址巡检报告", "",
             f"巡检时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}　共 {len(results)} 个网址", "",
             "| 网址 | 状态 | 标题 | 响应(ms) | 大小 | 备注 |",
             "|---|---|---|---|---|---|"]
    ok = 0
    for r in results:
        status = r["status"] if r["status"] is not None else "失败"
        if r["status"] and 200 <= r["status"] < 400:
            ok += 1
        title = (r["title"] or "-").replace("|", "｜")[:40]
        size = f"{r['size'] / 1024:.1f}KB" if r["size"] else "-"
        note = (r["error"] or "-").replace("|", "｜")
        if r["final_url"] != r["url"]:
            note = (note + f" 跳转至 {r['final_url']}").strip()
        lines.append(f"| {r['url']} | {status} | {title} | {r['ms']} | {size} | {note} |")
    lines += ["", f"正常（2xx/3xx）：{ok}/{len(results)}"]
    slow = [r for r in results if r["ms"] > 3000]
    if slow:
        lines.append(f"响应超过3秒：{len(slow)} 个（" + "、".join(r['url'] for r in slow) + "）")
    return "\n".join(lines)


def read_url_list(path):
    urls = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    return urls


def main(argv=None):
    parser = argparse.ArgumentParser(description="网页快照与网址巡检工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_snap = sub.add_parser("snapshot", help="抓取单个网页保存快照")
    p_snap.add_argument("url")
    p_snap.add_argument("--out-dir", default="snapshots")
    p_snap.add_argument("--timeout", type=int, default=15)

    p_check = sub.add_parser("check", help="批量巡检网址清单")
    p_check.add_argument("list_file", help="网址清单文件，每行一个，# 开头为注释")
    p_check.add_argument("-o", "--output", default="check_report.md")
    p_check.add_argument("--timeout", type=int, default=15)

    args = parser.parse_args(argv)

    if args.cmd == "snapshot":
        r = snapshot(args.url, args.out_dir, args.timeout)
        print(f"状态码：{r['status']}　标题：{r['title'] or '-'}　响应：{r['ms']}ms")
        if r.get("html_file"):
            print(f"已保存：{r['html_file']} / {r['txt_file']} / {r['meta_file']}")
            return 0
        print(f"抓取失败：{r['error']}（元信息已保存：{r['meta_file']}）")
        return 2

    if args.cmd == "check":
        urls = read_url_list(args.list_file)
        if not urls:
            print("清单里没有网址。")
            return 1
        results = check_urls(urls, args.timeout)
        report = build_check_report(results)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        ok = sum(1 for r in results if r["status"] and 200 <= r["status"] < 400)
        print(f"巡检完成：{ok}/{len(results)} 正常，报告：{args.output}")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
