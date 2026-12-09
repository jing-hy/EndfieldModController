# SPDX-License-Identifier: AGPL-3.0-only
r"""把自检的每一项换成空实现（只给"只关心某一条链路"的单测用）。

⚠️ **打桩点必须指向运行时真正取用的符号**（历史踩过：改了名字但打桩还打旧名，测试变成假绿）。
`ensure_all` 的步骤表住在 `usecases/selfcheck/orchestrate.py`，它按**模块属性**调各领域模块
（`_assets.check_bundled_assets(...)`）⇒ 这里 patch 的是**领域模块上的函数名**。
门面 `initialize._check_*` 只剩端口注入，patch 它**不再生效**。

为什么要有这一份：拆包前同一份 24 项清单在两个测试里各抄了一遍，改名字就得改两处 ——
两处只要漏一处就是假绿。
"""
from __future__ import annotations

from typing import Any

from endfieldmodcontroller.usecases.selfcheck import assets as _assets
from endfieldmodcontroller.usecases.selfcheck import components as _components
from endfieldmodcontroller.usecases.selfcheck import dlss5_feed as _dlss5_feed
from endfieldmodcontroller.usecases.selfcheck import dlss5_files as _dlss5_files
from endfieldmodcontroller.usecases.selfcheck import dlss5_preset as _dlss5_preset
from endfieldmodcontroller.usecases.selfcheck import dlss5_runtime as _dlss5_runtime
from endfieldmodcontroller.usecases.selfcheck import game_dir as _game_dir
from endfieldmodcontroller.usecases.selfcheck import mods as _mods
from endfieldmodcontroller.usecases.selfcheck import panel as _panel
from endfieldmodcontroller.usecases.selfcheck import reshade_ini as _reshade_ini
from endfieldmodcontroller.usecases.selfcheck import runtime_libs as _runtime_libs
from endfieldmodcontroller.usecases.selfcheck import staging as _staging

#: `ensure_all` 里所有会碰网络 / 游戏目录 / 本机真实环境的检查（模块, 函数名）。
SELFCHECK_CHECKS: tuple[tuple[Any, str], ...] = (
    (_assets, "check_bundled_assets"),
    (_assets, "check_bundled_versions"),
    (_dlss5_files, "check_dlss5_dir"),
    (_dlss5_files, "check_dlss5_shaders"),
    (_dlss5_preset, "check_dlss5_preset"),
    (_dlss5_runtime, "check_dlss5_gpu_support"),
    (_dlss5_runtime, "check_dlss5_ngx_consumer"),
    (_dlss5_runtime, "check_dlss5_nr_binding"),
    (_dlss5_runtime, "check_dlssnr_arch"),
    (_dlss5_feed, "check_dlss5_feed_redundant"),
    (_dlss5_feed, "check_dlss5_nrstyle"),
    (_reshade_ini, "check_reshade_ini"),
    (_reshade_ini, "check_defer_nr_until_camera_hook"),
    (_panel, "check_panel_hotkey_conflicts"),
    (_panel, "check_panel_protocol_lint"),
    (_panel, "check_hotkey_panel"),
    (_runtime_libs, "check_game_libs"),
    (_runtime_libs, "check_vc_runtime"),
    (_components, "check_controller"),
    (_components, "check_poser"),
    (_components, "check_secondary_motion"),
    (_staging, "check_staging"),
    (_mods, "check_mod_conflicts"),
    (_game_dir, "check_proxy_backups"),
    (_game_dir, "check_system_modules_not_hijacked"),
)


def stub_every_check(monkeypatch) -> None:
    """把上面每一项都换成空实现（只留调用方要验的那条链）。"""
    for module, name in SELFCHECK_CHECKS:
        monkeypatch.setattr(module, name, lambda *a, **k: None)
