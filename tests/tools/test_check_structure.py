# SPDX-License-Identifier: AGPL-3.0-only
"""Release 前置结构树检查脚本（scripts/check_structure.py）的单元测试。"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_structure.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_structure", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_structure_missing_dir(tmp_path: Path) -> None:
    mod = _load()
    ok, lines = mod.check_structure(
        modules_dir=tmp_path / "nope",
        backend_dir=tmp_path / "pkg",
    )
    assert not ok
    assert "缺少结构树目录" in lines[0]


def test_check_structure_detects_missing_and_dangling(tmp_path: Path, monkeypatch) -> None:
    mod = _load()
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "a.py").write_text("", encoding="utf-8")
    (pkg / "b.py").write_text("", encoding="utf-8")
    (pkg / "__init__.py").write_text("", encoding="utf-8")

    modules = tmp_path / "modules"
    modules.mkdir()
    (modules / "a.md").write_text(
        '---\nsource:\n  - path: "pkg/a.py"\n  - path: "pkg/deleted.py"\n---\n',
        encoding="utf-8",
    )

    monkeypatch.setattr(mod, "ROOT", tmp_path)
    ok, lines = mod.check_structure(modules_dir=modules, backend_dir=pkg)
    text = "\n".join(lines)
    assert not ok
    assert "pkg/b.py" in text
    assert "pkg/deleted.py" in text


def test_check_structure_passes_when_synced(tmp_path: Path, monkeypatch) -> None:
    mod = _load()
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "a.py").write_text("", encoding="utf-8")
    modules = tmp_path / "modules"
    modules.mkdir()
    (modules / "a.md").write_text(
        '---\nsource:\n  - path: "pkg/a.py"\n---\n',
        encoding="utf-8",
    )

    monkeypatch.setattr(mod, "ROOT", tmp_path)
    ok, _lines = mod.check_structure(modules_dir=modules, backend_dir=pkg)
    assert ok
