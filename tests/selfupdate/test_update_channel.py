# SPDX-License-Identifier: AGPL-3.0-only
"""更新通道（2026-12-05 用户要求）：「设置加个项，更新正式版或预览版，预览版指向 prelatest」，
默认保持正式版。

钉住三件事：
  ① 默认与非法值都落到 stable（普通用户永远拿不到测试包）；
  ② preview 同时查最新预发布与 releases/latest，按版本号取更高者；stable 只走 releases/latest；
     preview 任一条查不到时回退另一条；
  ③ 缓存按通道区分 —— 切了通道不能再吃旧通道的 6 小时缓存。
"""
# 打桩迁移（卡 #41）：通道判断与两条查询路线在 usecases/appupdate/channel.py + check.py，
# upstream 在 appupdate/upstream.py。这里仍按老名字打桩：github.releases_latest /
# github.releases_list 由接口层按模块属性调用（patch 生效），selfupdate._fetch_json
# 由门面在组合根注入进上游端口（patch 也生效）。
from __future__ import annotations

from pathlib import Path

import pytest

from endfieldmodcontroller import github, selfupdate


class _Cfg:
    def __init__(self, runtime: Path, channel: str) -> None:
        self.runtime_path = runtime
        self.update_channel = channel


@pytest.fixture()
def fake_github(monkeypatch):
    calls = {"latest": 0, "list": 0}

    def latest(repo, **kwargs):
        calls["latest"] += 1
        return {"tag_name": "v1.7.3", "assets": []}

    def listing(repo, **kwargs):
        calls["list"] += 1
        return {"tag_name": "v1.7.4-beta.2", "prerelease": True, "assets": []}

    monkeypatch.setattr(github, "releases_latest", latest)
    monkeypatch.setattr(github, "releases_list", listing)
    monkeypatch.setattr(selfupdate, "_fetch_json", lambda *a, **k: {})
    return calls


def test_channel_defaults_to_stable() -> None:
    class Bare:
        pass

    assert selfupdate.channel_of(Bare()) == "stable"


@pytest.mark.parametrize("value", ["", "STABLE", "warn", "beta", None])
def test_channel_invalid_values_fall_back_to_stable(value) -> None:
    class Cfg:
        update_channel = value

    assert selfupdate.channel_of(Cfg()) == "stable"


def test_channel_preview_is_kept() -> None:
    class Cfg:
        update_channel = "Preview"

    assert selfupdate.channel_of(Cfg()) == "preview"


def test_stable_channel_uses_releases_latest(tmp_path: Path, fake_github) -> None:
    result = selfupdate.check_update(_Cfg(tmp_path, "stable"), use_cache=False)
    assert result["channel"] == "stable"
    assert result["latest"] == "1.7.3"
    assert fake_github == {"latest": 1, "list": 0}


def test_preview_channel_uses_release_list(tmp_path: Path, fake_github) -> None:
    result = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=False)
    assert result["channel"] == "preview"
    assert result["latest"] == "1.7.4-beta.2"
    assert fake_github["list"] == 1
    assert fake_github["latest"] == 1, "preview 必须同时查正式版 latest 再比较"


def test_preview_falls_back_when_no_prerelease(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(github, "releases_latest", lambda repo, **k: {"tag_name": "v1.7.3", "assets": []})
    monkeypatch.setattr(github, "releases_list", lambda repo, **k: (_ for _ in ()).throw(github.GitHubError("空")))
    monkeypatch.setattr(selfupdate, "_fetch_json", lambda *a, **k: {})
    result = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=False)
    assert result["latest"] == "1.7.3", "没有预发布时必须回退正式版，不能让预览通道永远查不到更新"


def test_preview_picks_newer_stable_over_older_prerelease(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(github, "releases_latest", lambda repo, **k: {"tag_name": "v1.7.5", "assets": []})
    monkeypatch.setattr(github, "releases_list",
                        lambda repo, **k: {"tag_name": "v1.7.4-beta.6", "prerelease": True, "assets": []})
    monkeypatch.setattr(selfupdate, "_fetch_json", lambda *a, **k: {})
    result = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=False)
    assert result["latest"] == "1.7.5"


def test_preview_picks_newer_prerelease_over_stable(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(github, "releases_latest", lambda repo, **k: {"tag_name": "v1.7.5", "assets": []})
    monkeypatch.setattr(github, "releases_list",
                        lambda repo, **k: {"tag_name": "v2.0.0-beta.1", "prerelease": True, "assets": []})
    monkeypatch.setattr(selfupdate, "_fetch_json", lambda *a, **k: {})
    result = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=False)
    assert result["latest"] == "2.0.0-beta.1"


def test_preview_falls_back_when_latest_fails(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(github, "releases_latest",
                        lambda repo, **k: (_ for _ in ()).throw(github.GitHubError("空")))
    monkeypatch.setattr(github, "releases_list",
                        lambda repo, **k: {"tag_name": "v1.7.4-beta.6", "prerelease": True, "assets": []})
    monkeypatch.setattr(selfupdate, "_fetch_json", lambda *a, **k: {})
    result = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=False)
    assert result["latest"] == "1.7.4-beta.6"


def test_beta_and_stable_builds_both_see_updates(tmp_path: Path, monkeypatch) -> None:
    from endfieldmodcontroller.usecases.appupdate import check as uc_check

    exe_asset = [{"name": "EndfieldModController.exe", "browser_download_url": "https://example.com/app.exe"}]
    monkeypatch.setattr(uc_check, "current_version", lambda: "1.7.4-beta.6")
    monkeypatch.setattr(github, "releases_latest", lambda repo, **k: {"tag_name": "v1.7.5", "assets": exe_asset})
    monkeypatch.setattr(github, "releases_list",
                        lambda repo, **k: {"tag_name": "v1.7.6-beta.1", "prerelease": True, "assets": exe_asset})
    monkeypatch.setattr(selfupdate, "_fetch_json", lambda *a, **k: {})

    stable = selfupdate.check_update(_Cfg(tmp_path, "stable"), use_cache=False)
    assert stable["latest"] == "1.7.5" and stable["update_available"] is True
    # 正式版只跟 latest，不会被 beta 抢走
    assert stable["channel"] == "stable"

    preview = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=False)
    assert preview["latest"] == "1.7.6-beta.1" and preview["update_available"] is True

    # 没有任何匹配资产（assets 为空）时不得误报有可下载更新
    monkeypatch.setattr(github, "releases_latest", lambda repo, **k: {"tag_name": "v1.7.5", "assets": []})
    empty = selfupdate.check_update(_Cfg(tmp_path, "stable"), use_cache=False)
    assert empty["update_available"] is False


def test_cache_is_per_channel(tmp_path: Path, fake_github) -> None:
    selfupdate.check_update(_Cfg(tmp_path, "stable"), use_cache=False)   # 写一份 stable 缓存
    # 切到 preview 后**不能**复用 stable 的缓存（否则查不到 beta）
    result = selfupdate.check_update(_Cfg(tmp_path, "preview"), use_cache=True)
    assert result["channel"] == "preview"
    assert result["latest"] == "1.7.4-beta.2"
    assert fake_github["list"] == 1
