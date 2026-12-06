# SPDX-License-Identifier: AGPL-3.0-only
"""界面自动化通道（前端 DOM 快照与动作往返）。"""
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

from ... import activation, core, dependencies, diagnostics, dlss5_fetcher, downloads, edition, fsutil, hot_reload, integrity, launcher, moddl, modstore, reshade, reshade_integration, runtime_assets, runtime_deps, selfupdate
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect


class UiAutomationMixin:
    """界面自动化通道（前端 DOM 快照与动作往返）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def ui_automation_poll(self) -> dict[str, Any]:
        """前端调：取走待执行的界面动作（没有就回空表）。"""
        from ... import ui_automation

        return ui_automation.poll()

    def ui_automation_result(self, command_id: str, payload: str) -> dict[str, Any]:
        """前端调：把一条动作的执行结果回传（payload 是 JSON 字符串）。"""
        from ... import ui_automation

        return ui_automation.submit_result(command_id, payload)

    def ui_automation_status(self) -> dict[str, Any]:
        """只读：通道有没有起来、地址是什么（不含 token）。"""
        from ... import ui_automation

        return ui_automation.endpoint_info(self.config)

    # ------------------------------------------------------------------
    # dependencies
    # ------------------------------------------------------------------
