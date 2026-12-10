# SPDX-License-Identifier: AGPL-3.0-only
"""给前端（pywebview js_api）的后端接口包。

拆包说明（2026-12-06）：以前是一个 7861 行、248 个方法的大类；现在按业务切成 16 个
mixin（`mixins/` 下，一个文件一个领域），这个文件只负责把它们组合成**同一个类名**。
调用方（`app.py` / `cli.py` / 测试）不用改。

⚠️ backend 的模块对象（`api.launcher` / `api.activation` …）仍然从这里导出：它们是
原来 api.py 顶层的 import，外部有代码按 `api.launcher.xxx` 用。
"""
from __future__ import annotations


import base64
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

from .. import activation, core, dependencies, diagnostics, dlss5_fetcher, downloads, edition, fsutil, hot_reload, integrity, launcher, moddl, modstore, reshade, reshade_integration, runtime_assets, runtime_deps, selfupdate
from ..adapters.session_ports import build_session_ports
from ..config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect


from .mixins.state import StateMixin
from .mixins.settings import SettingsMixin
from .mixins.mods import ModsMixin
from .mixins.archive_import import ArchiveImportMixin
from .mixins.launch import LaunchMixin
from .mixins.inject_guard import InjectGuardMixin
from .mixins.risk import RiskMixin
from .mixins.logs import LogsMixin
from .mixins.maintenance import MaintenanceMixin
from .mixins.plugins import PluginsMixin
from .mixins.deps import DepsMixin
from .mixins.download import DownloadMixin
from .mixins.store import StoreMixin
from .mixins.update import UpdateMixin
from .mixins.ui_automation import UiAutomationMixin
from .mixins.core import (
    _is_admin,
    IMPORT_SUFFIXES,
    IMPORT_HARD_CAP_BYTES,
    IMPORT_SUFFIX_HINT,
    _keep_failed_import,
    _manual_extract_hint,
    _tree_digest,
    CoreMixin,
)


class EndfieldModControllerApi(
    StateMixin,
    SettingsMixin,
    ModsMixin,
    ArchiveImportMixin,
    LaunchMixin,
    InjectGuardMixin,
    RiskMixin,
    LogsMixin,
    MaintenanceMixin,
    PluginsMixin,
    DepsMixin,
    DownloadMixin,
    StoreMixin,
    UpdateMixin,
    UiAutomationMixin,
    CoreMixin,
):
    """前端 js_api 的唯一入口：方法体在各自 mixin 里，这里只做组合与端口注入。

    会话端口（`usecases/session/ports.py`）在这里注入：mixin 只写 `self.session_ports`，
    不认识 `adapters/`，用例层也不认识 api。
    """

    @property
    def session_ports(self) -> Any:
        """本实例的会话端口（Observe / State / Clock）。

        懒建 + 缓存：测试与工具会**绕开 `__init__`** 造轻量实例（只塞几个属性），
        那时也得能拿到端口，否则一个打桩就整片 AttributeError。
        """
        ports = self.__dict__.get("_session_ports")
        if ports is None:
            ports = build_session_ports(self)
            self.__dict__["_session_ports"] = ports
        return ports
