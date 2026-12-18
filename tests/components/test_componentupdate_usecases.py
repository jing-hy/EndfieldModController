# SPDX-License-Identifier: AGPL-3.0-only
r"""组件更新的**用例层行为**回归（2026-12-12，卡 #42）。

这里只测"这次要不要动、动了报什么"这类判断 —— 端口全部是
`tests/support/fakes.py` 从 Protocol 生成的假端口，**不联网、不碰真实游戏目录与 runtime**。

钉住的三件真事故：

1. **「没装」不是「已是最新」**：原来只判 `update_available`，本机根本没装乳摇时
   反被判成"已是最新"，而用户看到的是"未找到工具目录"；
2. **一键更新里四态判断搬到领域层**（原写在 `api/mixins/deps.py`）：未安装 / 可更新 /
   跳过（开关关着）/ 已是最新 —— 现在能单测，不再只能靠点界面；
3. **单项失败不拖垮整体**：ReShade 首页 500 那次整份报告都空掉，用户看到"点了没反应"。
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from support.fakes import fake_componentupdate_ports
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.usecases.componentupdate import batch as uc_batch
from endfieldmodcontroller.usecases.componentupdate import check as uc_check
from endfieldmodcontroller.usecases.componentupdate import models as uc_models
from endfieldmodcontroller.usecases.componentupdate import versions as uc_versions


@pytest.fixture()
def config(tmp_path: Path) -> AppConfig:
    """数据根 / 库 / 各组件目录全在 tmp 下（不碰真实环境）。"""
    for name in ("runtime", "library", "runtime/dlss5", "runtime/sbm", "runtime/poser"):
        (tmp_path / name).mkdir(parents=True, exist_ok=True)
    return AppConfig(
        runtime_dir=str(tmp_path / "runtime"),
        library_dir=str(tmp_path / "library"),
        dlss5_dir=str(tmp_path / "runtime" / "dlss5"),
        secondary_motion_dir=str(tmp_path / "runtime" / "sbm"),
        poser_dir=str(tmp_path / "runtime" / "poser"),
    )


# ───────────────────── ① 四态判定（唯一一份判据） ─────────────────────


def test_not_installed_is_not_reported_as_latest():
    """★ 本地没有版本 ⇒ **待安装**（不是"已是最新"：真实事故就是错在这里）。"""
    intent = uc_models.decide("", "3.1.2", available=False, key="secondary_motion")

    assert intent.action == "install"
    assert intent.status == uc_models.STATUS_INSTALL
    assert "3.1.2" in intent.message
    assert intent.needs_work is True


def test_newer_upstream_is_an_update():
    intent = uc_models.decide("2.3.5", "3.1.2", available=True, key="secondary_motion")

    assert intent.action == "update"
    assert intent.status == uc_models.STATUS_UPDATE
    assert intent.message == "2.3.5 → 3.1.2"


def test_already_latest_does_nothing():
    intent = uc_models.decide("3.1.2", "3.1.2", available=False, key="poser")

    assert intent.action == "latest"
    assert intent.status == uc_models.STATUS_LATEST
    assert intent.needs_work is False


def test_disabled_switch_means_skip_even_if_outdated():
    """开关关着 ⇒ **跳过**（用户亲手关掉的组件，一键更新不许偷偷装回来）。"""
    intent = uc_models.decide("0.5.1", "0.5.18", available=True,
                              enabled=False, key="poser")

    assert intent.action == "skip"
    assert intent.status == uc_models.STATUS_SKIP


# ───────────────────── ② 一键更新：dry_run 一个字节都不下 ─────────────────────


def test_dry_run_reports_status_without_calling_installers(config: AppConfig):
    """dry_run 只报状态：乳摇、Poser 与 EFF 的安装器**一次都不许被调用**。"""
    report = {
        "secondary_motion": {"current": "", "latest": "3.1.2", "download_url": "http://x/sbm.zip"},
        "poser": {"current": "0.5.1", "latest": "0.5.18", "update_available": True},
        "eff": {"current": "2.0.33", "latest": "2.0.34", "update_available": True},
    }
    ports = fake_componentupdate_ports()

    rows = uc_batch.run_component_updates(ports, config, report, dry_run=True)

    assert [(row["key"], row["status"]) for row in rows] == [
        ("secondary_motion", uc_models.STATUS_INSTALL),
        ("poser", uc_models.STATUS_UPDATE),
        ("eff", uc_models.STATUS_UPDATE),
    ]
    assert not ports.recorder.called("installers", "import_secondary_motion"), (
        "dry_run 里不许真的下载/安装")
    assert not ports.recorder.called("installers", "ensure_poser_pack")
    assert not ports.recorder.called("installers", "ensure_eff_pack")


# ───────────────────── ③ 一键更新：真跑时按四态动手 ─────────────────────


def test_install_calls_the_installer_and_reports_installed(config: AppConfig):
    """没装 ⇒ 真跑时调乳摇自己的 import_pack，并把状态报成「已安装」。"""
    report = {
        "secondary_motion": {"current": "", "latest": "3.1.2",
                             "download_url": "http://x/sbm.zip"},
        "poser": {"current": "0.5.18", "latest": "0.5.18"},
    }
    ports = fake_componentupdate_ports(
        files={"temporary": lambda prefix: tempfile.TemporaryDirectory(prefix=prefix)},
        sources={"download_file": lambda url, dest, log=None, timeout=300,
                 expected_sha256="": Path(dest)},
        installers={"import_secondary_motion": lambda cfg, archive, log=None: {"ok": True,
                                                                              "version": "v3.1.2"}},
    )

    rows = uc_batch.run_component_updates(ports, config, report, dry_run=False)

    by_key = {row["key"]: row for row in rows}
    assert by_key["secondary_motion"]["status"] == uc_models.STATUS_DONE_INSTALL
    assert by_key["poser"]["status"] == uc_models.STATUS_LATEST
    calls = ports.calls[("installers", "import_secondary_motion")]
    assert calls, "没装就该调乳摇自己的 import_pack"
    assert str(calls[0]["args"][1]).endswith("SecondaryMotion.zip")


def test_versioned_sbm_asset_keeps_its_filename_for_version_detection(config: AppConfig):
    """上游资产名带 v3.2.1 时要保留 —— 包内版本号只从文件名抠，丢了就永远判成未安装。"""
    report = {
        "secondary_motion": {
            "current": "", "latest": "3.2.1",
            "download_url": "https://github.com/x/y/releases/download/tag/ShakingBreastManager-v3.2.1-ZH-win-x64.zip",
        },
        "poser": {"current": "0.5.116", "latest": "0.5.116"},
    }
    ports = fake_componentupdate_ports(
        files={"temporary": lambda prefix: tempfile.TemporaryDirectory(prefix=prefix)},
        sources={"download_file": lambda url, dest, log=None, timeout=300,
                 expected_sha256="": Path(dest)},
        installers={"import_secondary_motion": lambda cfg, archive, log=None: {"ok": True}},
    )
    uc_batch.run_component_updates(ports, config, report, dry_run=False)
    archive = ports.calls[("installers", "import_secondary_motion")][0]["args"][1]
    assert Path(archive).name == "ShakingBreastManager-v3.2.1-ZH-win-x64.zip"


def test_sbm_latest_version_is_parsed_from_asset_name(config: AppConfig):
    """乳摇版本号从资产名 `ShakingBreastManager-v3.2.1-ZH-win-x64.zip` 正确解析（旧正则把 \\d 写成了 d）。"""
    ports = fake_componentupdate_ports(
        environment={"is_lite": lambda: True},
        upstream={
            "sbm_release_candidates": lambda log=None: [{
                "tag_name": "Endfield-1.6-available",
                "assets": [{"name": "ShakingBreastManager-v3.2.1-ZH-win-x64.zip",
                            "browser_download_url": "http://x/sbm.zip", "size": 1}],
            }],
            "poser_release": lambda: {"tag_name": "v0.5.116", "assets": []},
            "rabbitfx_upstream": lambda log=None: {},
            "builtin_specs": lambda: [],
            "builtin_latest": lambda repo, pattern: ("http://x", "v1", "x.zip", ""),
        },
        versions={"sbm_local_version": lambda cfg: "3.2.1",
                  "file_version": lambda path: ""},
    )
    report = uc_check.check_updates(ports, config)
    row = report["secondary_motion"]
    assert row["latest"] == "3.2.1"
    assert row["current"] == "3.2.1"
    assert row["update_available"] is False


def test_poser_switch_off_skips_the_pack(config: AppConfig):
    """Poser 开关关着 ⇒ 跳过，且**不去下载安装包**。"""
    config.poser_injection = False
    report = {
        "secondary_motion": {"current": "3.1.2", "latest": "3.1.2"},
        "poser": {"current": "", "latest": "0.5.18"},
    }
    ports = fake_componentupdate_ports()

    rows = uc_batch.run_component_updates(ports, config, report, dry_run=False)

    by_key = {row["key"]: row for row in rows}
    assert by_key["poser"]["status"] == uc_models.STATUS_SKIP
    assert not ports.recorder.called("installers", "ensure_poser_pack")


# ───────────────────── ④ 检查更新：每题一段、单项失败不拖垮整体 ─────────────────────


def test_one_failing_section_does_not_empty_the_report(config: AppConfig):
    """★ 乳摇那一段炸了，ReShade / 内置段照常给结果，只在 errors 里记一条。"""
    def boom(log=None):
        raise OSError("GitHub 403 额度用尽")

    ports = fake_componentupdate_ports(
        environment={"is_lite": lambda: False},
        upstream={
            "reshade_latest_version": lambda log=None: "6.8.0",
            "sbm_release_candidates": boom,
            "poser_release": lambda: {"tag_name": "v0.5.18", "assets": []},
            "rabbitfx_upstream": lambda log=None: {},
            "builtin_specs": lambda: [("XXMI", "a/b", "Portable", "XXMI")],
            "builtin_latest": lambda repo, pattern: ("http://x", "v2.5.0", "x.zip", ""),
        },
        versions={"builtin_local_version": lambda cfg, key: "v2.4.7",
                  "file_version": lambda path: "6.8.0.2155"},
    )

    report = uc_check.check_updates(ports, config)

    assert report["reshade"]["latest"] == "6.8.0"
    assert report["builtin"]["XXMI"]["update_available"] is True
    assert any("乳摇" in str(item) for item in report["errors"]), report["errors"]


def test_lite_skips_the_whole_reshade_chain(config: AppConfig):
    """Lite 不含 ReShade ⇒ 那些组件**不存在**（不列出来），乳摇等两版都有的照常列。"""
    ports = fake_componentupdate_ports(
        environment={"is_lite": lambda: True},
        versions={"sbm_local_version": lambda cfg: "3.1.2"},
    )

    versions = uc_versions.component_versions(ports, config)

    for key in ("reshade", "dlss5_addon", "enhancer", "feed", "shaders", "nvngx"):
        assert key not in versions, f"Lite 下不该出现 {key}"
    assert versions["secondary_motion"]["version"] == "3.1.2"
