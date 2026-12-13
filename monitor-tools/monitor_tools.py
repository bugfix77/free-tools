#!/usr/bin/env python3
"""监控工具：网站可用性监控、本地端口检查、监控报告。

纯标准库。check 单次巡检（有故障退出码1，可配定时任务做门禁）；
watch 循环监控（状态变化写告警日志）；port 查端口通不通；
report 把巡检记录汇总成 Markdown 可用率报告。
只做常规可用性检查（标准请求头、不绕登录/验证码），请监控自己的站点。
"""

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

USER_AGENT = "77Studio-Monitor/1.0 (availability check)"


def now_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- 网站检查

def check_url(url, timeout=10, expect=None, opener=None):
    """检查单个网址。返回 dict：ts/url/status/ms/ok/error。

    expect：期望状态码集合（如 {200}）；默认 <400 视为可用。
    """
    if "://" not in url:
        url = "https://" + url
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT},
                                 method="GET")
    start = time.monotonic()
    status, error = None, ""
    try:
        open_fn = opener.open if opener is not None else urllib.request.urlopen
        with open_fn(req, timeout=timeout) as resp:
            status = resp.status
            resp.read(1024)
    except urllib.error.HTTPError as e:
        status = e.code
        error = f"HTTP {e.code}"
    except Exception as e:  # URLError/超时/SSL 等
        error = f"{type(e).__name__}: {e}"
    ms = int((time.monotonic() - start) * 1000)
    if status is None:
        ok = False
    elif expect:
        ok = status in expect
    else:
        ok = status < 400
    return {"ts": now_iso(), "url": url, "status": status,
            "ms": ms, "ok": ok, "error": error}


def check_urls(urls, timeout=10, expect=None, opener=None):
    return [check_url(u, timeout=timeout, expect=expect, opener=opener)
            for u in urls]


def read_url_list(path):
    urls = []
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                urls.append(line)
    return urls


