# SPDX-License-Identifier: AGPL-3.0-only
"""程序自更新的**用例层行为**（2026-12-12，卡 #41）。

为什么写这几条：拆包前这些判断全挤在 833 行的 selfupdate.py 里，只能靠"真联网检查一次 /
真下载一个包"看结果。分层之后判断是纯函数、顺序只经端口，于是能直接钉住
**"点了这个按钮会发生什么"**：

* 缓存**按通道隔离**（切到预览版不能吃稳定版的 6 小时旧缓存）；
* 首屏窥视**绝不联网**（缓存缺失/过期只报 stale，不在这里拉 GitHub）；
* 载荷**过期判据**（大小与 latest 对不上就判 stale，别把旧包当新版装上）；
* **装过却没生效**不再提示（否则用户点多少次都是"还是旧版"）；
* 脚本模板**纯 ASCII 且无 BOM**（WSH 按 ANSI 读 .vbs，带 BOM 直接报 800A0408）。

全部离线：端口都是假的（tests/support/fakes.py 从 Protocol 生成），
不联网、不碰真实 runtime / 真实游戏目录。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from endfieldmodcontroller.usecases.appupdate import check as uc_check
from endfieldmodcontroller.usecases.appupdate import choose as uc_choose
from endfieldmodcontroller.usecases.appupdate import peek as uc_peek
from endfieldmodcontroller.usecases.appupdate import pending as uc_pending
from support.fakes import fake_appupdate_ports


@pytest.fixture()
def config(tmp_path):
    return SimpleNamespace(runtime_path=str(tmp_path / "runtime"), update_channel="stable")


def test_cache_is_isolated_per_channel(config):
    """★ 切到预览版不能复用稳定版缓存（否则"切了通道却查不到 beta"）。"""
    stable_cache = {"channel": "stable", "latest": "1.7.3", "checked_at": 9_999_999_999}
    ports = fake_appupdate_ports(
        files={"read_cache": lambda cfg: dict(stable_cache)},
        upstream={"list_releases": lambda slug: {"tag_name": "v1.7.4-beta.2", "assets": []}},
        observe={"is_lite": lambda: False},
    )
    config.update_channel = "preview"
    result = uc_check.check_update(ports, config, use_cache=True)
    assert result["channel"] == "preview"
    assert result["latest"] == "1.7.4-beta.2", "吃了稳定版缓存就不会去查预发布"
    assert ports.recorder.called("upstream", "list_releases")


def test_fresh_cache_is_reused_without_network(config):
    """缓存新鲜且同通道 => 复用结论，一次网络都不打（省额度、离线安静）。"""
    ports = fake_appupdate_ports(
        files={"read_cache": lambda cfg: {
            "channel": "stable", "latest": "9.9.9",
            "checked_at": 9_999_999_999, "update_available": False,
            "download_url": "https://example.com/EndfieldModController.exe",
        }},
    )
    result = uc_check.check_update(ports, config, use_cache=True)
    assert result["cached"] is True
    assert result["latest"] == "9.9.9"
    # 缓存里的 update_available 一律按**当前版本**重算
    assert result["update_available"] is True
    assert not ports.recorder.called("upstream", "latest_release")


def test_peek_never_touches_network(config):
    """★ 首屏窥视只读磁盘：缓存缺失只报 stale，绝不拉 GitHub（弱网时那会冻住界面）。"""
    ports = fake_appupdate_ports(files={"read_cache": lambda cfg: {}})
    data = uc_peek.peek_cache(ports, config)
    assert data["stale"] is True
    assert data["latest"] == ""
    assert data["update_available"] is False
    assert not ports.recorder.called("upstream", "latest_release")
    assert not ports.recorder.called("upstream", "list_releases")


def test_stale_payload_by_size(config):
    """★ 大小与 latest 对不上 => 判过期（别把更早下载的旧包装成新版）。"""
    ports = fake_appupdate_ports(
        files={"read_cache": lambda cfg: {"latest": "0.6.1", "asset_size": 123456},
               "stat_size": lambda path: 4096},
    )
    reason = uc_pending.payload_stale_reason(ports, config, "x/EndfieldModController.exe")
    assert "更早版本留下的旧包" in reason
    assert uc_pending.payload_stale_reason(ports, config, "x/y") != ""


def test_installed_but_ineffective_stops_prompting(config, tmp_path):
    """★ 同一份载荷装过一次、版本号却没变 => 判"装了没生效"、不再重复提示。"""
    identity = {"size": 100, "mtime": 200}
    ports = fake_appupdate_ports(
        files={
            "read_cache": lambda cfg: {"latest": "9.9.9", "asset_size": 100},
            "is_file": lambda path: True,
            "update_dir": lambda cfg: tmp_path / "runtime" / "_update",
            "stat_size": lambda path: identity["size"],
            "mtime": lambda path: identity["mtime"],
            "read_applied": lambda cfg: {"tag": "9.9.9", **identity},
        },
        observe={"is_lite": lambda: False},
    )
    result = uc_pending.pending_payload(ports, config)
    assert result["pending"] is False
    assert result.get("ineffective") is True
    assert "beta" in str(result.get("reason") or "")


def test_pick_asset_never_crosses_edition():
    """两版附件并存时各认自己的包；只有另一版附件就**绝不回退**。"""
    release = {"assets": [
        {"name": "EndfieldModController.exe", "browser_download_url": "u1"},
        {"name": "EndfieldModController-Lite.exe", "browser_download_url": "u2"},
    ]}
    lite = fake_appupdate_ports(observe={"is_lite": lambda: True},
                                upstream={"asset_sort_key": lambda asset: (0,)})
    full = fake_appupdate_ports(observe={"is_lite": lambda: False},
                                upstream={"asset_sort_key": lambda asset: (0,)})
    assert uc_choose.pick_asset(lite, release)["name"] == "EndfieldModController-Lite.exe"
    assert uc_choose.pick_asset(full, release)["name"] == "EndfieldModController.exe"
    assert uc_choose.pick_asset(lite, {"assets": [
        {"name": "EndfieldModController.exe", "browser_download_url": "u1"}]}) is None


def test_vbs_template_is_ascii_and_bom_free():
    """模板必须纯 ASCII（注释也不行）且不带 BOM —— 否则自更新替换必然失败。"""
    from endfieldmodcontroller.appupdate import script as iface_script

    data = iface_script.VBS_TEMPLATE.encode("ascii")
    assert not iface_script.VBS_TEMPLATE.startswith("\ufeff")
    for needle in (b"procs.Count >= 2", b"For i = 1 To 120"):
        assert needle in data


def test_download_rejects_tiny_payload(config):
    """下载回来的东西异常小 => 直接放弃（半截文件比没有更坏）。"""
    from endfieldmodcontroller.usecases.appupdate import download as uc_download

    ports = fake_appupdate_ports(
        files={"update_dir": lambda cfg: "/tmp/_update", "mkdir": lambda path: None,
               "url_basename": lambda url: "EndfieldModController.exe",
               "stat_size": lambda path: 10,
               "unlink": lambda path: None},
        download={"fetch": lambda *a, **k: SimpleNamespace(ok=True, message="", line="直连")},
        payload={"sha256": lambda path: "a" * 64},
    )
    result = uc_download.download_update(ports, config, url="https://x/y/EndfieldModController.exe")
    assert result["ok"] is False
    assert "异常小" in result["message"]