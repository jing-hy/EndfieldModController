# SPDX-License-Identifier: AGPL-3.0-only
"""商城 Mod 兼容性初筛（可能不支持标签）测试。"""
from __future__ import annotations

from endfieldmodcontroller.usecases.store import compat


def test_detect_unsupported_flags_bem_only_files() -> None:
    result = compat.detect_unsupported(
        {"name": "某角色换色"},
        files=[{"name": "model.bem"}],
    )
    assert result["maybe_unsupported"] is True
    assert result["unsupported_reason"]


def test_detect_unsupported_allows_archive_without_hints() -> None:
    result = compat.detect_unsupported(
        {"name": "普通角色皮肤"},
        files=[{"name": "skin_release.zip"}],
        description="替换角色服装，直接放入 Mods 使用。",
    )
    assert result["maybe_unsupported"] is False
    assert result["unsupported_reason"] == ""


def test_detect_unsupported_flags_title_and_description_signals() -> None:
    r_bem = compat.detect_unsupported({"name": "[BEM] 远坂凛替换洁尔佩塔"})
    assert r_bem["maybe_unsupported"] is True

    r_better = compat.detect_unsupported(
        {"name": "基石配色-管理员"},
        files=[{"name": "-__0130c.zip"}],
        description="注意：我不会提供Better Endfield以外的版本",
    )
    assert r_better["maybe_unsupported"] is True
    assert "Better Endfield" in r_better["unsupported_reason"]

    r_no_ini = compat.detect_unsupported(
        {"name": "角色测试包"},
        summary="缺少 ini，仅供预览",
    )
    assert r_no_ini["maybe_unsupported"] is True

    r_eff = compat.detect_unsupported(
        {"name": "特效替换"},
        description="仅支持 EFF 使用",
    )
    assert r_eff["maybe_unsupported"] is True


def test_detect_unsupported_allows_bem_when_ini_present() -> None:
    result = compat.detect_unsupported(
        {"name": "混合包"},
        files=[{"name": "model.bem"}, {"name": "mod.ini"}],
    )
    assert result["maybe_unsupported"] is False
