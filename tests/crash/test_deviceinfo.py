# SPDX-License-Identifier: AGPL-3.0-only
"""设备信息（`deviceinfo`）的离线测试。

用户 2026-10-01 要求：「下一版本要在日志包中包含用户设备型号，判断是不是显卡不支持」。
这里只测"读得到、读不到都不炸"以及几条关键判词 —— 真机信息不参与断言。
"""
from __future__ import annotations
import pytest


from endfieldmodcontroller import deviceinfo


class _Env_DeviceInfoTests:
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_device_info():
    env = _Env_DeviceInfoTests()
    yield env
    env._teardown()


def test_collect_returns_expected_fields(env_device_info) -> None:
    info = deviceinfo.collect(refresh=True)
    for field in ("cpu", "cpu_cores", "memory_mb", "os", "adapters",
                  "has_nvidia", "has_rtx", "dlss_verdict"):
        assert (field in info)
    assert (isinstance(info["adapters"], list))
    assert (isinstance(info["dlss_verdict"], str))
    assert (info["dlss_verdict"])


def test_summary_lines_shape(env_device_info) -> None:
    lines = deviceinfo.summary_lines()
    assert (any("设备与显卡" in line for line in lines)), lines
    assert (any(line.startswith("CPU") for line in lines)), lines
    assert (any(line.startswith("显示适配器") for line in lines)), lines
    assert (any(line.startswith("DLSS5 前提") for line in lines)), lines


def test_as_text_starts_without_blank_line(env_device_info) -> None:
    text = deviceinfo.as_text()
    assert (not text.startswith("\n"))
    assert ("DLSS5 前提" in text)


def test_verdict_branches(env_device_info) -> None:
    assert ("RTX" in deviceinfo._verdict("nvidia geforce rtx 5080"))
    gtx = deviceinfo._verdict("nvidia geforce gtx 1660 super")
    assert ("不是 RTX" in gtx)
    other = deviceinfo._verdict("amd radeon(tm) graphics")
    assert ("未检测到 NVIDIA" in other)


def test_os_text_corrects_windows_11_product_name(env_device_info) -> None:
    # 注册表在 Windows 11 上仍写 "Windows 10"，必须按 build 号纠正
    text = deviceinfo._os_text(
        {"os_name": "Windows 10 Pro", "os_version": "24H2", "os_build": "26100"})
    assert ("Windows 11" in text)
    assert ("build 26100" in text)


def test_os_text_keeps_real_windows_10(env_device_info) -> None:
    text = deviceinfo._os_text(
        {"os_name": "Windows 10 Pro", "os_version": "22H2", "os_build": "19045"})
    assert ("Windows 10" in text)


def test_reg_readers_never_raise(env_device_info) -> None:
    import winreg

    missing = r"SOFTWARE\EndfieldModControllerNoSuchKey"
    assert (deviceinfo._reg_str(winreg.HKEY_LOCAL_MACHINE, missing, "x") == "")
    assert (deviceinfo._reg_qword_mb(winreg.HKEY_LOCAL_MACHINE, missing, "x") == 0)
