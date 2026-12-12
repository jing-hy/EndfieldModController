# SPDX-License-Identifier: AGPL-3.0-only
"""对外文档与 skill 的合规守护：版本行（中英四份 + 发布说明）与 skill 违禁词。

判据在 `scripts/check_docs.py`；这里只把它接进测试链，并反向验证它真会红。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

#: 每份文档里「版本行」的样子（与 check_docs.VERSION_SOURCES 一一对应）。
DOCS = {
    "README.md": "当前版本 <b>{v}</b>",
    "README.en.md": "Current version <b>{v}</b>",
    "docs/README.detailed.md": "当前版本 **{v}**",
    "docs/README.en.md": "Current version **{v}**",
    "RELEASE_NOTES.md": "# v{v}",
}


def _load_check_docs():
    spec = importlib.util.spec_from_file_location("check_docs", ROOT / "scripts" / "check_docs.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


CHECK = _load_check_docs()


def _write_docs(root: Path, version: str) -> None:
    for relative, template in DOCS.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(template.format(v=version) + "\n", encoding="utf-8")


def test_version_sources_cover_both_languages():
    """中英四份 + 发布说明都要在闸内：只查中文会让英文首页悄悄漂。"""
    assert [relative for relative, _ in CHECK.VERSION_SOURCES] == list(DOCS)


def test_repository_docs_and_skills_are_clean():
    version = CHECK.read_version(ROOT)
    if ("-" in version or "+" in version) and not CHECK.latest_official_tag(ROOT):
        pytest.skip("本地没有正式 tag，判断不了 beta 期该写的版本号")
    assert CHECK.check_versions(ROOT) == []
    assert CHECK.check_skills(ROOT) == []


def test_matching_versions_pass(tmp_path):
    _write_docs(tmp_path, "9.9.9")
    assert CHECK.check_versions(tmp_path, "9.9.9") == []


def test_stale_version_is_flagged(tmp_path):
    _write_docs(tmp_path, "1.0.0")
    problems = CHECK.check_versions(tmp_path, "1.0.1")
    assert len(problems) == len(DOCS)
    assert any("README.en.md" in item for item in problems)


def test_beta_stops_at_latest_official_release(tmp_path, monkeypatch):
    _write_docs(tmp_path, "1.7.5")
    monkeypatch.setattr(CHECK, "latest_official_tag", lambda root: "1.7.5")
    assert CHECK.check_versions(tmp_path, "2.0.0-beta.1") == []


def test_skill_with_date_or_history_is_flagged(tmp_path):
    skill = tmp_path / ".agents" / "skills" / "demo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("2026-12-01 上次返工过\n", encoding="utf-8")
    assert len(CHECK.check_skills(tmp_path)) == 2      # 日期 + 历史各一条
    skill.write_text("只写现状与判据。\n", encoding="utf-8")
    assert CHECK.check_skills(tmp_path) == []
