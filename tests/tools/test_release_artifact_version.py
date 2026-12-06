# SPDX-License-Identifier: AGPL-3.0-only
"""发版上传：**附件必须真的是本次版本**（2026-12-05 实测事故）。

现场：`v1.7.4-beta.3` 那个 Release 挂着的 `EndfieldModController-Lite.exe`，sha256 与
`dist/build-info-lite.json` 里记的 **v1.7.3** 那份一模一样 —— 也就是说 Lite 根本没重打，
是上一版产物被当成 beta.3 的附件传了上去。用户手上装的正是 Lite ⇒ 他拿到的是旧程序。

现在 `collect_assets()` 按 `build-info*.json` 核对版本：
* 完整版不一致 ⇒ 进 `missing`（调用方因此中止）；
* 轻量版不一致 ⇒ **不上传**（连它的 assets 包一起不带），只给一条如实提示。
"""
from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "upload_release_assets.py"


@pytest.fixture()
def module():
    spec = importlib.util.spec_from_file_location("upload_release_assets", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)          # type: ignore[union-attr]
    return loaded


def _dist(tmp_path: pathlib.Path, full_version: str, lite_version: str, *, lite: bool = True):
    (tmp_path / "EndfieldModController.exe").write_bytes(b"full")
    (tmp_path / "assets-bundle.zip").write_bytes(b"bundle")
    (tmp_path / "build-info.json").write_text(
        json.dumps({"version": full_version}), encoding="utf-8")
    if lite:
        (tmp_path / "EndfieldModController-Lite.exe").write_bytes(b"lite")
        (tmp_path / "assets-bundle-lite.zip").write_bytes(b"litebundle")
        (tmp_path / "build-info-lite.json").write_text(
            json.dumps({"version": lite_version}), encoding="utf-8")
    return tmp_path


def test_stale_lite_is_not_uploaded(module, tmp_path):
    """★ Lite 的 build-info 版本对不上 ⇒ 不传它，也不带它的资产包。"""
    dist = _dist(tmp_path, "1.7.4-beta.4", "1.7.3")

    assets, missing, notes = module.collect_assets(dist, "1.7.4-beta.4")

    names = {p.name for p in assets}
    assert "EndfieldModController.exe" in names
    assert "EndfieldModController-Lite.exe" not in names
    assert "assets-bundle-lite.zip" not in names, "旧 Lite 的资产包也不该跟着上"
    assert not missing, missing
    assert any("旧产物" in note for note in notes), notes


def test_fresh_lite_is_uploaded(module, tmp_path):
    dist = _dist(tmp_path, "1.7.4-beta.4", "1.7.4-beta.4")

    assets, missing, notes = module.collect_assets(dist, "1.7.4-beta.4")

    names = {p.name for p in assets}
    assert {"EndfieldModController.exe", "EndfieldModController-Lite.exe",
            "assets-bundle-lite.zip"} <= names
    assert not missing


def test_stale_full_aborts(module, tmp_path):
    """完整版的记录对不上 ⇒ 必须中止（发出去的会是一份号都不对的程序）。"""
    dist = _dist(tmp_path, "1.7.3", "1.7.4-beta.4")

    _assets, missing, _notes = module.collect_assets(dist, "1.7.4-beta.4")

    assert any("EndfieldModController.exe" in item for item in missing), missing
