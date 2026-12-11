# SPDX-License-Identifier: AGPL-3.0-only
"""主题白名单的**形态契约**：后端 / 前端领域层 / 首屏内联脚本三处逐项一致。

为什么放在 architecture 组：这里必须读源码文本才能确认（白名单是三条各自独立写的字面量，
没有运行期可比对的入口）。行为断言（选色、落盘、迁移）在别处：
`tests/frontend/test_theme_base_accent.py` 与 `frontend/tests/theme-base-accent.test.js`。

2026-12-11：前端白名单从 `store.js` 收敛到 `domain/theme.ts`（唯一真源），本条随之改读新位置。
"""
from __future__ import annotations

import re
from pathlib import Path

from endfieldmodcontroller.config import THEME_ACCENTS, THEME_BASES

ROOT = Path(__file__).resolve().parents[2]


def _quoted(literal: str) -> list[str]:
    """从一段 JS/TS 的数组字面量里取出字符串项（顺序保留）。"""
    return re.findall(r'"([^"]+)"', literal)


def _domain_whitelists() -> tuple[list[str], list[str]]:
    source = (ROOT / "frontend" / "src" / "domain" / "theme.ts").read_text(encoding="utf-8")
    bases = re.search(r"export const THEME_BASES = \[(.*?)\] as const;", source, re.S)
    accents = re.search(r"export const THEME_ACCENTS = \[(.*?)\] as const;", source, re.S)
    assert bases and accents, "domain/theme.ts 的白名单形状变了，先看本条测试怎么读的"
    return _quoted(bases.group(1)), _quoted(accents.group(1))


def _inline_script_whitelists() -> tuple[list[str], list[str]]:
    html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    bases = re.search(r"var bases = \[(.*?)\];", html, re.S)
    accents = re.search(r"var accents = \[(.*?)\];", html, re.S)
    assert bases and accents, "index.html 的首屏脚本形状变了，先看本条测试怎么读的"
    return _quoted(bases.group(1)), _quoted(accents.group(1))


def test_backend_whitelists_are_the_agreed_values() -> None:
    assert list(THEME_BASES) == ["light", "dark"]
    assert list(THEME_ACCENTS) == ["blue", "amber", "cyan", "violet", "emerald"]


def test_whitelists_are_identical_in_three_places() -> None:
    """后端 / 前端领域层 / 首屏内联脚本三处白名单逐项一致（顺序也算）。"""
    domain_bases, domain_accents = _domain_whitelists()
    inline_bases, inline_accents = _inline_script_whitelists()
    assert domain_bases == list(THEME_BASES), f"domain/theme.ts 的底色 {domain_bases} 与后端不一致"
    assert domain_accents == list(THEME_ACCENTS), f"domain/theme.ts 的强调色 {domain_accents} 与后端不一致"
    assert inline_bases == list(THEME_BASES), f"index.html 首屏脚本的底色 {inline_bases} 与后端不一致"
    assert inline_accents == list(THEME_ACCENTS), f"index.html 首屏脚本的强调色 {inline_accents} 与后端不一致"
