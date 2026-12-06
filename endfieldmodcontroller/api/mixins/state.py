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


class StateMixin:
    """首屏状态包、配置读写、缓存代次与预热。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _warm_up(self) -> None:
        """后台预热：全盘探测 + 清理上次自更新残留。**别把重活挪回 __init__。**"""
        # ★★ **抢在"界面就绪"之前先把 Mod 库扫一遍**（2026-10-07 用户实测反馈：
        #    「打开管理器后，Mod 库列表要等一会才显示出来」）。
        #    本函数其余部分都要先等 `ui_ready`（最多 15 秒）才动，而这一段**不等** ——
        #    它与"创建窗口 + WebView2 加载前端 + 前端 JS 起来"并行跑（本机实测扫一遍
        #    13 GB / 36 个 Mod 约 0.25 秒，但大盘库是秒级），等首屏那次 `get_state()`
        #    进来时 `_mods_cache` 已经填好 ⇒ 列表直接出来，不用再等。
        #    只读扫描，失败静默；与首屏同时想要结果时由 `_mods_lock` 串起来。
        #    ⚠️ **整段零写盘**（2026-10-07）：预热只是"省时间"，失败也无害（首屏那次
        #    `get_state()` 会自己扫一遍，真要出问题会在那里暴露）。而写日志会打乱
        #    "清空 launch.log"这类动作的时序 —— 构建连挂三轮的 `test_launch_log_read_and_clear`
        #    抓到的就是"清完立刻又被写回一行"。
        try:
            _started = time.perf_counter()
            self._mods()
            _spent = time.perf_counter() - _started
            if _spent >= 5.0:
                # 只有**特别慢**才留痕（这时"首屏为什么慢"需要解释）；正常不写、不刷日志。
                # 注意：这里仍走 `_append_log`，但 5 秒阈值意味着测试与日常都不会触发。
                launcher._append_log(
                    self.config, f"预热: Mod 库扫描用了 {_spent:.1f} 秒")
        except Exception:  # noqa: BLE001 - 预热失败静默（见上）
            pass
        self._ui_ready.wait(timeout=15)
        try:
            if self.config.autofill(deep=True):
                try:
                    self.config.save()
                except OSError:
                    pass
        except Exception as exc:  # noqa: BLE001
            try:
                launcher._append_log(self.config, f"后台探测失败: {exc}")
            except Exception:  # noqa: BLE001
                pass
        # 上次自我更新留下的 .old/.new/vbs 残留，启动时清掉
        try:
            removed = selfupdate.cleanup_stale(self.config)
            if removed:
                launcher._append_log(self.config, f"清理上次更新残留: {', '.join(removed)}")
        except Exception:  # noqa: BLE001
            pass
        # 角色表：先接上"运行时更新版"（有就用），再在后台**非阻塞**地跟官网对一次
        # （用户 2026-09-30 要求：「管理器要带最新角色名…每次启动后非阻塞检查」）。
        # 24 小时内不重复请求；失败静默、绝不影响启动、更不会拖慢首屏。
        try:
            from ... import character_sync, core

            core.set_characters_override(character_sync.latest_path(self.config))
            report = character_sync.sync(
                self.config,
                log=lambda message: launcher._append_log(self.config, message),
            )
            if report.get("changed"):
                launcher._append_log(
                    self.config,
                    f"角色表已更新：新增 {len(report.get('added') or [])} 位，"
                    f"当前共 {report.get('local_count')} 位（来源：官网）",
                )
        except Exception as exc:  # noqa: BLE001
            try:
                launcher._append_log(self.config, f"角色表检查跳过: {exc}")
            except Exception:  # noqa: BLE001
                pass
        # 乳摇（SBM）角色参数：上游 Release 停在 v2.3.5（19 条，**没有提弗洛斯**），
        # 而仓库 main 已有 20 条。用户 2026-10-01 要求：「**在作者改之前，mod 管理器自行
        # 拉取新的参数文件**」。同样后台跑、24 小时节流、失败静默，而且**只补缺失的角色**
        # （不覆盖用户调过的幅度/频率），来源可用 config.sbm_data_source 指向自己的 fork。
        try:
            from ... import sbm_data_sync

            report = sbm_data_sync.sync(
                self.config,
                log=lambda message: launcher._append_log(self.config, message),
            )
            if report.get("changed"):
                names = "、".join(str(x) for x in (report.get("added") or [])[:6])
                launcher._append_log(
                    self.config,
                    f"乳摇角色数据已补充：新增 {len(report.get('added') or [])} 个角色"
                    f"（{names}），来源 {report.get('repo')}@{report.get('ref')}",
                )
        except Exception as exc:  # noqa: BLE001
            try:
                launcher._append_log(self.config, f"乳摇数据检查跳过: {exc}")
            except Exception:  # noqa: BLE001
                pass
        # Mod 备份仓（用户 2026-10-01 要求）：「在根目录下放一个文件夹做 mod 备份，
        # 这个文件夹只增不减，**只要见到新 mod，就（改成纯备份后）整份复制进去**」。
        # 放在预热线程里 = 不卡首屏；逐个 Mod 打包、失败只记一笔（大库第一次会跑一会儿，
        # 但界面全程可用）。已经有备份的 Mod 会直接跳过，所以之后的启动是毫秒级。
        try:
            self._backup_new_mods(log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            try:
                launcher._append_log(self.config, f"Mod 备份跳过: {exc}")
            except Exception:  # noqa: BLE001
                pass
        # 公告 / 异常状态预警：仓库里的 alerts.json（走 api.github.com，失败静默、不吃启动时间）。
        # 这里只取**未读公告**（info/warning，弹一次、不锁启动）；critical 留给点「一键启动」时
        # 由 prelaunch_alerts() 现拉现弹（每次都弹 + 强制停留）。
        try:
            from ... import alerts

            overview = alerts.overview(
                self.config,
                log=lambda message: launcher._append_log(self.config, message),
            )
            self._announcements = list(overview.get("announcements") or [])
            critical = list(overview.get("critical") or [])
            if self._announcements or critical:
                launcher._append_log(
                    self.config,
                    f"公告检查：未读公告 {len(self._announcements)} 条"
                    + (f"，异常状态预警 {len(critical)} 条（点「一键启动」时会强制确认）" if critical else ""),
                )
        except Exception as exc:  # noqa: BLE001
            try:
                launcher._append_log(self.config, f"公告检查跳过: {exc}")
            except Exception:  # noqa: BLE001
                pass
        # 文件守护：记下"关键文件这次在不在"（**每次启动只采样一次**）。连续几次启动都缺
        # 就说明是被反复删掉的（多半是杀毒软件隔离），由 get_state 带给前端弹窗提醒。
        # 纯存在性检查、毫秒级、不下载任何东西 —— 绝不拖慢启动。
        try:
            from ... import filewatch

            report = filewatch.scan(
                self.config,
                log=lambda message: launcher._append_log(self.config, message),
            )
            if not report.get("alert"):
                launcher._append_log(
                    self.config, f"文件守护: 盯了 {report.get('checked', 0)} 个关键文件，这次都在"
                )
        except Exception as exc:  # noqa: BLE001
            try:
                launcher._append_log(self.config, f"文件守护跳过: {exc}")
            except Exception:  # noqa: BLE001
                pass
        # 商城索引：**程序一启动就在后台刷新**（用户 2026-11-07：「索引要自动刷新，点开 mod
        # 管理器就可以开始刷新」）。放在预热最后：它只发起线程、不等待，商城页轮询的是同一份
        # `_store_task` ⇒ **自动刷新与点「刷新索引」看到的是同一条状态行**。
        try:
            self._warm_up_store_index()
        except Exception as exc:  # noqa: BLE001 —— 商城索引不该影响启动
            try:
                launcher._append_log(self.config, f"商城索引自动刷新跳过: {exc}")
            except Exception:  # noqa: BLE001
                pass
        self._warm_done = True
        # 首屏如果「举手」过（本管理器版本缓存过期），到这里才真的联网：
        # 预热本来就是后台、不挡界面；早于这里发起会把首屏拖成"加载页不动"。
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
        """Mod 列表（带缓存）。**并发安全 + 不许写回过期结果**。

        预热线程会在"界面就绪之前"先扫一次（用户要求首屏直接出列表），于是会有
        "预热正在扫、同时有人 invalidate"的窗口：若不管它，预热那次扫出来的**旧列表**
        会盖在 invalidate 之后 ⇒ 用户看到的是加 Mod 之前的状态。
        代次号（`_mods_gen`）就是干这个的：扫描期间代次变了 ⇒ 结果作废、重扫。
        """
        while True:
            if self._mods_cache is not None:
                return self._mods_cache
            with self._mods_lock:
                if self._mods_cache is not None:
                    return self._mods_cache
                generation = self._mods_generation()
                result = core.scan_library(
                    self.config.library_path, self.config.staging_mods_path)
                if generation != self._mods_generation():
                    continue          # 扫描期间被 invalidate ⇒ 这份结果已经过期，重来
                self._mods_cache = result
                return result

    def _invalidate_mods(self) -> None:
        """只让 Mod 列表缓存失效。

        **绝不能在这里清 `self._dep_task`** —— 那是下载任务的进度状态，跟 Mod 列表
        没有关系。而本方法会在重新扫描 / 收编手动 Mod / 确认角色归属时被调用，
        用户「切到别的页面」就会触发扫描 → 任务状态被清成 None → 正在跑的下载线程
        下一句访问 `self._dep_task[...]` 直接崩掉，界面上看起来就是"切个页面下载就
        从头再来"。下载任务的清理交给它自己（worker 的 finally）。
        """
        self._mods_cache = None
        self._bump_mods_generation()   # 让"正在进行的那次扫描"的结果作废（见 `_mods`）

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

        ⚠️ **这里绝不发网络请求**（2026-11-05）：它被 `get_state()` 调用，而 `get_state()`
        跑在 GUI 线程上、又是加载页等待的对象。只用磁盘缓存，过期就交给预热线程收尾时刷新
        —— 详见 `_request_update_refresh()` 的说明。
        """
        from ...version import REPO_URL, __version__

        exe = selfupdate.executable_path()
        entry: dict[str, Any] = {
            "display": "EndfieldModController（本管理器）",
            "source": REPO_URL,
            "install_dir": str(exe or "源码运行模式"),
            "present": True,
            "required": True,
            "needed": False,
            "enabled": True,
            "version": __version__,
            "status": f"v{__version__}",
            "is_app": True,
        }
        try:
            info = selfupdate.peek_cache(self.config)
            if info.get("stale"):
                # 缓存过期 / 没有 ⇒ 先给个诚实的状态，刷新交给预热收尾（不阻塞首屏）
                self._request_update_refresh()
            latest = str(info.get("latest") or "")
            entry["latest"] = latest
            entry["update_available"] = bool(info.get("update_available"))
            if info.get("error"):
                entry["status"] = f"v{__version__}（检查失败：{info['error'][:40]}）"
            elif info.get("update_available"):
                entry["status"] = f"v{__version__} → v{latest} 可更新"
                entry["needed"] = True
            elif latest:
                entry["status"] = f"v{__version__} 已是最新"
        except Exception as exc:  # noqa: BLE001
            entry["status"] = f"v{__version__}（检查失败：{exc}）"
        return entry

    # ------------------------------------------------------------------
    # state and config
    # ------------------------------------------------------------------

    def get_config(self) -> dict[str, Any]:
        return self.config.to_dict()

    def first_run_state(self) -> dict[str, Any]:
        """判断"还没初始化"并给前端一段说明。

        用户 2026-10-01 要求：「第一次启动的时候要在启动后弹个弹窗，说明第一次未初始化，
        终末地启动可能失败，再次点击一键启动即可」。

        判据：三个内置组件里**任何一个没装**（或控制器产物没生成）就算未初始化。
        """
        from ... import runtime_deps

        try:
            report = runtime_deps.builtin_report(self.config)
        except Exception:  # noqa: BLE001
            report = {}
        missing = [key for key, item in (report or {}).items() if not item.get("present")]
        # ★ `required` 缺失（XXMI / XXMI-Libs / EFMI）—— 前端点「一键启动」前先看它：
        #   有就直接跳到「下载」页（2026-11-28 用户要求「要安装应该调到下载安装」），
        #   而不是把缺组件的启动请求丢给后端、让界面停在"正在启动…"里等下载。
        #   Poser 是可选插件（required=False），不进这个清单。
        missing_required = [key for key, item in (report or {}).items()
                            if item.get("required") and not item.get("present")]
        controller_ready = (self.config.controller_dir / "controller.ini").is_file()
        return {
            "first_run": bool(missing) or not controller_ready,
            "missing_components": missing,
            "missing_required": missing_required,
            # 用户 2026-10-01 要求：首次不要直接推"一键启动"，而是先问要不要引导。
            "onboarding_done": bool(getattr(self.config, "onboarding_done", False)),
        }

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
        """总闸开着 ⇒ 依赖它的那几个开关必须落成"关"（**纠正配置里的不一致**）。

        用户 2026-10-13 实测反馈：「现在还是聚合面板和禁用 reshade 都开，**只要禁用 reshade
        开了，那几个都被关**」。

        为什么配置会不一致：老版本里总闸默认关、统一管理器默认开 ⇒ 用户在老版本里攒下的
        `config.json` 升级后就是"两个都为真"；而 `set_reshade_disabled()` 只在用户**点它的
        那一刻**收敛那几个开关，配置自己不会回头纠正 ⇒ 界面就一直显示成两个都开着
        （底座实际不注入，但看着自相矛盾，也让人以为开关是假的）。

        幂等：一致时什么都不做、**不写盘**；返回这次被纠正的键（顺便记一条日志）。
        """
        if not bool(getattr(self.config, "reshade_disabled", False)):
            return []
        changed: list[str] = []
        for key in self.MASTER_SWITCH_DEPENDENTS:
            if bool(getattr(self.config, key, False)):
                setattr(self.config, key, False)
                changed.append(key)
        if not changed:
            return []
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001 —— 收敛失败不该让界面打不开
            launcher._append_log(self.config, f"总闸一致性收敛写配置失败: {exc}")
            return changed
        launcher._append_log(
            self.config,
            "「禁用所有 ReShade 注入」开着 → 已把依赖它的开关收敛为关：" + "、".join(changed),
        )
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
        from ... import desktop_root, diagnostics, poser, secondary_motion

        # 留痕：用来判断前端是否真的完成了初始化（界面空白时先看这几行有没有）
        diagnostics.log_event(self.config, "UI 调用 get_state()", category="ui")
        mods = self._mods()
        mods_payload = [m.to_dict(include_actions=False) for m in mods]
        # **不扫盘**：本方法跑在 GUI 线程上，扫盘会把窗口渲染一起冻住（详见
        # reshade_integration.detect_game_dir 的注释）。从零启动时这里返回 None，
        # 后台预热完成后前端会自动再刷一次，那时就能经 official_launcher 推断出来。
        game_dir = reshade_integration.detect_game_dir(self.config, allow_scan=False)
        render_api = reshade_integration.detect_render_api(game_dir) if game_dir is not None else "unknown"
        payload: dict[str, Any] = {
            "config": self.config.to_dict(),
            # 版本形态（前端据此灰掉 ReShade 相关开关）：Lite 恒为"轻量版不含 ReShade"。
            "edition": edition.current(),
            "reshade_forced_disabled": edition.is_lite(),
            # **主路径**（= 程序所在目录 = config.json / runtime / library 的基准）。
            # 设置页第一项显示它：用户把程序目录改名/搬走后，一眼就能看出程序认的是哪个
            # 目录（2026-10-02 群反馈：「我把主路径改了文件名，然后他没识别出来」）。
            "data_root": str(self.config.base_dir),
            "mods": mods_payload,
            "dependency_report": self._dependency_report(),
            "render_api": render_api,
            "controller_ready": (self.config.controller_dir / "controller.ini").is_file(),
            # 统一面板的现状（前端用它显示「整合 Mod 快捷键」滑块是否真的生效）。
            # 2026-11-29：载体可能是外部覆盖层 / ReShade addon / 关闭，判据统一在
            # `_panel_status_for_ui`（单一实现，别在这儿另写一套）。
            "hotkey_panel": self._panel_status_for_ui(),
            # Mod 备份仓现状（设置页显示"备份了几个、占多大、还差几个"）
            "mod_backup": self.mod_backup_status(),
            "reshade_addon_ready": (self.config.dlss5_path / reshade_integration.ADDON_NAME).is_file(),
            # 这三个探测**读缓存**，不在这里触发全盘扫描（否则加载页会被卡住十几秒）；
            # 缓存由后台预热线程填好，前端看到 warming=True 时会再刷新一次。
            # 有"已下载但没安装"的更新包时，前端启动后会问用户要不要现在装
            "pending_update": self.pending_update(),
            # 未初始化（组件没装齐/控制器没生成）时，前端启动后弹窗说明"再点一次一键启动"
            "first_run": self.first_run_state(),
            # 「程序放在桌面运行」提醒（用户 2026-10-26）：只做路径判断，不扫盘。
            "desktop_root": desktop_root.report(self.config),
            "warming": not self._warm_done,
            # ★ **一键启动当前走到哪一步**（2026-10-07 用户要求："启动到扫除mod还是很慢，
            #   要是要时间就显示加载页面"）。纯展示：没在启动时是空 dict。
            #   启动链上有几处天然要花时间（随包资产校验、重建几 GB 的 Mods 目录、净化游戏目录），
            #   以前界面只显示按钮文字「正在启动…」，用户分不清"在干活"还是"卡死了"。
            "launch_stage": launcher.current_launch_stage(),
            "detected_xxmi": cached_detect("xxmi"),
            "detected_migoto_loader": cached_detect("migoto"),
            "detected_official_launcher": cached_detect("launcher"),
            "dlss5_status": launcher.dlss5_injection_status(self.config),
            "component_addon_status": {
                "status": launcher.component_addon_status(self.config),
                "config": {
                    "dlss5_addon_enabled": bool(getattr(self.config, "dlss5_addon_enabled", True)),
                    "firstperson_addon_enabled": bool(getattr(self.config, "firstperson_addon_enabled", True)),
                    # ⚠️⚠️ **这一段是前端唯一能读到它们的路径**（`store.state.component_addon_status.config`）。
                    #   2026-10-06 我连着改错两次，最后是**真调 `get_state()` 打出来看**才发现：
                    #   这里以前是**硬编码两个键**的，而 `api.component_addon_status()` 是
                    #   **另一个同名方法**（前端根本不读它）⇒ 字段加在那里等于没加 ⇒
                    #   40 系那一行仍然是灰的。**判断字段落在哪一层，必须用真实调用验证。**
                },
            },
            "secondary_motion_status": secondary_motion.status(self.config),
            # Endfield Poser（摆姿 / MMD 播放插件）：状态 + 它自带摆姿页的只读状态
            # ⚠️⚠️ **绝不能带 `include_web=True`**（2026-10-07 实测定位）：get_state 跑在
            #   GUI 线程上，而 Poser 的本地 HTTP 探测（`127.0.0.1:18923`）在 Poser 没运行时
            #   **不是立刻被拒、而是等满 `poser.WEB_TIMEOUT`(1.5s) 超时** ⇒ cProfile 显示
            #   get_state 每次 1.6 秒里 **1.515 秒全在 socket.connect 上**。前端启动阶段是
            #   密集调 get_state 的（见过 1 秒内 5 次），于是整个界面都发滞。
            #   Poser 的 Web UI 现状改由专门接口 `poser_status()` 按需取。
            "poser_status": poser.status(self.config, include_web=False),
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
        }
        self._report_startup_timeline_once(payload)
        return payload

    def autodetect_paths(self) -> dict[str, Any]:
        """**自动检测外部程序路径并回填配置**（2026-10-03 补回归）。

        0.9.5 有「自动检测 XXMI」按钮，另外每次刷新状态时还会**静默回填**
        `detected_xxmi / detected_migoto_loader / detected_official_launcher`
        （旧 `app.js:1474-1491` + `asStoredPath`）。换代到 Vue 之后这两条全丢了
        （`grep detected_` 在现前端 **0 命中**）⇒ 即使内置了 XXMI，那三个路径框也会一直空着。

        现在把这件事收进后端统一做（前端不该拼路径）：
          * 依次调用 `config.auto_detect_*`（它们各自"工作区内嵌优先、再退外部安装"）；
          * 只回填**当前为空**的字段 —— 不覆盖用户显式填过的路径；
          * 存进 config 后 `save()`（写盘时会按 `save_config` 同一套规则做相对化/归一化）。
        """
        from ... import config as _cfg

        detected = {
            "xxmi_launcher": _cfg.auto_detect_xxmi(refresh=True),
            "migoto_loader": _cfg.auto_detect_migoto_loader(refresh=True),
            "official_launcher": _cfg.auto_detect_official_launcher(refresh=True),
            "game_exe": _cfg.auto_detect_game_dir(refresh=True),
            "secondary_motion_dir": _cfg.auto_detect_secondary_motion(),
        }
        filled: dict[str, str] = {}
        skipped: dict[str, str] = {}
        for key, value in detected.items():
            if not value:
                continue
            if str(getattr(self.config, key, "") or "").strip():
                skipped[key] = value          # 已有值：只报告，不覆盖
            else:
                filled[key] = value
                setattr(self.config, key, value)
        try:
            self.config.normalize_blank_paths()
        except Exception:  # noqa: BLE001
            pass
        if filled:
            try:
                self.config.save()
            except Exception as exc:  # noqa: BLE001
                return {"ok": False, "message": f"检测到了路径但写配置失败：{exc}",
                        "filled": filled, "skipped": skipped}
        return {"ok": True, "filled": filled, "skipped": skipped,
                "message": ("已回填 " + "、".join(filled) if filled
                            else "没有发现需要回填的空路径")}

    def save_config(self, data: dict[str, Any]) -> dict[str, Any]:
        self._invalidate_mods()
        # 本机 Web 服务（UI 自动化）的开关/端口可能被这次保存改到 —— 先记旧值，
        # 写完配置再对比并立刻启停（不然要重启程序才生效）。
        ui_before = (bool(getattr(self.config, "ui_api_enabled", False)),
                     int(getattr(self.config, "ui_api_port", 0) or 0))
        known = set(self.config.to_dict().keys())
        for key, value in data.items():
            if key in known:
                setattr(self.config, key, value)
        # **「留空 = 自动」必须真的成立**（用户 2026-10-02：「全部放开吧」）：
        # 空串不能原样留着 —— `resolve_path("")` 会解析成**数据根本身**（`dlss5_dir` 空了，
        # `dlss5_path` 就变成数据根，DLSS5 直接失效）。先按默认值回填，再让 `autofill`
        # 把能自动推导的（内置 XXMI / ReShade 底座 / 乳摇 / Poser）补上，最后把补好的
        # 值一起返回给前端回显 —— 用户看到的就是"清空后它自己填回该有的样子"。
        self.config.normalize_blank_paths()
        self.config.autofill(deep=False)
        self.config.ensure_dirs()
        self.config.save()
        # 改了代理/加速偏好要**立刻生效**（不然用户填完还得重启才走代理）
        try:
            from ... import fastnet

            fastnet.set_policy(getattr(self.config, "download_boost", "auto"))
            fastnet.set_line_mode(getattr(self.config, "download_line", "auto"))
            fastnet.set_proxy(getattr(self.config, "download_proxy", ""))
        except Exception:  # noqa: BLE001
            pass
        # ★★ **「皮肤 Mod」总开关被改到 ⇒ 立刻重铺 staging**（2026-10-06）。
        #    「关掉总开关 = 一个皮肤都不加载」这个语义本来是成立的
        #    （`config.effective_selected_mods` 返回空 ⇒ `stage_and_prepare` 走 `_stage_empty`
        #    清空 `Mods\`），但**那只在跑过一次重铺之后才发生**；而拨开关只走本方法、只改配置
        #    ⇒ 用户看到的是"关了但 Mod 还在"（实测：关掉后 `Mods\` 仍有 22 个目录，
        #    手动跑一次 `prepare()` 才降到 2 个）。
        #    这里顺手重铺一次：`prepare()` 用 `effective_selected_mods`（此刻是空）⇒ 直接清空，
        #    而且是纯本地文件操作、可逆，**不碰运行时资产**（那正是"卡一下"的来源）。
        efmi_toggled = "efmi_injection" in data
        staged: dict[str, Any] | None = None
        if efmi_toggled:
            try:
                staged = self.prepare()
            except Exception as exc:  # noqa: BLE001 - 重铺失败不该让"保存"整体失败
                launcher._append_log(self.config, f"总开关已保存，但重铺 staging 失败: {exc}")
        # 本机 Web 服务的开关/端口改到 ⇒ 立刻启停（失败只报一句，保存本身照旧成功）。
        ui_after = (bool(getattr(self.config, "ui_api_enabled", False)),
                    int(getattr(self.config, "ui_api_port", 0) or 0))
        ui_result: dict[str, Any] | None = None
        if ui_after != ui_before:
            ui_result = self._apply_ui_api()
        payload: dict[str, Any] = {"ok": True, "config": self.config.to_dict()}
        if ui_result is not None:
            payload["ui_api"] = ui_result
        if staged is not None:
            # ⚠️ prepare() **成功时不返回 ok**（成功就是那一堆字段；失败才给
            #    ok: False + message）⇒ 判据是"没有明确的 False"，不是"有 True"。
            payload["staged"] = staged.get("ok") is not False
            payload["stage_message"] = (
                "皮肤 Mod 已全部关闭（Mods 目录已清空）" if not self.config.efmi_injection
                else f"皮肤 Mod 已恢复加载（{len(self.config.effective_selected_mods)} 个）"
            )
        return payload

    def _apply_ui_api(self) -> dict[str, Any]:
        """按当前配置启动 / 停止本机 Web 服务（UI 自动化），返回给前端的状态。

        用户 2026-11-28：「那个 api 接口要留个开关，默认关闭」——开关一改就立刻生效，
        不让用户重启程序（关掉时必须真的 `stop()`，否则端口还开着）。
        """
        from ... import launcher as _launcher
        from ... import ui_automation

        try:
            ui_automation.stop()
            if not bool(getattr(self.config, "ui_api_enabled", False)):
                _launcher._append_log(self.config, "本机 Web 服务（UI 自动化）已关闭")
                return {"ok": True, "running": False}
            result = ui_automation.start(
                self.config,
                log=lambda message: _launcher._append_log(self.config, message),
                port=int(getattr(self.config, "ui_api_port", 0) or 0),
            )
            return result if isinstance(result, dict) else {"ok": True}
        except Exception as exc:  # noqa: BLE001
            _launcher._append_log(self.config, f"WARN 切换本机 Web 服务失败: {exc}")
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
