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

#: 只允许出现在演示构建里的标识（模拟端口与夹具的专属文案/符号）
DEMO_MARKERS = (
    "模拟数据里没有这张封面",
    "scenarioFromUrl",
    "已同步到游戏目录（模拟）",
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
    # 正式产物里**不许**出现演示数据 / 模拟端口（用户准则：正式版不含测试通道）。
    # 判据：演示构建专属的文案与符号一个都不许有；出现即说明 __UI_DEMO__ 的常量折叠失效。
    demo_leaks = [marker for marker in DEMO_MARKERS if marker in index.read_text(encoding="utf-8")]
    if demo_leaks:
        print("正式产物里混进了演示数据（检查 __UI_DEMO__ 的常量折叠）：", file=sys.stderr)
        for marker in demo_leaks:
            print(f"  · {marker}", file=sys.stderr)
        return 4

    print(f"OK：{index.relative_to(ROOT)}（{index.stat().st_size // 1024} KB）")
    print(f"OK：{overlay.relative_to(ROOT)}（{overlay.stat().st_size // 1024} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
