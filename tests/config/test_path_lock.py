# SPDX-License-Identifier: AGPL-3.0-only
"""「锁定所有路径」（2026-12-13 用户要求）。

用户原话：「自动管理路径应该是像内置 xxmi 一样把路径栏变成灰色不允许更改、同时改为默认」。

钉的是**后端语义**（界面收起只是它的影子）：
  ① 锁着时保存路径键**一个都不收**（发过来也不采纳，并如实回 `locked`）；
  ② 打开这个开关会立刻把路径**覆盖成程序算的那份**（含中转目录与注入方式）；
  ③ 锁着时「锁定内置 XXMI」也跟着被钉住（不能靠它绕过）；
  ④ 锁着时「自动检测」直接退回，不写任何路径。
"""
from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest

from endfieldmodcontroller import config as config_mod
from endfieldmodcontroller.api import EndfieldModControllerApi
from endfieldmodcontroller.config import AppConfig


def _api(tmp_path: Path, **overrides) -> EndfieldModControllerApi:
    """一份"用户自己填了外部路径"的配置：xxmi_launcher 指向一个真实存在的假 exe。"""
    external = tmp_path / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
    external.parent.mkdir(parents=True)
    external.write_bytes(b"MZ")
    values = {
        "library_dir": str(tmp_path / "library"),
        "runtime_dir": str(tmp_path / "runtime"),
        "staging_mods_dir": str(tmp_path / "runtime" / "EFMI" / "Mods"),
        "xxmi_launcher": str(external),
        "reshade_injection": "none",
    }
    values.update(overrides)
    config = AppConfig(**values)
    config_path = tmp_path / "config.json"
    config.save(config_path)
    return EndfieldModControllerApi(config_path)


def test_paths_are_editable_while_unlocked(tmp_path: Path) -> None:
    """没锁时行为一个字不变：路径键照收（这是老用户的现状，不许被这个功能改掉）。"""
    api = _api(tmp_path)
    result = api.save_config({"library_dir": str(tmp_path / "lib2")})
    assert result["config"]["library_dir"] == str(tmp_path / "lib2")
    assert not result.get("locked")


def test_locking_rejects_path_writes_and_says_so(tmp_path: Path) -> None:
    api = _api(tmp_path, auto_manage_paths=True)
    result = api.save_config({"library_dir": str(tmp_path / "lib2"),
                              "xxmi_launcher": str(tmp_path / "elsewhere.exe")})
    assert result["ok"] is True
    assert result["config"]["library_dir"] != str(tmp_path / "lib2"), "锁着时路径不许被改"
    assert "library_dir" in result.get("locked", []), "被拒的键要回给界面，不能静默忽略"


def test_locking_overwrites_paths_with_the_program_defaults(tmp_path: Path) -> None:
    """打开锁定 ⇒ 立刻按内置布局覆盖（xxmi_launcher 回落到内置那份；中转 = 生效 EFMI 的 Mods）。"""
    api = _api(tmp_path)
    builtin = tmp_path / "runtime" / "builtin" / "XXMI" / "Resources" / "Bin" / "XXMI Launcher.exe"
    builtin.parent.mkdir(parents=True)
    builtin.write_bytes(b"MZ")

    with mock.patch.object(config_mod, "builtin_xxmi_launcher", lambda root: builtin):
        result = api.save_config({"auto_manage_paths": True})
        saved = result["config"]

    assert saved["use_builtin_runtime"] is True
    assert saved["reshade_injection"] == "xxmi_extra"
    assert saved["xxmi_launcher"] == "runtime/builtin/XXMI/Resources/Bin/XXMI Launcher.exe"
    assert Path(saved["staging_mods_dir"]).as_posix().endswith("EFMI/Mods")


def test_builtin_lock_cannot_be_flipped_while_paths_are_locked(tmp_path: Path) -> None:
    """锁着时「锁定内置 XXMI」也跟着钉住 —— 否则一转就绕过路径锁切到外部那份。"""
    api = _api(tmp_path, auto_manage_paths=True)
    result = api.save_config({"use_builtin_runtime": False})
    assert result["config"]["use_builtin_runtime"] is True
    assert "use_builtin_runtime" in result.get("locked", [])

    # 关掉锁之后它必须又能拨（不能把用户锁死在里面）
    api.save_config({"auto_manage_paths": False})
    api.save_config({"use_builtin_runtime": False})
    assert api.config.use_builtin_runtime is False


def test_autodetect_is_refused_while_locked(tmp_path: Path) -> None:
    api = _api(tmp_path, auto_manage_paths=True)
    before = api.config.to_dict()
    result = api.autodetect_paths()
    assert result.get("locked") is True
    assert api.config.xxmi_launcher == before["xxmi_launcher"]


def test_state_tells_the_ui_which_rows_to_grey_out(tmp_path: Path) -> None:
    api = _api(tmp_path, auto_manage_paths=True)
    state = api.get_state()
    assert state["paths_locked"] is True
    assert "xxmi_launcher" in state["locked_path_keys"]
    assert "staging_mods_dir" in state["locked_path_keys"]
    assert "auto_manage_paths" not in state["locked_path_keys"], "锁开关自己要能拨"
    assert state["path_defaults"]["library_dir"] == "library"
