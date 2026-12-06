# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 组件的**用例层行为**（2026-12-06，卡 #44）。

为什么写这几条：拆包前这些判断藏在 730 行的安装器里，只能靠"跑一遍真下载"看结果；
分层之后判断是纯函数、顺序只经端口，所以能直接钉住**"点了这个按钮会发生什么"**：

* 缺文件 ⇒ 依赖页说"缺 N 个"、且 needed 为真（否则一键更新不会去补）；
* 可选运行库缺失 ⇒ **不算需要补**（否则每次启动都白下 ~110 MB）；
* Lite ⇒ 依赖页不列、可下载清单为空（别把用户引去下 ReShade）；
* 已是最新 ⇒ **不下载**（判据等价于"没白下"）；
* 一个组件失败 ⇒ 其余照跑，失败项重试后如实报失败。

全部离线：端口是假的（tests/support/fakes.py），不碰真实 runtime / 不联网。
"""
from __future__ import annotations

import pytest

from endfieldmodcontroller import dependencies
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.usecases.dlss5 import batch as uc_batch
from endfieldmodcontroller.usecases.dlss5 import catalog as uc_catalog
from endfieldmodcontroller.usecases.dlss5 import install as uc_install
from endfieldmodcontroller.usecases.dlss5 import plan as uc_plan
from endfieldmodcontroller.usecases.dlss5 import state as uc_state
from support.fakes import fake_dlss5_ports


@pytest.fixture()
def config(tmp_path):
    cfg = AppConfig()
    cfg.dlss5_dir = str(tmp_path / "dlss5")
    return cfg


def test_component_state_reports_missing_files(config):
    """缺文件 ⇒ present 假、needed 真、状态写清缺几个（一键更新据此去补）。"""
    ports = fake_dlss5_ports(
        files={"is_file": lambda path: False, "read_marker": lambda cfg: {}},
        environment={"is_lite": lambda: False},
    )
    state = uc_state.component_state(ports, config, uc_catalog.BY_KEY["reshade_base"])
    assert state["present"] is False
    assert state["needed"] is True
    assert state["required"] is True
    assert state["optional"] is False
    assert state["missing"] == ["d3d12.dll"]
    assert state["status"] == "缺失 1 个文件"
    assert state["install_dir"] == str(config.dlss5_path)
    assert state["source"] == uc_catalog.BY_KEY["reshade_base"].upstream


def test_optional_variant_is_never_needed(config):
    """可选运行库变体缺失是**正常状态**：不能算"必须补"，也不能误导成"缺失"。"""
    ports = fake_dlss5_ports(
        files={"is_file": lambda path: False, "read_marker": lambda cfg: {}},
        environment={"is_lite": lambda: False},
        runtime={"best_sm": lambda: 89},
    )
    component = uc_catalog.dlssnr_variant_component(ports)
    assert component is not None and component.key == "dlssnr_rtx40"
    state = uc_state.component_state(ports, config, component)
    assert state["optional"] is True
    assert state["needed"] is False
    assert state["status"] == "未安装（可选）"
    assert ports.recorder.called("runtime", "best_sm")


def test_lite_hides_dlss5_entirely(config):
    """Lite 不含 ReShade：依赖页不列组件、可下载清单为空（别把用户引去下 ReShade）。"""
    ports = fake_dlss5_ports(environment={"is_lite": lambda: True})
    assert uc_state.component_report(ports, config) == {}
    assert uc_state.downloadable_file_names(ports) == set()
    assert uc_batch.ensure_all(ports, config) == []


def test_pick_asset_prefers_stable_and_highest():
    """从 release 里挑资产：只认后缀匹配的，稳定版优先，再按版本取最高。"""
    release = {"assets": [
        {"name": "DLSS5-Feeder-1.0.zip"},
        {"name": "DLSS5-Feeder-2.0-beta.zip"},
        {"name": "DLSS5-Feeder-1.9.zip"},
        {"name": "checksums.txt"},
    ]}
    picked = uc_plan.pick_asset(release, "DLSS5-Feeder", ".zip")
    assert picked["name"] == "DLSS5-Feeder-1.9.zip"
    assert uc_plan.pick_asset({"assets": [{"name": "other.zip"}]}, "DLSS5-Feeder", ".zip") is None


def test_reshade_base_already_current_does_not_download(config):
    """已是最新 ⇒ 直接返回 changed=False，**一个字节都不下**（用户流量就是这么省的）。"""
    ports = fake_dlss5_ports(
        files={"is_file": lambda path: True},
        upstream={
            "file_version": lambda path: "6.8.0",
            "reshade_latest_version": lambda log=None: "6.8.0",
        },
        sources={"resolve_offline": lambda cfg, key: None},
    )
    result = uc_install.install_reshade_base(ports, config)
    assert result["ok"] is True and result["changed"] is False
    assert result["version"] == "6.8.0"
    assert not ports.recorder.called("sources", "fetch_to")
    assert not ports.recorder.called("files", "write_atomic")


def test_ensure_all_keeps_going_and_retries_failures(config, monkeypatch):
    """一项失败不中断其它项；失败项重试到底后如实报失败（用户 2026-10-01 的要求）。"""
    attempts: dict[str, int] = {}

    def fake_install(ports, cfg, key, *, log=None, force=False):
        attempts[key] = attempts.get(key, 0) + 1
        if key == "dlss5_feed":
            return {"ok": False, "changed": False, "message": "模拟下载失败"}
        return {"ok": True, "changed": True, "message": "装好了"}

    monkeypatch.setattr(uc_install, "install", fake_install)
    ports = fake_dlss5_ports(
        files={"is_file": lambda path: True, "read_marker": lambda cfg: {}},
        environment={"is_lite": lambda: False},
        batches={
            "retry_limit": lambda: 3,
            "run_with_retry": lambda items, worker, on_retry=None:
                dependencies.run_batch_with_retry(items, worker, retries=3, on_retry=on_retry),
        },
    )
    results = uc_batch.ensure_all(ports, config)
    by_key = {item["key"]: item for item in results}
    assert [item["key"] for item in results] == [c.key for c in uc_catalog.COMPONENTS]
    assert by_key["dlss5_feed"]["status"] == "失败"
    assert attempts["dlss5_feed"] == 4, "失败项应当首轮 + 重试 3 次"
    assert by_key["reshade_base"]["status"] == "已安装"
    assert by_key["immersse"]["status"] == "已安装"
