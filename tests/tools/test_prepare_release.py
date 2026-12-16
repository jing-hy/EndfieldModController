# SPDX-License-Identifier: AGPL-3.0-only
"""备附件脚本（prepare_release.py）的行为测试：支持正式版与 beta 预发布两种形态。"""
from __future__ import annotations

import importlib.util
import json
import pathlib
from types import SimpleNamespace

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "prepare_release.py"


@pytest.fixture()
def module():
    spec = importlib.util.spec_from_file_location("prepare_release", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)          # type: ignore[union-attr]
    return loaded


def _setup_dist(tmp_path: pathlib.Path, version: str, embedded_full: str, embedded_lite: str | None = None):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "EndfieldModController.exe").write_bytes(b"full")
    (dist / f"EndfieldModController-{version}.exe").write_bytes(b"full-v")
    (dist / "build-info.json").write_text(
        json.dumps({"version": embedded_full, "edition": "full"}), encoding="utf-8"
    )
    (dist / "assets-bundle.zip").write_bytes(b"bundle")
    if embedded_lite is not None:
        (dist / "EndfieldModController-Lite.exe").write_bytes(b"lite")
        (dist / f"EndfieldModController-Lite-{version}.exe").write_bytes(b"lite-v")
        (dist / "build-info-lite.json").write_text(
            json.dumps({"version": embedded_lite, "edition": "lite"}), encoding="utf-8"
        )
        (dist / "assets-bundle-lite.zip").write_bytes(b"lite-bundle")
    return dist


def test_beta_release_passes_gate_and_emits_prerelease_commands(module, tmp_path, monkeypatch, capsys):
    dist = _setup_dist(tmp_path, "2.0.0-beta.81", "2.0.0-beta.81", "2.0.0-beta.81")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "DIST", dist)
    monkeypatch.setattr(module, "read_version", lambda: "2.0.0-beta.81")
    monkeypatch.setattr(module, "report_version_rule", lambda: None)
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    monkeypatch.setattr(module.sys, "argv", ["prepare_release.py"])

    rc = module.main()
    out = capsys.readouterr().out
    assert rc == 0
    assert len(calls) == 2
    assert any("--edition" in cmd and "lite" in cmd for cmd in calls)
    assert "gh release create v2.0.0-beta.81 --draft --prerelease" in out
    assert "gh release edit v2.0.0-beta.81 --draft=false --prerelease" in out
    assert "--latest" not in out


def test_formal_release_omits_prerelease_and_beta(module, tmp_path, monkeypatch, capsys):
    dist = _setup_dist(tmp_path, "2.0.0", "2.0.0")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "DIST", dist)
    monkeypatch.setattr(module, "read_version", lambda: "2.0.0")
    monkeypatch.setattr(module, "report_version_rule", lambda: None)
    monkeypatch.setattr(module.subprocess, "run", lambda cmd, **kwargs: SimpleNamespace(returncode=0))
    monkeypatch.setattr(module.sys, "argv", ["prepare_release.py"])

    rc = module.main()
    out = capsys.readouterr().out
    assert rc == 0
    cmd_lines = [line for line in out.splitlines() if "gh release " in line]
    assert len(cmd_lines) == 2
    assert any("gh release create v2.0.0 --draft --repo" in line for line in cmd_lines)
    assert any("gh release edit v2.0.0 --draft=false --repo" in line for line in cmd_lines)
    assert all("--prerelease" not in line and "-beta" not in line for line in cmd_lines)


def test_formal_release_blocks_beta_embedded_exe(module, tmp_path, monkeypatch):
    dist = _setup_dist(tmp_path, "2.0.0", "2.0.0-beta.81")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "DIST", dist)
    monkeypatch.setattr(module, "read_version", lambda: "2.0.0")
    monkeypatch.setattr(module, "report_version_rule", lambda: None)
    monkeypatch.setattr(module.sys, "argv", ["prepare_release.py"])

    assert module.main() == 1


def test_beta_release_blocks_mismatched_embedded_exe(module, tmp_path, monkeypatch):
    dist = _setup_dist(tmp_path, "2.0.0-beta.81", "2.0.0-beta.80")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module, "DIST", dist)
    monkeypatch.setattr(module, "read_version", lambda: "2.0.0-beta.81")
    monkeypatch.setattr(module, "report_version_rule", lambda: None)
    monkeypatch.setattr(module.sys, "argv", ["prepare_release.py"])

    assert module.main() == 1
