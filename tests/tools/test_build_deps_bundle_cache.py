# SPDX-License-Identifier: AGPL-3.0-only
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "build_deps_bundle.py"


@pytest.fixture()
def mod(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("mc_build_deps_bundle", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "DIST", tmp_path)
    monkeypatch.setattr(module, "DEPS_CACHE", tmp_path / "_deps_cache")
    monkeypatch.setattr(module, "_log", lambda *a, **k: None)
    return module


def test_cache_reuses_same_version_even_if_asset_name_changed(mod, tmp_path, monkeypatch):
    """离线打包缓存按 key+版本复用：同版本只是上游改了文件名，也不重新下载。"""
    cache = mod.DEPS_CACHE
    cache.mkdir(parents=True)
    (cache / "OldName-v1.0.zip").write_bytes(b"PAYLOAD")
    (cache / "index.json").write_text(json.dumps({
        "XXMI": {"version": "1.0", "asset": "OldName-v1.0.zip"},
    }), encoding="utf-8")
    calls = []
    monkeypatch.setattr(mod.dependencies, "_http_get",
                        lambda *a, **k: calls.append(a))
    target = tmp_path / "new" / "NewName-v1.0.zip"
    assert mod._fetch("http://x", target, key="XXMI", version="1.0", edition="lite")
    assert calls == [], "同版本不该重新下载"
    assert target.read_bytes() == b"PAYLOAD"


def test_cache_downloads_only_when_version_changes(mod, tmp_path, monkeypatch):
    cache = mod.DEPS_CACHE
    cache.mkdir(parents=True)
    (cache / "OldName-v1.0.zip").write_bytes(b"OLD")
    (cache / "index.json").write_text(json.dumps({
        "XXMI": {"version": "1.0", "asset": "OldName-v1.0.zip"},
    }), encoding="utf-8")
    calls = []

    def fake_get(url, target, **kwargs):
        calls.append(url)
        Path(target).write_bytes(b"NEW")

    monkeypatch.setattr(mod.dependencies, "_http_get", fake_get)
    target = tmp_path / "out" / "NewName-v2.0.zip"
    assert mod._fetch("http://x", target, key="XXMI", version="2.0", edition="lite")
    assert calls == ["http://x"]
    assert target.read_bytes() == b"NEW"
    index = json.loads((cache / "index.json").read_text(encoding="utf-8"))
    assert index["XXMI"]["version"] == "2.0"


def test_build_refuses_to_overwrite_when_required_component_missing(mod, tmp_path, monkeypatch):
    out = tmp_path / "deps-bundle-lite.zip"
    out.write_bytes(b"OLD-BUNDLE")
    monkeypatch.setattr(mod, "collect", lambda *a, **k: {"XXMI": {}})
    rc = mod.build(out, download=True, sync_modtest=False, edition="lite")
    assert rc == 1
    assert out.read_bytes() == b"OLD-BUNDLE", "缺组件时不能覆盖旧离线包"
