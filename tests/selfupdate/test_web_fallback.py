# SPDX-License-Identifier: AGPL-3.0-only
"""「API 不通 / 额度用尽 → 自动走网页路线」的回归测试（2026-09-30）。

背景：用户指出「**github额度不影响，会自动路由**」—— 本程序查组件 release 早就
"网页优先 + 镜像回退"（`github.releases_latest` → `_release_via_web`），但有**三处漏了**：
① 公告/预警 `alerts.fetch_document`、② 自更新检查 `selfupdate.check_update`、
③ `github.releases_list`（Endfield Poser 只能靠它拿预发布版）。
这里逐条钉住"API 挂了也要能拿到"。
"""
# 打桩迁移（卡 #41）：自更新检查已搬到 usecases/appupdate/，但对外的 patch 点没变 ——
# github.releases_latest 由接口层按模块属性转调，selfupdate._fetch_json 由门面注入上游端口，
# 两个桩都还能命中，所以断言保持原样。
from __future__ import annotations
import pytest

import json
import tempfile
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import alerts, github, selfupdate
from endfieldmodcontroller.config import AppConfig

ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><link href="https://github.com/o/r/releases/tag/v0.4.92"/></entry>
</feed>
"""
ASSETS = ('<a href="/o/r/releases/download/v0.4.92/Endfield-Poser-v0.4.92-win64.zip">x</a>')


class _Env_WebFallbackTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-fallback-")
        self.root = Path(self.tmp.name)
        self.config = AppConfig(
            library_dir=str(self.root / "library"),
            runtime_dir=str(self.root / "runtime"),
            builtin_runtime_dir=str(self.root / "runtime" / "builtin"),
        )
        self.config._config_path = str(self.root / "config.json")

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()


@pytest.fixture()
def env_web_fallback():
    env = _Env_WebFallbackTests()
    yield env
    env._teardown()


def test_alerts_falls_back_to_raw_web(env_web_fallback) -> None:
    document = {"schema": 1, "alerts": [{"id": "from-web", "level": "critical"}]}

    def fake_fetch(url, headers=None, timeout=None):
        assert ("/raw/main/alerts.json" in url)
        return url, json.dumps(document).encode("utf-8")

    with mock.patch("endfieldmodcontroller.github.api_get",
                    side_effect=RuntimeError("API 额度用尽")), \
            mock.patch("endfieldmodcontroller.fastnet.fetch", side_effect=fake_fetch):
        got = alerts.fetch_document()
    assert ([a["id"] for a in alerts.normalize(got)] == ["from-web"])


def test_alerts_reports_both_routes_when_both_fail(env_web_fallback) -> None:
    with mock.patch("endfieldmodcontroller.github.api_get",
                    side_effect=RuntimeError("API 额度用尽")), \
            mock.patch("endfieldmodcontroller.fastnet.fetch",
                       side_effect=RuntimeError("网页也不通")):
        with pytest.raises(RuntimeError) as ctx:
            alerts.fetch_document()
    message = str(ctx.value)
    assert ("API 路线" in message)
    assert ("网页路线" in message)


def test_releases_list_falls_back_to_atom(env_web_fallback) -> None:
    def fake_fetch(url, headers=None, timeout=None):
        if url.endswith("releases.atom"):
            return url, ATOM.encode("utf-8")
        return url, ASSETS.encode("utf-8")

    with mock.patch.object(github, "api_get", side_effect=RuntimeError("API 额度用尽")), \
            mock.patch("endfieldmodcontroller.fastnet.fetch", side_effect=fake_fetch):
        release = github.releases_list("o/r", include_prerelease=True)
    assert (release["tag_name"] == "v0.4.92")
    assert ([a["name"] for a in release["assets"]] == ["Endfield-Poser-v0.4.92-win64.zip"])
    assert (release["assets"][0]["browser_download_url"] == "https://github.com/o/r/releases/download/v0.4.92/"
                                 "Endfield-Poser-v0.4.92-win64.zip")


def test_releases_list_raises_when_web_has_nothing(env_web_fallback) -> None:
    with mock.patch.object(github, "api_get", side_effect=RuntimeError("API 额度用尽")), \
            mock.patch("endfieldmodcontroller.fastnet.fetch",
                       side_effect=RuntimeError("网页也不通")):
        with pytest.raises(RuntimeError):
            github.releases_list("o/r")


def test_releases_list_prerelease_only_filters_and_picks_highest_version(monkeypatch) -> None:
    items = [
        {"tag_name": "v1.7.5", "prerelease": False, "draft": False, "assets": []},
        {"tag_name": "v1.7.4-beta.3", "prerelease": True, "draft": False, "assets": []},
        {"tag_name": "v1.7.4-beta.6", "prerelease": True, "draft": False, "assets": []},
        {"tag_name": "v1.7.4-beta.9", "prerelease": True, "draft": True, "assets": []},
    ]
    monkeypatch.setattr(github, "api_get", lambda url, **kwargs: items)
    release = github.releases_list("o/r", prerelease_only=True)
    assert release["tag_name"] == "v1.7.4-beta.6"


def test_selfupdate_check_uses_web_release(env_web_fallback) -> None:
    web_release = {
        "tag_name": "v9.9.9", "name": "v9.9.9", "source": "web",
        "assets": [{
            "name": "EndfieldModController.exe", "size": 0, "digest": "",
            "browser_download_url": "https://github.com/o/r/releases/download/v9.9.9/EndfieldModController.exe",
        }],
    }
    with mock.patch("endfieldmodcontroller.github.releases_latest", return_value=web_release), \
            mock.patch.object(selfupdate, "_fetch_json",
                              side_effect=RuntimeError("API 额度用尽")):
        result = selfupdate.check_update(env_web_fallback.config, use_cache=False)
    assert (result["latest"] == "9.9.9")
    assert (result["update_available"])          # 本机版本必然低于 9.9.9
    assert (result["download_url"].endswith("EndfieldModController.exe"))
    assert (not result.get("error"))


def test_selfupdate_reports_error_when_both_fail(env_web_fallback) -> None:
    with mock.patch("endfieldmodcontroller.github.releases_latest",
                    side_effect=RuntimeError("网页不通")), \
            mock.patch.object(selfupdate, "_fetch_json",
                              side_effect=RuntimeError("API 额度用尽")):
        result = selfupdate.check_update(env_web_fallback.config, use_cache=False)
    assert ("error" in result)
    assert (not result["update_available"])