def save_results(results, path):
    with open(path, "a", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def format_check_table(results, slow_ms=3000):
    lines = [f"{'状态':<6}{'耗时':>8}  网址"]
    for r in results:
        mark = "OK" if r["ok"] else "DOWN"
        slow = "（慢）" if r["ok"] and r["ms"] > slow_ms else ""
        status = r["status"] if r["status"] is not None else "-"
        extra = f"  {r['error']}" if r["error"] and not r["ok"] else ""
        lines.append(f"{mark:<6}{r['ms']:>6}ms  [{status}] {r['url']}{slow}{extra}")
    down = sum(1 for r in results if not r["ok"])
    lines.append(f"\n共 {len(results)} 个：可用 {len(results) - down}，故障 {down}")
    return "\n".join(lines)


# ---------------------------------------------------------------- 循环监控

class Monitor:
    """状态机：记录每个网址上次状态，变化时产出告警事件。"""

    def __init__(self, slow_ms=3000):
        self.state = {}  # url -> ok bool
        self.slow_ms = slow_ms

    def feed(self, result):
        """喂入一次检查结果，返回告警事件列表 [(事件, 结果)]。"""
        events = []
        url = result["url"]
        prev = self.state.get(url)
        if not result["ok"] and prev is not False:
            events.append(("DOWN", result))
        elif result["ok"] and prev is False:
            events.append(("RECOVERED", result))
        elif result["ok"] and result["ms"] > self.slow_ms:
            events.append(("SLOW", result))
        self.state[url] = result["ok"]
        return events


def write_alerts(events, log_path):
    if not events:
        return
    with open(log_path, "a", encoding="utf-8") as f:
        for kind, r in events:
            detail = r["error"] or f"HTTP {r['status']}"
            f.write(f"{r['ts']} [{kind}] {r['url']} {r['ms']}ms {detail}\n")


def watch(urls, interval=60, rounds=0, timeout=10, expect=None,
          alert_log="monitor_alerts.log", save=None, slow_ms=3000,
          opener=None, sleep=time.sleep, out=print):
    """循环监控。rounds=0 表示一直跑（Ctrl+C 停止）。返回总轮数。"""
    mon = Monitor(slow_ms=slow_ms)
    done = 0
    try:
        while rounds == 0 or done < rounds:
            results = check_urls(urls, timeout=timeout, expect=expect,
                                 opener=opener)
            if save:
                save_results(results, save)
            for r in results:
                events = mon.feed(r)
                write_alerts(events, alert_log)
                for kind, er in events:
                    out(f"{er['ts']} [{kind}] {er['url']} {er['ms']}ms "
                        f"{er['error'] or 'HTTP ' + str(er['status'])}")
            done += 1
            if rounds == 0 or done < rounds:
                sleep(interval)
    except KeyboardInterrupt:
        out("监控已停止")
    return done


# ---------------------------------------------------------------- 端口检查

def check_port(host, port, timeout=3):
    """检查 host:port 是否可连。返回 dict。"""
    start = time.monotonic()
    ok, error = False, ""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            ok = True
    except OSError as e:
        error = f"{type(e).__name__}: {e}"
    ms = int((time.monotonic() - start) * 1000)
    return {"ts": now_iso(), "host": host, "port": port,
            "ms": ms, "ok": ok, "error": error}


def parse_host_port(text, default_host="127.0.0.1"):
    if ":" in text:
        host, _, port = text.rpartition(":")
        return host or default_host, int(port)
    return default_host, int(text)


# ---------------------------------------------------------------- 监控报告

def load_results(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_report(rows):
    """把巡检记录汇总成 Markdown 报告。"""
    if not rows:
        return "# 监控报告\n\n暂无巡检记录。\n"
    by_url = {}
    for r in rows:
        by_url.setdefault(r["url"], []).append(r)
    ts_all = sorted(r["ts"] for r in rows)
    lines = ["# 网站可用性监控报告", "",
             f"记录区间：{ts_all[0]} ～ {ts_all[-1]}，共 {len(rows)} 次检查。",
             "", "| 网址 | 检查次数 | 可用率 | 平均耗时 | 最慢 | 故障次数 | 当前状态 |",
             "|---|---|---|---|---|---|---|"]
    for url, rs in sorted(by_url.items()):
        ok_n = sum(1 for r in rs if r["ok"])
        rate = ok_n / len(rs) * 100
        avg = sum(r["ms"] for r in rs) / len(rs)
        slowest = max(r["ms"] for r in rs)
        last = rs[-1]
        state = "可用" if last["ok"] else f"故障（{last['error'] or last['status']}）"
        lines.append(f"| {url} | {len(rs)} | {rate:.1f}% | {avg:.0f}ms | "
                     f"{slowest}ms | {len(rs) - ok_n} | {state} |")
    downs = [r for r in rows if not r["ok"]]
    lines += ["", "## 故障记录", ""]
    if downs:
        for r in downs[-20:]:
            lines.append(f"- {r['ts']} {r['url']}：{r['error'] or 'HTTP ' + str(r['status'])}（{r['ms']}ms）")
    else:
        lines.append("无故障记录。")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- 命令行

def _collect_urls(args):
    urls = list(args.urls or [])
    if args.file:
        urls += read_url_list(args.file)
    return urls


def _expect_set(text):
    if not text:
        return None
    return {int(x) for x in text.split(",") if x.strip()}


def cmd_check(args):
    urls = _collect_urls(args)
    if not urls:
        print("没有要检查的网址：给网址参数或用 -f 清单文件", file=sys.stderr)
        return 2
    results = check_urls(urls, timeout=args.timeout,
                         expect=_expect_set(args.expect))
    print(format_check_table(results, slow_ms=args.slow_ms))
    if args.save:
        save_results(results, args.save)
        print(f"记录已追加到 {args.save}")
    return 1 if any(not r["ok"] for r in results) else 0


def cmd_watch(args):
    urls = _collect_urls(args)
    if not urls:
        print("没有要监控的网址：给网址参数或用 -f 清单文件", file=sys.stderr)
        return 2
    print(f"开始监控 {len(urls)} 个网址，每 {args.interval} 秒一轮"
          f"{'，共 ' + str(args.rounds) + ' 轮' if args.rounds else '，Ctrl+C 停止'}；"
          f"告警日志：{args.alert_log}")
    watch(urls, interval=args.interval, rounds=args.rounds,
          timeout=args.timeout, expect=_expect_set(args.expect),
          alert_log=args.alert_log, save=args.save, slow_ms=args.slow_ms)
    return 0


def cmd_port(args):
    targets = [parse_host_port(t, default_host=args.host) for t in args.targets]
    bad = 0
    for host, port in targets:
        r = check_port(host, port, timeout=args.timeout)
        mark = "OPEN" if r["ok"] else "CLOSED"
        print(f"{mark:<7}{r['ms']:>6}ms  {host}:{port}"
              f"{'' if r['ok'] else '  ' + r['error']}")
        bad += 0 if r["ok"] else 1
    print(f"\n共 {len(targets)} 个端口：开放 {len(targets) - bad}，关闭/不通 {bad}")
    return 1 if bad else 0


def cmd_report(args):
    rows = load_results(args.results)
    text = build_report(rows)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"报告已写入 {args.out}（{len(rows)} 条记录）")
    else:
        print(text)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="监控工具：网站可用性/端口检查/监控报告")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name, helptext in (("check", "单次巡检网址可用性"),
                           ("watch", "循环监控，状态变化写告警日志")):
        s = sub.add_parser(name, help=helptext)
        s.add_argument("urls", nargs="*", help="网址（可多个）")
        s.add_argument("-f", "--file", default=None, help="网址清单文件（一行一个，# 开头为注释）")
        s.add_argument("--timeout", type=float, default=10, help="单次超时秒数（默认10）")
        s.add_argument("--expect", default=None, help="期望状态码，如 200 或 200,301（默认<400算可用）")
        s.add_argument("--slow-ms", type=int, default=3000, help="慢响应阈值毫秒（默认3000）")
        s.add_argument("--save", default=None, help="把每次结果追加到该 JSONL 记录文件")
        if name == "watch":
            s.add_argument("--interval", type=int, default=60, help="轮询间隔秒数（默认60）")
            s.add_argument("--rounds", type=int, default=0, help="跑几轮后停（0=一直跑）")
            s.add_argument("--alert-log", default="monitor_alerts.log", help="告警日志文件")
    sub.choices["check"].set_defaults(func=cmd_check)
    sub.choices["watch"].set_defaults(func=cmd_watch)

    s = sub.add_parser("port", help="检查本地/远程端口是否开放")
    s.add_argument("targets", nargs="+", help="端口或 host:port，如 8080 127.0.0.1:3306 example.com:443")
    s.add_argument("--host", default="127.0.0.1", help="只给端口时的默认主机")
    s.add_argument("--timeout", type=float, default=3, help="连接超时秒数（默认3）")
    s.set_defaults(func=cmd_port)

    s = sub.add_parser("report", help="由巡检记录生成可用率报告")
    s.add_argument("results", help="巡检记录 JSONL（check/watch 的 --save 文件）")
    s.add_argument("-o", "--out", default=None, help="报告输出文件（默认打印）")
    s.set_defaults(func=cmd_report)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
