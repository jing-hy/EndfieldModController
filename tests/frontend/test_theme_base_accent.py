# SPDX-License-Identifier: AGPL-3.0-only
"""主题拆成「底色 + 强调色」两维（2026-11-28 用户：「背景色应该和强调色应该分开能选择」）。

约束：`config.py` 的 THEME_BASES / THEME_ACCENTS 必须与 `frontend/src/store.js` 完全一致，
否则用户选的存不住（2026-10-04 踩过：两边不一致 ⇒ 选琥珀后下次启动被静默改回 light）。
旧配置（theme=amber/...）必须迁移成 dark + 对应强调色，不能直接变浅色。

本文件只管**后端**这一半：白名单取值 + 旧配置迁移。前端那一半（store.js 的白名单、
applyTheme / setThemeAccent 的 DOM 与落盘、tokens.css 的变量、index.html 的首屏脚本）
是行为断言，见 `frontend/tests/theme-base-accent.test.js`。
"""
from __future__ import annotations

import json
from pathlib import Path

from endfieldmodcontroller.config import AppConfig, THEME_ACCENTS, THEME_BASES


def _write(tmp_path: Path, payload: dict) -> Path:
    path = tmp_path / "config.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_legacy_six_way_theme_migrates_to_dark_plus_accent(tmp_path: Path) -> None:
    cfg = AppConfig.load(_write(tmp_path, {"theme": "amber"}))
    assert cfg.theme == "dark"
    assert cfg.theme_accent == "amber"


def test_new_dimensions_are_kept(tmp_path: Path) -> None:
    cfg = AppConfig.load(_write(tmp_path, {"theme": "dark", "theme_accent": "emerald"}))
    assert cfg.theme == "dark"
    assert cfg.theme_accent == "emerald"


def test_invalid_values_fall_back(tmp_path: Path) -> None:
    cfg = AppConfig.load(_write(tmp_path, {"theme": "neon", "theme_accent": "rainbow"}))
    assert cfg.theme == "light"
    assert cfg.theme_accent == "blue"


def test_whitelists_match_frontend() -> None:
    """后端钉住这两组值；前端 store.js 导出的必须是同样的两组（行为断言在 vitest）。

    不一致的后果是"选琥珀下次启动被改回 light"——两边各钉一份同样的值即构成契约。
    """
    assert THEME_BASES == ("light", "dark")
    assert THEME_ACCENTS == ("blue", "amber", "cyan", "violet", "emerald")
