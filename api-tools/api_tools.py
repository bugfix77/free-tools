#!/usr/bin/env python3
"""77工作室 API 小工具：HTTP 请求测试、JSON 响应格式化、批量接口巡检。

只用于测试你自己有权限的接口；标准 User-Agent 如实标识，不绕登录/验证码。
"""
import argparse
import json
import sys
import time
import urllib.request
import urllib.error

UA = "77Studio-API-Tools/1.0 (+https://github.com/bugfix77/free-tools)"


def request(method, url, data=None, headers=None, timeout=10):
    body = None
    hdrs = {"User-Agent": UA}
    if headers:
        hdrs.update(headers)
    if data is not None:
        body = data.encode("utf-8") if isinstance(data, str) else data
        hdrs.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method.upper())
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = resp.read()
            return {"ok": True, "status": resp.status, "ms": int((time.time() - start) * 1000),
                    "body": payload.decode("utf-8", "replace"), "headers": dict(resp.headers)}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "ms": int((time.time() - start) * 1000),
                "body": e.read().decode("utf-8", "replace"), "error": str(e)}
    except Exception as e:
        return {"ok": False, "status": None, "ms": int((time.time() - start) * 1000),
                "body": "", "error": f"{type(e).__name__}: {e}"}


def fmt_body(body, pretty=True):
    if pretty:
        try:
            return json.dumps(json.loads(body), ensure_ascii=False, indent=2)
        except Exception:
            pass
    return body


def cmd_test(args):
    headers = {}
    for h in args.header or []:
        k, _, v = h.partition(":")
        headers[k.strip()] = v.strip()
    r = request(args.method, args.url, data=args.data, headers=headers, timeout=args.timeout)
    print(f"{args.method.upper()} {args.url}")
    print(f"状态：{r['status']}  耗时：{r['ms']}ms  {'OK' if r['ok'] else '失败'}")
    if r.get("error"):
        print(f"错误：{r['error']}")
    body = fmt_body(r["body"])
    if body:
        print("--- 响应 ---")
        print(body[:args.max_chars])
    return 0 if r["ok"] else 1


def cmd_check(args):
    urls = []
    for line in open(args.file, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            parts = line.split(None, 1)
            urls.append((parts[0], parts[1] if len(parts) > 1 else "GET"))
    rows = []
    for url, method in urls:
        r = request(method, url, timeout=args.timeout)
        rows.append((url, method, r))
    lines = ["# 接口巡检报告", "", "| 接口 | 方法 | 状态 | 耗时ms | 结果 |", "|---|---|---|---|---|"]
    ok_count = 0
    for url, method, r in rows:
        ok = r["ok"] and r["status"] and r["status"] < 400
        ok_count += ok
        lines.append(f"| {url} | {method} | {r['status'] or '-'} | {r['ms']} | {'✅' if ok else '❌ ' + (r.get('error') or '')} |")
    slow = [(u, r) for u, m, r in rows if r["ms"] > args.slow_ms]
    if slow:
        lines += ["", f"## 慢接口（>{args.slow_ms}ms）"] + [f"- {u}：{r['ms']}ms" for u, r in slow]
    lines += ["", f"共 {len(rows)} 个接口，正常 {ok_count} 个，异常 {len(rows) - ok_count} 个。"]
    report = "\n".join(lines)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(report)
        print(f"报告已写出 {args.out}")
    print(report)
    return 0 if ok_count == len(rows) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="API 小工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("test", help="测试单个接口")
    p.add_argument("url"); p.add_argument("--method", default="GET")
    p.add_argument("--data"); p.add_argument("--header", action="append")
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--max-chars", type=int, default=2000)
    p.set_defaults(func=cmd_test)
    p = sub.add_parser("check", help="批量巡检（文件每行：URL [方法]）")
    p.add_argument("file"); p.add_argument("-o", "--out")
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--slow-ms", type=int, default=3000)
    p.set_defaults(func=cmd_check)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
