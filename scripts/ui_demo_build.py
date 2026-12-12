#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""构建「离线演示版」前端：不接后端，用模拟端口 + 夹具渲染。

为什么要有它：视觉评审、配色回归、Sonnet 看图，都要求在**没有 pywebview 桥**的环境里
看到真实页面。演示版和正式版是同一份源码、同一次编译，只有 `VITE_UI_DEMO=1` 这个常量不同：

  · 正式版：`__UI_DEMO__=false` ⇒ 模拟端口与夹具被摇掉（有守护测试核对产物）；
  · 演示版：`__UI_DEMO__=true`  ⇒ 模拟端口接管，`?scenario=empty|characters|big|failure` 切场景。

产物写到 `_tmp/ui-demo/index.html`（单文件，`_tmp/` 已 gitignore），不污染 `web/dist`。

前置（干净 clone 要手动补，脚本缺什么就报什么）：装 Node.js（≥18）加进 PATH，
并在 `frontend/` 里跑过一次依赖安装（`npm install`）—— 演示版靠那里的 vite 构建。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
OUT = ROOT / "_tmp" / "ui-demo"

#: 演示版必须能看到的标识（模拟端口 / 夹具里的专属文案）
MARKERS = ("模拟数据里没有这张封面", "scenarioFromUrl")


def main() -> int:
    node = shutil.which("node")
    if not node:
        print("找不到 node：请先安装 Node.js 或把它加进 PATH", file=sys.stderr)
        return 2
    vite = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
    if not vite.is_file():
        print(f"找不到 {vite}：先在 frontend/ 里跑一次依赖安装（cd frontend && npm install），"
              "它不进仓库。", file=sys.stderr)
        return 2

    env = os.environ.copy()
    env["VITE_UI_DEMO"] = "1"
    result = subprocess.run(
        [node, str(vite), "build", "--outDir", str(OUT), "--emptyOutDir"],
        cwd=str(FRONTEND),
        env=env,
    )
    if result.returncode != 0:
        return result.returncode

    index = OUT / "index.html"
    if not index.is_file():
        print(f"构建完成但产物缺失：{index}", file=sys.stderr)
        return 3
    html = index.read_text(encoding="utf-8")
    missing = [marker for marker in MARKERS if marker not in html]
    if missing:
        print("演示版不含模拟端口/夹具，正式版与演示版是不是接反了？缺：", file=sys.stderr)
        for marker in missing:
            print(f"  · {marker}", file=sys.stderr)
        return 4
    print(f"OK：{index.relative_to(ROOT)}（{index.stat().st_size // 1024} KB）")
    print("   场景：?scenario=empty | characters | big | failure（默认是常规库）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())