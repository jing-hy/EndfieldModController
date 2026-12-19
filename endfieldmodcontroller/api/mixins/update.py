# SPDX-License-Identifier: AGPL-3.0-only
"""程序自更新。"""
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
from ...usecases.session import diagnostics_ui as uc_diag
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect


class UpdateMixin:
    """程序自更新。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def check_app_update(self, use_cache: bool = False) -> dict[str, Any]:
        """对比 GitHub release 的 tag 与本机版本号。

        ⚠️ **默认改成"强制查"（`use_cache=False`）**（2026-10-04 用户实测踩到的坑）：

        `selfupdate.CHECK_CACHE_SECONDS` 是 **6 小时**，而且这份缓存是**落盘**的
        （`runtime\\_update\\last_check.json`）。只要落盘那一刻新版本**还没发布**，
        之后整整 6 小时内、所有走缓存的检查都会一口咬定"已是最新" ——
        用户那次的现象正是如此：缓存写于 11:32（`latest=v1.0.7`），而 **v1.0.8 是 11:51
        才发布的**，于是伪旧版一路"更新"到的还是 1.0.7。而设置页那个「检查程序更新」
        按钮走的**恰好是不传参的默认值** ⇒ 用户点了也白点，看到的仍是缓存里的旧结论。

        所以分工现在是明确的、并且由签名固定住：
          * **启动时的自动检查**（`UpdateBadge.autoCheck`）**显式传 `True`** ——
            省 API 额度、离线时静默，这条本来就不该每次打网络；
          * **任何"用户主动点"的入口**（角标、设置页按钮）走这个默认值 `False` ——
            点了就真的打一次网络。
        """
        return selfupdate.check_update(
            self.config,
            log=lambda message: launcher._append_log(self.config, message),
            use_cache=use_cache,
        )

    def download_app_update(self) -> dict[str, Any]:
        return selfupdate.download_update(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )

    def apply_app_update(self) -> dict[str, Any]:
        """替换 exe 并自动重启（源码运行模式只提示 git pull）。"""
        result = selfupdate.apply_update(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )
        if result.get("ok") and result.get("restart"):
            # 留一点时间让前端把提示画出来，然后干净释放覆盖层与单实例锁再退出
            def _clean_exit() -> None:
                try:
                    controller = getattr(self, "_overlay_controller", None)
                    if controller is not None:
                        controller.shutdown()
                    from ... import app as _app
                    _app._release_lock()
                except Exception:  # noqa: BLE001
                    pass
                os._exit(0)
            threading.Timer(1.8, _clean_exit).start()
        return result

    def start_app_update(self) -> dict[str, Any]:
        """在依赖页里跑自更新：复用依赖任务的进度条与轮询接口（用户要求）。

        前端调它之后切到依赖页并轮询 get_dependency_progress，就能看到进度条与日志。
        入口判据（自己/别人/空闲）、任务体、进度记账、收尾文案都在用例层 diagnostics_ui。
        """
        action = uc_diag.update_entry_action(
            self.session_ports.state.get("dep_task"), kind=uc_diag.APP_UPDATE_TASK)
        if action == uc_diag.ENTRY_BUSY:
            return self._dep_busy_result("更新程序") or self.get_dependency_progress()
        if action == uc_diag.ENTRY_PROGRESS:
            return self.get_dependency_progress()
        task = uc_diag.new_app_update_task()
        self.session_ports.state.set("dep_task", task)
        clock = self.session_ports.clock

        def log(message: str) -> None:
            task["log"].append(message)
            self.session_ports.observe.log(message)

        def finish(status: str, message: str) -> None:
            line = uc_diag.app_update_finish(task, status, message)
            self._note_if(line)

        def worker() -> None:
            try:
                info = selfupdate.check_update(self.config, use_cache=False)
                failure = uc_diag.app_update_check_failure(info)
                if failure:
                    finish("失败", failure)
                    return
                latest = info.get("latest")
                already = uc_diag.app_update_already_latest(info)
                if already:
                    finish("已是最新", already)
                    return
                task["message"] = uc_diag.app_update_downloading(latest)

                def on_progress(done: int, total: int) -> None:
                    uc_diag.app_update_progress(
                        task, done, total, latest=latest, now=clock.monotonic())

                result = selfupdate.download_update(
                    self.config, url=info.get("download_url", ""),
                    digest=info.get("digest", ""), log=log, progress=on_progress,
                )
                if not result.get("ok"):
                    finish("失败", f"下载失败：{result.get('message')}")
                    return
                status, message = uc_diag.app_update_downloaded(task, latest)
                finish(status, message)
            except Exception as exc:  # noqa: BLE001
                finish("失败", f"{exc}")
            finally:
                task["running"] = False

        threading.Thread(target=worker, name="mc-app-update", daemon=True).start()
        return self.get_dependency_progress()

    # 更新检查里各段的默认中文名（前端"检查组件更新/检查状态"直接显示这些）。
    _COMPONENT_DISPLAY = {
        "reshade": "ReShade 底座",
        "secondary_motion": "乳摇插件 (SecondaryMotion)",
        "poser": "Endfield Poser",
        "eff": "EFF (Endfield Framework)",
        "rabbitfx": "EFMI RabbitFX（前置）",
    }
