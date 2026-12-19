# SPDX-License-Identifier: AGPL-3.0-only
"""交付前的一条命令（2026-12-12 加）。

用法：

    python scripts/check_all.py              # 交付一张卡：与改动相关的测试 + 守护 + 前端检查 + 文档
    python scripts/check_all.py --full       # push / 合并 / 发版前：全量测试 + 前端 vitest + 文档
    python scripts/check_all.py --no-tests   # 只跑检查，不跑测试（只改文档时用）
    python scripts/check_all.py --install-hook   # 装 .git/hooks/pre-push（自动跑 --full）

为什么要有它：CI 已按用户要求停用（全部本机跑），于是"记得跑哪几步"成了唯一防线 ——
规范写得再细，靠自觉执行就等于没有闸。本脚本把该跑的四件事串成一条命令并给一张结论表：

    ① 测试（默认只跑与 git 改动相关的；--full 跑全量，含守护组）
    ② 前端（typecheck + lint；--full 时加 vitest）
    ③ 文档（版本行 / 中英同构，scripts/check_docs.py）
    ④ 语法（全部 Python 模块 py_compile）

结构树 validate 不在本脚本里（要 normify 环境），改过后端源码时按 CONTRIBUTING 单独跑。
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
HOOK = ROOT / ".git" / "hooks" / "pre-push"


def _fix_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass


def _run(cmd: list[str], *, cwd: Path | None = None, label: str = "") -> bool:
    shown = " ".join(cmd)
    if len(shown) > 160:
        shown = shown[:157] + "..."
    print(f"== {label}：{shown} ==", flush=True)
    done = subprocess.run(cmd, cwd=str(cwd or ROOT))
    return done.returncode == 0


def step_python() -> tuple[str, bool, str]:
    # 一次性把几百个路径塞进命令行会撞 Windows 的 8191 字符上限（WinError 206），用 compileall 走目录。
    ok = _run([sys.executable, "-m", "compileall", "-q", "endfieldmodcontroller"], label="语法")
    return ("语法", ok, "endfieldmodcontroller")


def step_tests(full: bool) -> tuple[str, bool, str]:
    cmd = [sys.executable, "scripts/run_tests.py"]
    if full:
        # 前端 vitest 统一由 step_frontend(True) 跑一次，避免全量重复执行两遍
        cmd.append("--skip-frontend")
    else:
        cmd.append("--changed")
    label = "测试（全量）" if full else "测试（改动相关）"
    ok = _run(cmd, label=label)
    return ("测试", ok, label)


def _npm() -> str | None:
    return shutil.which("npm.cmd") or shutil.which("npm")


def step_frontend(full: bool) -> tuple[str, bool, str]:
    npm = _npm()
    if not npm or not (FRONTEND / "node_modules").is_dir():
        return ("前端", True, "跳过（没装 node_modules）")
    if not _run([npm, "run", "check"], cwd=FRONTEND, label="前端 typecheck + lint"):
        return ("前端", False, "typecheck / lint 失败")
    if full:
        if not _run([npm, "test", "--silent"], cwd=FRONTEND, label="前端 vitest"):
            return ("前端", False, "vitest 失败")
        return ("前端", True, "check + vitest")
    return ("前端", True, "check（vitest 留给 --full）")


def step_docs() -> tuple[str, bool, str]:
    ok = _run([sys.executable, "scripts/check_docs.py"], label="文档一致性")
    return ("文档", ok, "版本行 / 中英同构")


def install_hook() -> int:
    if not (ROOT / ".git").is_dir():
        print("!! 不是 git 仓库，装不了 hook")
        return 1
    HOOK.parent.mkdir(parents=True, exist_ok=True)
    HOOK.write_text(
        "#!/bin/sh\n"
        "# 由 scripts/check_all.py --install-hook 生成：push 前跑全量检查（约 3 分钟）。\n"
        "# 临时跳过：git push --no-verify\n"
        "cd \"$(git rev-parse --show-toplevel)\" || exit 1\n"
        "python scripts/check_all.py --full\n",
        encoding="utf-8",
    )
    print(f"已装 pre-push：{HOOK}")
    return 0


def main(argv: list[str] | None = None) -> int:
    _fix_console()
    parser = argparse.ArgumentParser(description="交付前检查（测试 + 前端 + 文档 + 语法）")
    parser.add_argument("--full", action="store_true", help="全量测试 + 前端 vitest（push / 合并 / 发版前）")
    parser.add_argument("--no-tests", action="store_true", help="跳过测试步骤")
    parser.add_argument("--install-hook", action="store_true", help="安装 .git/hooks/pre-push")
    args = parser.parse_args(argv)
    if args.install_hook:
        return install_hook()

    results: list[tuple[str, bool, str]] = []
    if not args.no_tests:
        results.append(step_tests(args.full))
    results.append(step_frontend(args.full))
    results.append(step_docs())
    results.append(step_python())

    print()
    print("== 结论 ==")
    for name, ok, note in results:
        print(f"  {'通过' if ok else '失败'}  {name:<6}{note}")
    failed = [name for name, ok, _ in results if not ok]
    if failed:
        print(f"!! 有 {len(failed)} 项没通过：{'、'.join(failed)}")
        return 1
    print("全部通过。" + ("（全量）" if args.full else "（改动相关）"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
