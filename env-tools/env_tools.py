#!/usr/bin/env python3
"""环境检查工具：Python 版本/已装包清单 / 系统信息汇总 / 依赖缺失检查。

纯标准库（importlib.metadata + platform）。依赖检查读 requirements.txt，
支持常见写法：name、name==1.2.3、name>=1.0、name~=1.4、name[extra]、注释与空行；
版本号比较用标准库 packaging 不可用时的内置简单比较（数字段逐段比）。
"""
import argparse
import platform
import re
import sys
from importlib import metadata
from pathlib import Path


def python_info():
    return {
        "version": platform.python_version(),
        "implementation": platform.python_implementation(),
        "executable": sys.executable,
        "pip_hint": "pip 可用" if _has_module("pip") else "未检测到 pip 模块（可用 python -m ensurepip 安装）",
    }


def _has_module(name):
    import importlib.util
    return importlib.util.find_spec(name) is not None


def system_info():
    info = {
        "系统": f"{platform.system()} {platform.release()}",
        "架构": platform.machine(),
        "处理器": platform.processor() or "（未报告）",
        "主机名": platform.node(),
    }
    try:
        import os
        info["CPU 核心数"] = str(os.cpu_count())
        info["当前目录"] = os.getcwd()
    except Exception:
        pass
    return info


def installed_packages():
    """已装包清单：[(名称, 版本)]，按名称排序（名称统一小写去重）。"""
    seen = {}
    for dist in metadata.distributions():
        name = dist.metadata.get("Name")
        if not name:
            continue
        seen[name.lower()] = (name, dist.version)
    return [seen[k] for k in sorted(seen)]


def _norm_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def _parse_version(v):
    parts = []
    for seg in re.split(r"[.\-+_]", v):
        m = re.match(r"(\d+)", seg)
        parts.append(int(m.group(1)) if m else 0)
    return parts


def version_satisfies(installed, spec):
    """spec 形如 ==1.2.3 / >=1.0 / <=2.0 / ~=1.4 / >1.0 / <2.0 / !=1.5，逗号分隔多条。"""
    iv = _parse_version(installed)
    for clause in spec.split(","):
        clause = clause.strip()
        m = re.match(r"^(==|>=|<=|~=|!=|>|<)\s*([\w.\-+*]+)$", clause)
        if not m:
            return False, f"无法解析版本约束：{clause}"
        op, want = m.groups()
        if want.endswith(".*"):
            prefix = _parse_version(want[:-2])
            ok = iv[:len(prefix)] == prefix
            if op == "==" and ok:
                continue
            return False, f"需要 {clause}，实际 {installed}"
        wv = _parse_version(want)
        n = max(len(iv), len(wv))
        a = iv + [0] * (n - len(iv))
        b = wv + [0] * (n - len(wv))
        cmp = (a > b) - (a < b)
        ok = {
            "==": cmp == 0, "!=": cmp != 0, ">=": cmp >= 0,
            "<=": cmp <= 0, ">": cmp > 0, "<": cmp < 0,
            "~=": cmp >= 0 and a[:max(1, len(wv) - 1)] == b[:max(1, len(wv) - 1)],
        }[op]
        if not ok:
            return False, f"需要 {clause}，实际 {installed}"
    return True, ""


def parse_requirements(text):
    """解析 requirements.txt 文本，返回 [(包名, 约束串, 原行)]。"""
    reqs = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        line = line.split(";")[0].strip()  # 去环境标记
        m = re.match(r"^([A-Za-z0-9_.\-]+)(\[[^\]]*\])?\s*(.*)$", line)
        if m:
            reqs.append((m.group(1), m.group(3).strip(), raw.strip()))
    return reqs


def check_requirements(path):
    """返回 (满足列表, 问题列表)，问题含缺失与版本不符，附 pip install 建议。"""
    text = Path(path).read_text(encoding="utf-8")
    installed = {_norm_name(n): v for n, v in installed_packages()}
    ok_list, problems = [], []
    for name, spec, raw in parse_requirements(text):
        key = _norm_name(name)
        if key not in installed:
            problems.append((name, f"未安装（{raw}）", f"pip install {name}"))
            continue
        if spec:
            ok, why = version_satisfies(installed[key], spec)
            if not ok:
                problems.append((name, f"版本不符：{why}", f"pip install \"{raw.split(';')[0].strip()}\""))
                continue
        ok_list.append((name, installed[key]))
    return ok_list, problems


def cmd_info(args):
    py = python_info()
    print("# 环境信息")
    print(f"Python：{py['version']}（{py['implementation']}）")
    print(f"解释器：{py['executable']}")
    print(f"pip：{py['pip_hint']}")
    print("\n## 系统")
    for k, v in system_info().items():
        print(f"- {k}：{v}")
    pkgs = installed_packages()
    print(f"\n## 已装包（共 {len(pkgs)} 个）")
    show = pkgs if args.all else pkgs[:args.top]
    for name, ver in show:
        print(f"- {name} {ver}")
    if not args.all and len(pkgs) > args.top:
        print(f"……还有 {len(pkgs) - args.top} 个，加 --all 看全部")
    return 0


def cmd_packages(args):
    pkgs = installed_packages()
    if args.filter:
        pkgs = [p for p in pkgs if args.filter.lower() in p[0].lower()]
    for name, ver in pkgs:
        print(f"{name}=={ver}")
    print(f"# 共 {len(pkgs)} 个包")
    return 0


def cmd_check(args):
    path = Path(args.requirements)
    if not path.is_file():
        raise SystemExit(f"文件不存在：{path}")
    ok_list, problems = check_requirements(path)
    print(f"# 依赖检查：{path}")
    print(f"满足：{len(ok_list)} 个；问题：{len(problems)} 个")
    for name, ver in ok_list:
        print(f"- ✅ {name} {ver}")
    for name, why, fix in problems:
        print(f"- ❌ {name}：{why}\n     修复：{fix}")
    if problems:
        print("\n一键修复（逐条执行上面的 pip install，或）：pip install -r " + str(path))
        return 1
    print("\n全部依赖满足 ✅")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="环境检查工具：版本/包清单/系统信息/依赖检查")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("info", help="Python 版本 + 系统信息 + 已装包概览")
    pi.add_argument("--top", type=int, default=20, help="已装包显示前 N 个（默认 20）")
    pi.add_argument("--all", action="store_true", help="显示全部已装包")
    pi.set_defaults(func=cmd_info)

    pp = sub.add_parser("packages", help="已装包清单（name==version 格式）")
    pp.add_argument("--filter", default=None, help="只看名称含该关键词的包")
    pp.set_defaults(func=cmd_packages)

    pc = sub.add_parser("check", help="检查 requirements.txt 依赖是否满足")
    pc.add_argument("requirements", nargs="?", default="requirements.txt", help="requirements 文件（默认 requirements.txt）")
    pc.set_defaults(func=cmd_check)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
