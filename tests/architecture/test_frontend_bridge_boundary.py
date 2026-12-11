# SPDX-License-Identifier: AGPL-3.0-only
"""前端只许经端口碰桥（2026-12-11 引入桥接端口层时定）。

判据：前端源码里除 `lib/bridge/pywebview.ts`（真实端口实现）与 `overlay/`（游戏内覆盖层是
独立构建、有自己的桥）之外，不许出现 `window.pywebview`。注释行不算。

为什么：裸调用会绕过"桥未就绪的等待"与"失败怎么告诉用户"两条既有语义，历史上已经因此
出现过 `api[e] is not a function` 与"点了没反应"两类问题。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "frontend" / "src"

#: 允许直接碰 window.pywebview 的位置（端口实现本身，与独立的覆盖层构建）
ALLOWED = (
    "lib/bridge/pywebview.ts",
    "overlay/",
)


def _offenders() -> list[str]:
    hits: list[str] = []
    for path in sorted(SRC.rglob("*")):
        if path.suffix not in {".vue", ".js", ".ts"} or not path.is_file():
            continue
        rel = path.relative_to(SRC).as_posix()
        if any(rel == item or rel.startswith(item) for item in ALLOWED):
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "window.pywebview" not in line:
                continue
            stripped = line.strip()
            if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("/*"):
                continue
            hits.append(f"{rel}:{lineno}: {stripped[:90]}")
    return hits


def test_only_the_bridge_port_touches_pywebview() -> None:
    offenders = _offenders()
    assert not offenders, (
        "这些地方绕过了桥接端口（只能用 lib/bridge 的 call / callQuiet / currentPort）：\n  "
        + "\n  ".join(offenders)
    )
