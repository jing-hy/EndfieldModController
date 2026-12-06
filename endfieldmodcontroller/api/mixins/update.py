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
            # 留一点时间让前端把提示画出来，然后退出，交给 VBS 换文件并重启
            threading.Timer(1.8, lambda: os._exit(0)).start()
        return result

    def start_app_update(self) -> dict[str, Any]:
        """在依赖页里跑自更新：复用依赖任务的进度条与轮询接口（用户要求）。

        前端调它之后切到依赖页并轮询 get_dependency_progress，就能看到进度条与日志。
        """
        # 重复点自己（自更新已经在跑）⇒ 看进度就好，不算"被别的任务挡住"
        if (self._dep_task or {}).get("running") and (self._dep_task or {}).get("app_update"):
            return self.get_dependency_progress()
        busy = self._dep_busy_result("更新程序")
        if busy is not None:
            return busy
        self._dep_task = {
            "running": True,
            "current": 0,
            "total": 1,
            "percent": 0.0,
            "message": "正在检查程序更新…",
            "log": [],
            "results": [],
            "app_update": True,
        }
        task = self._dep_task

        def log(message: str) -> None:
            task["log"].append(message)
            launcher._append_log(self.config, message)

        def finish(status: str, message: str) -> None:
            task["results"] = [{"key": "endfieldmodcontroller", "status": status, "message": message}]
            task["message"] = message
            task["percent"] = 100.0
            # 失败/异常也要落到 launch.log：以前只写内存里的任务状态，程序一退就没了，
            # 事后根本查不出"那一项失败"到底是什么（2026-10-01 实测踩到）。
            if status not in ("已更新", "已是最新"):
                launcher._append_log(self.config, f"自更新{status}：{message}")

        def worker() -> None:
            try:
                info = selfupdate.check_update(self.config, use_cache=False)
                if info.get("error"):
                    finish("失败", f"检查更新失败：{info['error']}")
                    return
                current, latest = info.get("current"), info.get("latest")
                if not info.get("update_available"):
                    finish("已是最新", f"v{current} 已是最新")
                    return
                task["message"] = f"正在下载 v{latest}…"

                def on_progress(done: int, total: int) -> None:
                    # ⚠️⚠️ **自更新也要写日志与实时速度**（2026-10-03 用户报
                    # 「**安装日志一直不动，也没下载速度，条在走**」）。
                    # 原来这里**只写 percent**，所以进度条会走，而日志框纹丝不动、
                    # 速度卡片永远是「—」—— 用户根本看不出下载有没有在动。
                    if not total:
                        return
                    import time as _t

                    now = _t.time()
                    task["percent"] = min(99.0, done * 100.0 / total)
                    task["message"] = (f"下载 v{latest}：{done // 1048576}/"
                                       f"{max(total // 1048576, 1)} MB")
                    task["bytes_received"] = int(done)
                    task["expected_bytes"] = int(total)
                    task["byte_percent"] = round(min(99.0, done * 100.0 / total), 1)
                    task["running"] = True

                    # ① 实时速度：与依赖下载同一套算法（前后采样差 + 指数平滑）
                    prev_bytes = task.get("_speed_bytes")
                    prev_at = task.get("_speed_at")
                    if prev_bytes is not None and prev_at is not None and now > prev_at:
                        instant = (int(done) - int(prev_bytes)) / (now - float(prev_at))
                        if instant >= 0:
                            old_speed = float(task.get("speed_bps") or 0.0)
                            task["speed_bps"] = (instant if old_speed <= 0
                                                 else old_speed * 0.6 + instant * 0.4)
                    task["_speed_bytes"] = int(done)
                    task["_speed_at"] = now

                    # ② 日志：每跨过 10% 或距上次超过 3 秒记一条（别刷屏）
                    pct = int(done * 100 / total)
                    last_pct = int(task.get("_upd_last_pct", -10))
                    last_at = float(task.get("_upd_last_at", 0.0))
                    if pct >= last_pct + 10 or (now - last_at) > 3.0:
                        speed = float(task.get("speed_bps") or 0.0)
                        speed_text = (f"  {speed / 1048576:.2f} MB/s" if speed > 0 else "")
                        task.setdefault("log", []).append(
                            f"下载更新包 v{latest}：{pct}%"
                            f"（{done / 1048576:.1f}/{total / 1048576:.1f} MB）{speed_text}")
                        task["_upd_last_pct"] = pct
                        task["_upd_last_at"] = now

                result = selfupdate.download_update(
                    self.config, url=info.get("download_url", ""),
                    digest=info.get("digest", ""), log=log, progress=on_progress,
                )
                if not result.get("ok"):
                    finish("失败", f"下载失败：{result.get('message')}")
                    return
                # **下载完成先停下，交给用户决定何时安装**（用户 2026-10-01 要求：
                # 「下载完应该跳一个弹窗，让用户选择是立即重启程序更新还是稍后」）。
                # 前端看到 status="已下载" 会弹确认框：
                #   立即 → 调 apply_app_update()（替换 + 自动重启）
                #   稍后 → 保留 runtime\_update\ 里的更新包，下次启动时再由 pending_update 提示
                task["message"] = f"v{latest} 已下载完成，等待你选择何时安装"
                task["pending_apply"] = True
                finish("已下载", f"v{latest} 已下载完成，可以立即重启安装，或稍后再说")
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
        "jiggle_efmi": "EndfieldJiggle (触摸形变)",
        "rabbitfx": "EFMI RabbitFX（前置）",
    }
