#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""把两套前端产物一次性构建出来（主界面 + 游戏内覆盖层）。

为什么必须有这个脚本：

主界面用 viteSingleFile 且配置了 build.emptyOutDir=true，而覆盖层的产物
web/dist/overlay/overlay.html 正好在同一个 web/dist 下面 —— 于是
**先构建覆盖层、再构建主界面，覆盖层会被静默清掉**（2026-11-29 实测踩到：
面板产物消失、程序启动时报"统一面板未构建"，而源码里明明有 overlay.html）。

顺序固定为：主界面 → 覆盖层。任何一步失败都以非零退出，别让打包拿到半套产物。
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"

BUILDS = (
    ("主界面", []),
    ("覆盖层", ["--config", "vite.overlay.config.js"]),
)


def main() -> int:
    node_exe = shutil.which("node")
    if not node_exe:
        print("找不到 node：请先安装 Node.js 或把它加进 PATH", file=sys.stderr)
        return 2
    vite = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
    if not vite.is_file():
        print(f"找不到 {vite}：先在 frontend/ 里跑一次依赖安装", file=sys.stderr)
        return 2

    for name, extra in BUILDS:
        print(f"== 构建{name} ==")
        result = subprocess.run(
            [node_exe, str(vite), "build", *extra],
            cwd=str(FRONTEND),
        )
        if result.returncode != 0:
            print(f"{name}构建失败（exit {result.returncode}）", file=sys.stderr)
            return result.returncode

    index = ROOT / "web" / "dist" / "index.html"
    overlay = ROOT / "web" / "dist" / "overlay" / "overlay.html"
    missing = [str(path) for path in (index, overlay) if not path.is_file()]
    if missing:
        joiner = chr(10) + "  "
        print("构建完成但产物缺失：" + joiner + joiner.join(missing), file=sys.stderr)
        return 3
    print(f"OK：{index.relative_to(ROOT)}（{index.stat().st_size // 1024} KB）")
    print(f"OK：{overlay.relative_to(ROOT)}（{overlay.stat().st_size // 1024} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
