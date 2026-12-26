# SPDX-License-Identifier: AGPL-3.0-only
"""首屏状态包、配置读写、缓存代次与预热。"""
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

from ...messages import msg
from ...usecases.session import settings as uc_settings
from ...usecases.session import state as uc_state


class StateMixin:
    """首屏状态包、配置读写、缓存代次与预热。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _note_ui_alive(self) -> None:
        """界面刚发来一次请求（`get_state` / `ui_ready`）—— 供诊断导出的忙闲判据（见 LogsMixin）。"""
        try:
            self._ui_seen_at = time.monotonic()
        except Exception:  # noqa: BLE001 —— 打点失败绝不能影响首屏
            pass

    def _warm_up(self) -> None:
        """后台预热：全盘探测 + 清理上次自更新残留。**别把重活挪回 __init__。**

        步骤的**顺序只写在一处**（usecases/session/state.py 的 WARM_UP_STEPS）：
        Mod 库扫描抢在"界面就绪"之前（首屏直接出列表），其余等 ui_ready 之后，
        商城索引与联网检查收尾。每一步自己吞异常 —— 预热失败不该影响任何东西。
        """
        for step in uc_state.WARM_UP_STEPS:
            getattr(self, "_warm_" + step)()
        self._warm_done = True

    # ── 预热各步（顺序见用例层 WARM_UP_STEPS，别在别处另写一遍）──────────────

    def _note_if(self, text: str) -> None:
        """只在用例层给了文案时才写日志（省掉一地的 if report.get(...)）。"""
        if text:
            self.session_ports.observe.log(text)

    def _warm_scan_mods(self) -> None:
        """抢在"界面就绪"之前先把 Mod 库扫一遍 —— 首屏进来时缓存已经填好。

        ⚠️ 整段零写盘：预热只是"省时间"，失败也无害（首屏那次 get_state() 会自己扫）。
        写日志会打乱"清空 launch.log"这类动作的时序（构建连挂三轮抓到过"清完立刻又被
        写回一行"），所以只有**特别慢**（≥5 秒）才留痕。
        """
        clock = self.session_ports.clock
        started = clock.perf_counter()
        try:
            self._mods()
        except Exception:  # noqa: BLE001
            return
        spent = clock.perf_counter() - started
        if spent >= 5.0:
            self.session_ports.observe.log(f"预热: Mod 库扫描用了 {spent:.1f} 秒")

    def _warm_ui_ready(self) -> None:
        """等前端举手（最多 15 秒）—— 之后的步骤都不该和首屏抢 CPU。"""
        self._ui_ready.wait(timeout=15)

    def _warm_autofill_config(self) -> None:
        if uc_settings.is_autopath_locked(self.config):
            return
        try:
            if self.config.autofill(deep=True):
                try:
                    self.config.save()
                except OSError:
                    pass
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"后台探测失败: {exc}")

    def _warm_cleanup_selfupdate(self) -> None:
        try:
            self._note_if(uc_state.selfupdate_cleanup_message(
                list(selfupdate.cleanup_stale(self.config) or [])))
        except Exception:  # noqa: BLE001
            pass

    def _warm_character_sync(self) -> None:
        """角色表：先接上运行时更新版（有就用），再后台非阻塞地跟官网对一次。

        用户 2026-09-30 要求：「管理器要带最新角色名…每次启动后非阻塞检查」。
        24 小时内不重复请求；失败静默、绝不影响启动、更不会拖慢首屏。
        """
        try:
            from ... import character_sync, core
            core.set_characters_override(character_sync.latest_path(self.config))
            report = character_sync.sync(self.config, log=self.session_ports.observe.log)
            self._note_if(uc_state.character_sync_message(report))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"角色表检查跳过: {exc}")

    def _warm_sbm_data_sync(self) -> None:
        """乳摇（SBM）角色参数：上游 Release 停在旧版 ⇒ 管理器自己补**缺失**的角色。

        只补缺失（不覆盖用户调过的幅度/频率）；24 小时节流、失败静默。
        关掉乳摇开关时不往游戏目录写数据（免得刚还原干净的原版目录又变脏）。
        """
        if not getattr(self.config, "secondary_motion_injection", True):
            return
        try:
            from ... import sbm_data_sync
            report = sbm_data_sync.sync(self.config, log=self.session_ports.observe.log)
            self._note_if(uc_state.sbm_message(report))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"乳摇数据检查跳过: {exc}")

    def _warm_mod_backup(self) -> None:
        """Mod 备份仓：放在预热线程里 = 不卡首屏；已有备份的 Mod 直接跳过。"""
        try:
            self._backup_new_mods(log=self.session_ports.observe.log)
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"Mod 备份跳过: {exc}")

    def _warm_alerts(self) -> None:
        """只取**未读公告**（info/warning，弹一次、不锁启动）；critical 留给一键启动时现拉。"""
        try:
            from ... import alerts
            overview = alerts.overview(self.config, log=self.session_ports.observe.log)
            self._announcements = list(overview.get("announcements") or [])
            critical = list(overview.get("critical") or [])
            self._note_if(uc_state.alerts_message(len(self._announcements), len(critical)))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"公告检查跳过: {exc}")

    def _warm_file_watchdog(self) -> None:
        """文件守护：记下"关键文件这次在不在"（每次启动只采样一次，纯存在性检查）。"""
        try:
            from ... import filewatch
            report = filewatch.scan(self.config, log=self.session_ports.observe.log)
            self._note_if(uc_state.file_watchdog_message(report))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"文件守护跳过: {exc}")

    def _warm_installed_index(self) -> None:
        """商城「已安装」名单：**启动时就建一份**（用户 2026-12-12 要求）。

        纯读文件（每个 Mod 一份 download-info.json），放在库扫描之后、商城索引之前；
        库一变（`_invalidate_mods`）这份缓存就失效，下次商城请求时重建。
        失败静默 —— 名单重建不出来只是商城少个标记，不影响任何功能。
        """
        try:
            self._installed_maps()
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"商城: 已安装名单预热跳过（{exc}）")

    def _warm_store_index(self) -> None:
        """商城索引：启动就在后台刷新（只发起线程、不等待；与点「刷新索引」是同一条状态行）。"""
        try:
            self._warm_up_store_index()
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"商城索引自动刷新跳过: {exc}")

    def _warm_update_check(self) -> None:
        """首屏如果"举手"过，到预热收尾才真的联网（早于此会把首屏拖成加载页不动）。"""
        if getattr(self, "_update_check_wanted", False):
            try:
                self._spawn_update_check()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _mods_generation(self) -> int:
        """Mod 列表缓存的代次（见 `_mods`）。

        ⚠️ 用 `getattr` 兜底：本项目多处测试与工具会**绕开 `__init__`** 造轻量实例
        （只塞 `_mods_cache` / `_mods_lock` 那几项），直接访问会 `AttributeError`
        —— 2026-10-07 构建时就是被 `test_hot_reload_semantics` 这批拦下来的。
        """
        return getattr(self, "_mods_gen", 0)

    def _bump_mods_generation(self) -> int:
        self._mods_gen = self._mods_generation() + 1
        return self._mods_gen

    def _mods(self):
        """Mod 列表（带缓存）。并发安全 + 不许写回过期结果 —— 规则见用例层 mods_snapshot。"""
        return uc_state.mods_snapshot(
            self.session_ports,
            lambda: core.scan_library(self.config.library_path, self.config.staging_mods_path),
            self._mods_lock,
        )

    def _invalidate_mods(self) -> None:
        """只让 Mod 列表缓存失效（**绝不能顺手清任务表**，见用例层 invalidate_mods 的说明）。"""
        uc_state.invalidate_mods(self.session_ports)

    # 最近被前端调用过的 API 名（环形缓冲，只用于报错时给上下文）
    _recent_calls: list[str] = []

    def _request_update_refresh(self) -> None:
        """首屏只是「举手」：标记这份缓存需要刷新，**绝不在这里联网**（2026-11-05）。

        背景：用户报「启动这么慢，出加载页面和在加载页面都很久」。`_app_dependency_entry()`
        被 `get_state()` 调用，而 `get_state()` 跑在 GUI 线程上、又是加载页等待的对象；
        它以前直接 `selfupdate.check_update(use_cache=True)` —— 缓存（6 小时）一过期就
        **同步**拉两个 GitHub 页面（各 25 秒超时），弱网时整块界面冻住。

        现在分两步：
          * 首屏只读磁盘缓存（`selfupdate.peek_cache`，毫秒级）；
          * 这里只把 `_update_check_wanted` 立起来，**真正的联网交给后台预热收尾**
            （`_spawn_update_check`）—— 与「重活都放预热线程」的既有约定一致，
            也不给首屏额外加线程。
        """
        self._update_check_wanted = True
        if getattr(self, "_warm_done", False):
            self._spawn_update_check()

    def _spawn_update_check(self) -> None:
        """真的去拉一次更新信息（**同一时刻只留一个线程**，失败静默）。"""
        with self._update_check_lock:
            if getattr(self, "_update_checking", False):
                return
            self._update_checking = True

        def worker() -> None:
            try:
                selfupdate.check_update(
                    self.config,
                    log=lambda message: launcher._append_log(self.config, message),
                )
            except Exception as exc:  # noqa: BLE001 —— 后台检查失败不该影响任何东西
                try:
                    launcher._append_log(self.config, f"WARN 后台检查更新失败: {exc}")
                except Exception:  # noqa: BLE001
                    pass
            finally:
                with self._update_check_lock:
                    self._update_checking = False

        threading.Thread(target=worker, name="mc-update-check", daemon=True).start()

    def _app_dependency_entry(self) -> dict[str, Any]:
        """把 EndfieldModController 自己也当成一项可更新的依赖（置顶显示）。

        ⚠️ **这里绝不发网络请求**（2026-11-05）：它被 get_state() 调用，而 get_state()
        跑在 GUI 线程上、又是加载页等待的对象。只用磁盘缓存，过期就交给预热线程收尾时刷新。
        """
        from ...version import REPO_URL, __version__

        try:
            info = selfupdate.peek_cache(self.config)
        except Exception as exc:  # noqa: BLE001
            info = {"error": str(exc)}
        if info.get("stale"):
            # 缓存过期 / 没有 ⇒ 先给个诚实的状态，刷新交给预热收尾（不阻塞首屏）
            self._request_update_refresh()
        return uc_state.app_update_entry(
            __version__, REPO_URL,
            str(selfupdate.executable_path() or "源码运行模式"), info)

    # ------------------------------------------------------------------
    # state and config
    # ------------------------------------------------------------------

    def get_config(self) -> dict[str, Any]:
        return self.config.to_dict()

    def first_run_state(self) -> dict[str, Any]:
        """判断"还没初始化"并给前端一段说明（判据见用例层 first_run_report）。

        用户 2026-10-01 要求：「第一次启动的时候要在启动后弹个弹窗，说明第一次未初始化，
        终末地启动可能失败，再次点击一键启动即可」。
        """
        from ... import runtime_deps

        try:
            report = runtime_deps.builtin_report(self.config)
        except Exception:  # noqa: BLE001
            report = {}
        return uc_state.first_run_report(
            report,
            (self.config.controller_dir / "controller.ini").is_file(),
            getattr(self.config, "onboarding_done", False),
        )

    def pending_update(self) -> dict[str, Any]:
        """有没有"已下载但还没安装"的更新包（用户选"稍后"时会留着它）。"""
        try:
            return selfupdate.pending_payload(self.config)
        except Exception as exc:  # noqa: BLE001
            return {"pending": False, "error": str(exc)}

    #: 受「禁用所有 ReShade 注入」总闸管制的开关 —— 总闸开着时它们**必须都是"关"**。
    #  ⚠️ 与 `frontend/src/pages/LaunchPage.vue` 的 `RESHADE_DEPENDENT` **一一对应**：
    #     往任一边加开关，另一边要一起改（那条清单还兼管"界面灰掉"）。
    #  2026-11-29：`hotkey_takeover` **已移出**（用户要求「reshade 不应该在组织…mod 锁定」）——
    #  锁键不再依赖 ReShade，也就不该被「禁用所有 ReShade 注入」总闸管着。
    MASTER_SWITCH_DEPENDENTS = ("minimal_injection", "dlss5_addon_enabled",
                               "firstperson_addon_enabled")

    def _enforce_master_switch_consistency(self) -> list[str]:
        """总闸开着 ⇒ 依赖它的那几个开关必须落成"关"（幂等：一致时不写盘）。

        用户 2026-10-13 实测反馈：「现在还是聚合面板和禁用 reshade 都开，**只要禁用 reshade
        开了，那几个都被关**」。判据在用例层 master_switch_conflicts。
        """
        changed = uc_state.master_switch_conflicts(self.config, self.MASTER_SWITCH_DEPENDENTS)
        for key in changed:
            setattr(self.config, key, False)
        if not changed:
            return []
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001 —— 收敛失败不该让界面打不开
            self.session_ports.observe.log(f"总闸一致性收敛写配置失败: {exc}")
            return changed
        self.session_ports.observe.log(uc_state.master_switch_message(changed))
        return changed

    def get_state(self) -> dict[str, Any]:
        # 启动时间线（2026-11-05）：前端有时先发 get_state、有时先发 ui_ready，
        # 两个都要能填上"前端就绪"这个点 —— 谁先到算谁（mark_once 不覆盖）。
        try:
            from ... import startup_trace

            startup_trace.mark_once("frontend_ready")
        except Exception:  # noqa: BLE001 —— 打点失败绝不能影响启动
            pass
        # 双保险：前端**必然**会调 get_state()，所以它一到就等于"界面活着"。
        # `_warm_up` 靠这个信号决定什么时候开始拉公告 / 角色表；只靠显式 ui_ready() 的话，
        # 哪天前端漏调一次，所有人就要白等满 15 秒（2026-10-03 实际就是这个情况）。
        self._ui_ready.set()
        # ★★ 总闸一致性收敛（2026-10-13 用户实测：「现在还是聚合面板和禁用 reshade 都开，
        #    只要禁用 reshade 开了，那几个都被关」）。放在这里是因为前端**必然会调
        #    get_state()**（界面一活就会调），所以升级上来的老配置也能被自动纠正一次。
        # Lite 跳过：它会**写配置**把用户那几个开关改成关，而两版共用同一份 config.json，
        #           切回 Universal 时用户原来的值必须原样还在（Lite 对 ReShade 配置只读）。
        if not edition.is_lite():
            self._enforce_master_switch_consistency()
        from ... import desktop_root, diagnostics, eff, poser, secondary_motion

        cfg = self.config
        # 留痕：用来判断前端是否真的完成了初始化（界面空白时先看这几行有没有）
        now_mono = time.monotonic()
        if now_mono - float(getattr(self, "_last_get_state_log", 0.0) or 0.0) >= 30.0:
            self._last_get_state_log = now_mono
            diagnostics.log_event(cfg, "UI 调用 get_state()", category="ui")
        # 前端会在首屏、切页、刷新余量时**反复调**它（实测每 3 秒一次）。
        # 记下"界面此刻活着"：导出诊断包要先看这个，否则会把一阵忙碌误判成界面卡死。
        self._note_ui_alive()
        mods = self._mods()
        mods_payload = [m.to_dict(include_actions=False) for m in mods]
        # **不扫盘**：本方法跑在 GUI 线程上，扫盘会把窗口渲染一起冻住（详见
        # reshade_integration.detect_game_dir 的注释）。从零启动时这里返回 None，
        # 后台预热完成后前端会自动再刷一次，那时就能经 official_launcher 推断出来。
        game_dir = reshade_integration.detect_game_dir(cfg, allow_scan=False)
        render_api = reshade_integration.detect_render_api(game_dir) if game_dir is not None else "unknown"
        dep_report = self._dependency_report()
        payload: dict[str, Any] = {
            "config": cfg.to_dict(),
            # 版本形态（前端据此灰掉 ReShade 相关开关）：Lite 恒为"轻量版不含 ReShade"。
            "edition": edition.current(),
            "reshade_forced_disabled": edition.is_lite(),
            # **主路径**（= 程序所在目录 = config.json / runtime / library 的基准）。
            # 设置页第一项显示它：用户把程序目录改名/搬走后，一眼就能看出程序认的是哪个
            # 目录（2026-10-02 群反馈：「我把主路径改了文件名，然后他没识别出来」）。
            "data_root": str(cfg.base_dir),
            # ★ 2026-12-13：中转目录的**派生值**（= 当前生效那个 EFMI 的 Mods）。
            #   设置页在「使用内置」开着时把这个框置灰，显示的就该是它、而不是配置里
            #   那个可能还是外部旧值的字段（判据见 usecases/config/staging.py）。
            "staging_auto": str(cfg.staging_auto_value),
            "mods": mods_payload,
            "dependency_report": dep_report,
            "render_api": render_api,
            "controller_ready": (cfg.controller_dir / "controller.ini").is_file(),
            # 统一面板的现状（前端用它显示「整合 Mod 快捷键」滑块是否真的生效）。
            # 2026-11-29：载体可能是外部覆盖层 / ReShade addon / 关闭，判据统一在
            # `_panel_status_for_ui`（单一实现，别在这儿另写一套）。
            "hotkey_panel": self._panel_status_for_ui(),
            # Mod 备份仓现状（设置页显示"备份了几个、占多大、还差几个"）
            "mod_backup": self.mod_backup_status(),
            "reshade_addon_ready": (cfg.dlss5_path / reshade_integration.ADDON_NAME).is_file(),
            # 这三个探测**读缓存**，不在这里触发全盘扫描（否则加载页会被卡住十几秒）；
            # 缓存由后台预热线程填好，前端看到 warming=True 时会再刷新一次。
            # 有"已下载但没安装"的更新包时，前端启动后会问用户要不要现在装
            "pending_update": self.pending_update(),
            # 未初始化（组件没装齐/控制器没生成）时，前端启动后弹窗说明"再点一次一键启动"
            "first_run": self.first_run_state(),
            # 「程序放在桌面运行」提醒（用户 2026-10-26）：只做路径判断，不扫盘。
            "desktop_root": desktop_root.report(cfg),
            "warming": uc_state.warming(self._warm_done),
            # ★ **一键启动当前走到哪一步**（2026-10-07 用户要求："启动到扫除mod还是很慢，
            #   要是要时间就显示加载页面"）。纯展示：没在启动时是空 dict。
            #   启动链上有几处天然要花时间（随包资产校验、重建几 GB 的 Mods 目录、净化游戏目录），
            #   以前界面只显示按钮文字「正在启动…」，用户分不清"在干活"还是"卡死了"。
            "launch_stage": launcher.current_launch_stage(),
            "detected_xxmi": cached_detect("xxmi"),
            "detected_migoto_loader": cached_detect("migoto"),
            "detected_official_launcher": cached_detect("launcher"),
            "dlss5_status": launcher.dlss5_injection_status(cfg),
            "component_addon_status": {
                "status": launcher.component_addon_status(cfg),
                # ⚠️ **这一段是前端唯一能读到开关值的路径**
                #    （store.state.component_addon_status.config）；字段加在别处等于没加。
                "config": uc_state.component_addon_echo(cfg),
            },
            "secondary_motion_status": secondary_motion.status(cfg),
            # Endfield Poser（摆姿 / MMD 播放插件）：状态 + 它自带摆姿页的只读状态
            # ⚠️⚠️ **绝不能带 `include_web=True`**（2026-10-07 实测定位）：get_state 跑在
            #   GUI 线程上，而 Poser 的本地 HTTP 探测（`127.0.0.1:18923`）在 Poser 没运行时
            #   **不是立刻被拒、而是等满 `poser.WEB_TIMEOUT`(1.5s) 超时** ⇒ cProfile 显示
            #   get_state 每次 1.6 秒里 **1.515 秒全在 socket.connect 上**。前端启动阶段是
            #   密集调 get_state 的（见过 1 秒内 5 次），于是整个界面都发滞。
            #   Poser 的 Web UI 现状改由专门接口 `poser_status()` 按需取。
            "poser_status": poser.status(cfg, include_web=False),
            "eff_status": eff.status(cfg),
            # Mod 修复工具是否就位（库页用它提示"找不到工具"的原因）
                # 未读的公告（info/warning）：前端首屏就绪后弹一次，**不锁启动**。
            # 异常状态预警（critical）不在这里 —— 见 prelaunch_alerts()。
            "announcements": list(self._announcements),
            # 关键文件被反复删掉（疑似杀毒软件）→ 前端弹窗建议加白名单（用户 2026-10-01 要求）。
            # 只读、轻量（十来次存在性判断），不在这里触发任何补齐动作。
            "file_watchdog": self._file_watchdog(),
            # 杀毒软件：Defender 处置过哪些**相关**文件 + 白名单缺不缺（2026-10-04 加）。
            # ⚠️ 这里**只读缓存**（`_antivirus_snapshot` 不跑 PowerShell）—— 真正的检测由前端
            # 在启动页异步调一次 `antivirus_check()`。一条 Defender 查询要 1~3 秒，挂在
            # 每次 state 刷新上会让"打开管理器"明显卡住（用户对启动慢很敏感）。
            "antivirus": self._antivirus_snapshot(),
            # 「锁定所有路径」（2026-12-13）：界面据此把路径栏与「锁定内置 XXMI」置灰，
            # 并把每个框**显示成程序算的默认值**（= 灰着也要看得见它现在是哪个路径）。
            "paths_locked": uc_settings.is_autopath_locked(self.config),
            "locked_path_keys": list(uc_settings.AUTOPATH_REJECTED_KEYS + uc_settings.AUTOPATH_PATH_KEYS),
            "path_defaults": self.config.path_defaults(),
        }
        self._report_startup_timeline_once(payload)
        return payload

    def autodetect_paths(self) -> dict[str, Any]:
        """**自动检测外部程序路径并回填配置**（只回填当前为空的字段）。

        0.9.5 有「自动检测 XXMI」按钮，另外每次刷新状态时还会静默回填这三个路径框；
        换代到 Vue 之后这条丢了（grep detected_ 在现前端 0 命中）⇒ 路径框一直空着。
        现在收进后端统一做（前端不该拼路径），判据在用例层 autodetect_fill。
        """
        from ... import config as _cfg

        # 路径锁定（2026-12-13）：全由程序算，界面不许回填 —— 否则按钮看着能点、点了没反应。
        if uc_settings.is_autopath_locked(self.config):
            return {"ok": True, "filled": {}, "skipped": {}, "locked": True,
                    "message": msg("settings.autopath_detect_locked")}

        detected = {
            "xxmi_launcher": _cfg.auto_detect_xxmi(refresh=True),
            "migoto_loader": _cfg.auto_detect_migoto_loader(refresh=True),
            "official_launcher": _cfg.auto_detect_official_launcher(refresh=True),
            "game_exe": _cfg.auto_detect_game_exe(refresh=True),
            "secondary_motion_dir": _cfg.auto_detect_secondary_motion(),
        }
        current = {key: getattr(self.config, key, "") for key in detected}
        filled, skipped = uc_state.autodetect_fill(detected, current)
        for key, value in filled.items():
            setattr(self.config, key, value)
        try:
            self.config.normalize_blank_paths()
        except Exception:  # noqa: BLE001
            pass
        if filled:
            try:
                self.config.save()
            except Exception as exc:  # noqa: BLE001
                return {"ok": False, "message": msg("settings.detected_path_save_failed", error=exc),
                        "filled": filled, "skipped": skipped}
        return {"ok": True, "filled": filled, "skipped": skipped,
                "message": uc_state.autodetect_message(filled)}

    def save_config(self, data: dict[str, Any]) -> dict[str, Any]:
        """保存配置：**校验 → 迁移 → 落盘 → 广播**（顺序与判据在 usecases/session/settings.py）。"""
        plan = uc_settings.save_plan(self.config, data)
        self._invalidate_mods()
        for key, value in plan.accepted.items():
            setattr(self.config, key, value)
        for step in plan.steps:
            getattr(self, "_save_step_" + step)()
        payload: dict[str, Any] = {"ok": True, "config": self.config.to_dict()}
        # 「锁定所有路径」被拨动 ⇒ 立刻覆盖路径并重铺（不靠"下次保存"才生效）；
        # 被锁挡下来的键要告诉界面"这次没采纳"，而不是静默忽略。
        if uc_settings.autopath_keys(plan.accepted):
            for step in uc_settings.AUTOPATH_STEPS:
                getattr(self, "_save_step_" + step)()
            for follow_up in uc_settings.AUTOPATH_FOLLOW_UPS:
                getattr(self, "_after_save_" + follow_up)(plan, payload)
        if plan.locked:
            payload["locked"] = list(plan.locked)
            payload["message"] = msg("settings.autopath_locked", count=len(plan.locked))
        for follow_up in plan.follow_ups:
            getattr(self, "_after_save_" + follow_up)(plan, payload)
        return payload

    # ── 保存的步骤与广播（顺序见用例层 SAVE_STEPS / FOLLOW_UPS）──────────────

    def _save_step_normalize_blank_paths(self) -> None:
        """留空 = 自动：空串不能原样留着（resolve_path("") 会解析成数据根本身）。"""
        self.config.normalize_blank_paths()

    def _save_step_autofill(self) -> None:
        self.config.autofill(deep=False)

    def _save_step_ensure_dirs(self) -> None:
        self.config.ensure_dirs()

    def _save_step_path_lock(self) -> None:
        """「锁定所有路径」：路径覆盖成程序算的那份（判据在 usecases/config/paths.py）。"""
        if not uc_settings.is_autopath_locked(self.config):
            return
        changed = self.config.apply_autopath()
        if changed:
            self.session_ports.observe.log(uc_settings.autopath_message(True, changed))

    def _save_step_save(self) -> None:
        self.config.save()

    def _after_save_fastnet(self, plan: Any, payload: dict[str, Any]) -> None:
        """改了代理/加速偏好要**立刻生效**（不然用户填完还得重启才走代理）。"""
        try:
            from ... import fastnet

            fastnet.set_policy(getattr(self.config, "download_boost", "auto"))
            fastnet.set_line_mode(getattr(self.config, "download_line", "auto"))
            fastnet.set_mirror_bypass_proxy(bool(getattr(self.config, "download_mirror_bypass_proxy", True)))
            fastnet.set_proxy(getattr(self.config, "download_proxy", ""))
        except Exception:  # noqa: BLE001
            pass

    def _after_save_restage(self, plan: Any, payload: dict[str, Any]) -> None:
        """「皮肤 Mod」总开关被改到 ⇒ 立刻重铺 staging（关掉就是一个皮肤都不加载）。"""
        try:
            staged = self.prepare()
        except Exception as exc:  # noqa: BLE001 - 重铺失败不该让"保存"整体失败
            self.session_ports.observe.log(f"总开关已保存，但重铺 staging 失败: {exc}")
            return
        # ⚠️ prepare() **成功时不返回 ok** ⇒ 判据是"没有明确的 False"，不是"有 True"。
        payload["staged"] = staged.get("ok") is not False
        payload["stage_message"] = uc_settings.restage_message(self.config, staged)

    def _after_save_ui_api(self, plan: Any, payload: dict[str, Any]) -> None:
        """本机 Web 服务的开关/端口改到 ⇒ 立刻启停（失败只报一句，保存本身照旧成功）。"""
        if uc_settings.ui_api_state(self.config) == plan.ui_before:
            return
        payload["ui_api"] = self._apply_ui_api()

    def _apply_ui_api(self) -> dict[str, Any]:
        """按当前配置启动 / 停止本机 Web 服务（UI 自动化），开关一改立刻生效。

        用户 2026-11-28：「那个 api 接口要留个开关，默认关闭」—— 关掉时必须真的 stop()，
        否则端口还开着。
        """
        from ... import launcher as _launcher
        from ... import ui_automation

        action = uc_settings.ui_api_action(bool(getattr(self.config, "ui_api_enabled", False)))
        try:
            ui_automation.stop()
            if action == "stop":
                _launcher._append_log(self.config, "本机 Web 服务（UI 自动化）已关闭")
                return {"ok": True, "running": False}
            result = ui_automation.start(
                self.config,
                log=self.session_ports.observe.log,
                port=int(getattr(self.config, "ui_api_port", 0) or 0),
            )
            return result if isinstance(result, dict) else {"ok": True}
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"切换本机 Web 服务失败: {exc}", level="WARN")
            return {"ok": False, "message": str(exc)}

    def ensure_initialized(self) -> dict[str, Any]:
        """手动跑一次文件层初始化自检（不含注入库；一键启动请用 prepare_launch）。"""
        from ... import initialize

        launcher._append_log(self.config, "初始化自检 requested from UI")
        report = initialize.ensure_all(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )
        return report

    # ------------------------------------------------------------------
    # 组件版本 / 更新
    # ------------------------------------------------------------------

    def component_versions(self) -> dict[str, Any]:
        from ... import updates

        return updates.component_versions(self.config)

    # ------------------------------------------------------------------
    # 程序自身版本 / 自我更新（右上角的更新检测）
    # ------------------------------------------------------------------

    def get_app_info(self) -> dict[str, Any]:
        from ... import edition
        from ...version import REPO_URL, WINDOW_TITLE

        return {
            "version": selfupdate.current_version(),
            "edition": edition.current(),
            "edition_label": edition.label(),
            "title": WINDOW_TITLE,
            "repo": REPO_URL,
            "frozen": selfupdate.is_frozen(),
            "exe": str(selfupdate.executable_path() or ""),
        }

    # ------------------------------------------------------------------
    # 设置 → Web 服务 / 调试 / 关于（2026-11-28 用户要求，参考 MaaEnd）
    # ------------------------------------------------------------------

    def ui_api_status(self) -> dict[str, Any]:
        """设置 → Web 服务：开关、运行状态、地址与 token 文件位置。"""
        from ... import ui_automation

        info = dict(ui_automation.endpoint_info(self.config))
        info["enabled"] = bool(getattr(self.config, "ui_api_enabled", False))
        info["configured_port"] = int(getattr(self.config, "ui_api_port", 0) or 0)
        return info

    def debug_info(self) -> dict[str, Any]:
        """设置 → 调试 / 关于：运行环境与关键路径（只读，失败项留空）。"""
        import platform
        import sys as _sys

        from ... import edition
        from ... import ui_automation
        from ...version import __version__

        webview_version = ""
        try:
            import webview as _webview

            webview_version = str(getattr(_webview, "__version__", "") or "")
        except Exception:  # noqa: BLE001
            pass
        api_info = dict(ui_automation.endpoint_info(self.config))
        return {
            "version": __version__,
            "edition": edition.current(),
            "edition_label": edition.label(),
            "frozen": selfupdate.is_frozen(),
            "exe": str(selfupdate.executable_path() or ""),
            "data_root": str(self.config.base_dir),
            "config": str(getattr(self.config, "_config_path", "") or ""),
            "logs": str(self.config.runtime_path / "logs"),
            "os": platform.platform(),
            "arch": platform.machine(),
            "python": _sys.version.split()[0],
            "webview": webview_version,
            "ui_api": api_info,
        }

    # ------------------------------------------------------------------
    # 下载加速 / 线路（按需临时启用，用完即放；见 fastnet）
    # ------------------------------------------------------------------
