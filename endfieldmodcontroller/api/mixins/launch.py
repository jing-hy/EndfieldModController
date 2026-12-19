# SPDX-License-Identifier: AGPL-3.0-only
"""启动入口：预览、真实启动、官方 GUI、强制关闭与运行态查询。

这一层只剩**适配**：洗参数 → 调 `usecases/session/preflight.py` → 把结果映射回 js_api 形状。
"一键启动按什么顺序做哪几步 / 什么条件跳过 / 选择怎么算 / 失败怎么说" 全在预检用例层
（顺序见 LAUNCH_STEPS，文案见同文件常量）；"怎么动手"（调门面、起线程）留在这里。
"""
from __future__ import annotations

import os
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from ... import activation, core, dlss5_fetcher, eff, hot_reload, launcher, runtime_assets
from ...messages import msg
from ...usecases.session import preflight as uc_preflight


class LaunchMixin:
    """启动入口：预览、真实启动、官方 GUI、强制关闭与运行态查询。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def launch_failure_status(self) -> dict[str, Any]:
        """连续启动失败的当前档位（设置页/排查时看，也给测试用）。"""
        from ... import crashwatch

        return crashwatch.strong_repair_status(self.config)

    def _reprepare_in_background(self) -> None:
        """后台重铺 staging 与控制器（见 `set_hotkey_takeover` 里的说明）。

        那个接口必须**立刻返回**（用户 2026-10-06：「这个按钮反应也太慢了吧」），重活丢到
        这里跑；失败只写日志，不打断用户操作。
        """
        log = self.session_ports.observe.log
        try:
            self.prepare()
            log("游戏内 Mod 面板：后台重铺完成")
        except Exception as exc:  # noqa: BLE001
            log(f"游戏内 Mod 面板：后台重铺失败 —— {exc}")

    # ------------------------------------------------------------------
    # library / activation
    # ------------------------------------------------------------------

    def prepare(self, active_ids: list[str] | None = None) -> dict[str, Any]:
        """按当前勾选重铺 staging（生成控制器）。

        选择语义在预检用例层：没传选择时沿用**真正要 stage 的那批**（皮肤总开关关掉时是空，
        免得无参调用把选择清空），而总开关关着时**不覆盖用户勾选**（否则界面上勾选全没了）。
        """
        log = self.session_ports.observe.log
        # ★ 2026-12-13：**铺之前先核"内外混用"**（与一键启动同一判据）。
        #   「生成控制器」是另一个会大量写 Mods 的入口；不先对齐就会出现
        #   "这里生成了一份、游戏读的是另一份"（判据见 usecases/config/staging.py）。
        try:
            # ⚠️ 会话端口只有 observe/state/clock，**没有** files（2026-12-13 现场：
            #    `'SessionPorts' object has no attribute 'files'`，于是每次「生成控制器」
            #    都在这里抛 AttributeError，对齐从来没真正跑过）。动手侧与启动链同一处：
            #    `launcher.align_staging`（判据仍在 `usecases/config/staging.py`）。
            aligned = launcher.align_staging(self.config)
            if aligned.get("changed"):
                log(str(aligned.get("message") or ""))
        except Exception as exc:  # noqa: BLE001 —— 对齐失败不该让"生成控制器"整体失败
            log(f"中转 Mod 目录对齐失败（继续生成控制器）: {exc}", level="WARN")
        active_ids = uc_preflight.prepare_selection(active_ids, self.config.effective_selected_mods)
        # ★ 触摸形变 Mod（EndfieldJiggle）是库里的普通辅助 Mod：这条路上也要保证它被识别进库
        #   （2026-12-12 起**不再代为下载**：缺 sidecar 就归一、旧的本地副本收编，没有就零动作）。
        try:
            core.ensure_touch_mod_in_library(self.config, log=log)
        except Exception as exc:  # noqa: BLE001 —— 可选 Mod，绝不拦生成控制器
            log(f"EndfieldJiggle 识别/收编失败（忽略）: {exc}", level="WARN")
        if not getattr(self.config, "efmi_injection", True):
            log(uc_preflight.PREPARE_SKIN_OFF_LOG)
        # ⚠️ 空列表**照样往下走**：`stage_and_prepare` 对显式空列表会清空 Mods，而"全部激活"
        #    只在 `all_when_empty=True` 时才发生（以前这里"跳过 staging"，上一次的 `MC_*`
        #    留着照样被 EFMI 加载 —— 幽灵 Mod）。
        try:
            result = activation.stage_and_prepare(
                self.config.library_path,
                self.config.staging_mods_path,
                self.config.runtime_path,
                selected_ids=active_ids,
                hotkey_takeover=bool(getattr(self.config, "hotkey_takeover", False)),
                allow_same_character=bool(
                    getattr(self.config, "allow_same_character_mods", False)
                ),
                prefer_internal_dependencies=bool(
                    getattr(self.config, "prefer_internal_dependencies", True)
                ),
                eff_mods_dir=eff.mods_dir(self.config),
                eff_enabled=bool(getattr(self.config, "eff_injection", True)),
            )
        except activation.LibraryGuardError as exc:
            # "不要动用户的 Mod 库"（用户 2026-10-01 硬规则）：转成一句可读的界面提示。
            log(f"已拒绝 staging（保护 Mod 库）: {exc}")
            return {
                "ok": False,
                "message": str(exc),
                "blocked": "library_overlap",
                "patch_count": 0,
                "action_count": 0,
                "controller_dir": str(self.config.controller_dir),
                "reshade_dir": "",
                "user_ini_path": str(self.config.user_ini_path),
                "reshade_addon": "",
            }
        persisted = uc_preflight.persist_selection(
            bool(getattr(self.config, "efmi_injection", True)), active_ids)
        if persisted is not None:
            self.config.selected_mods = persisted
        self.config.save()
        # 依赖的账要写进日志（用户 2026-10-02 要求"去重 + 内外部优先级"）。
        for line in activation.dependency_note(result.get("activation") or {}):
            log(line)
        # ⚠️ 空选择时 `stage_and_prepare` 走 `_stage_empty`，返回字典里**没有** actions_manifest。
        actions = ((result.get("actions_manifest") or {}).get("actions")) or []
        controller_dir = result.get("controller_dir") or str(self.config.controller_dir)
        reshade_info = launcher.prepare_reshade_runtime(self.config, Path(controller_dir))
        log(f"prepare complete: actions={len(actions)} patches={int(result.get('patch_count') or 0)}")
        return {
            "activation": result.get("activation") or {},
            "patch_count": int(result.get("patch_count") or 0),
            "action_count": len(actions),
            "controller_dir": controller_dir,
            "activation_reshade_dir": result.get("reshade_dir") or "",
            "user_ini_path": result.get("user_ini_path") or str(self.config.user_ini_path),
            "reshade_addon": reshade_info.get("addon", ""),
            # 注意：这个键原先在同一个 dict 字面量里出现两次，staging 的结果永远看不到。
            "reshade_dir": reshade_info.get("reshade_dir", ""),
            # Mods 目录里**不是我们生成**的目录（用户手动放的）：一个都不动，只如实上报。
            "kept_manual": list(result.get("kept_manual") or []),
            "skipped_manual_conflict": list(result.get("skipped_manual_conflict") or []),
            "stage_failed": list(result.get("stage_failed") or []),
            "eff_staged_targets": list(result.get("eff_staged_targets") or []),
            "staged": [str(m.get("name") or "") for m in (result.get("mods") or [])],
        }

    def launch_preview(self, start_game: bool = False) -> dict[str, Any]:
        return launcher.launch(self.config, dry_run=True, start_game=start_game)

    def _launch_gate(self) -> Any:
        """启动流程的**互斥闸**（模块级单例，进程内有效）。

        前端在启动期间再次提交（按钮没挡住 / 请求重复送达）就会**各跑一遍完整流程**
        —— 实测"点一次启动"出现 4 个 XXMI Launcher。用**非阻塞**锁：拿不到就如实回一句
        "正在进行中"，不排队（排队反而会让用户点几次就启动几次）。
        """
        lock = getattr(type(self), "_launch_lock", None)
        if lock is None:
            lock = threading.Lock()
            type(self)._launch_lock = lock
        return lock

    def launch(self, start_game: bool = False) -> dict[str, Any]:
        self.session_ports.observe.log(f"launch requested from UI (start_game={start_game})")
        lock = self._launch_gate()
        if not lock.acquire(blocking=False):
            self.session_ports.observe.log(uc_preflight.LAUNCH_DUPLICATE_MESSAGE)
            return {"started": False, "duplicate": True,
                    "message": uc_preflight.LAUNCH_DUPLICATE_MESSAGE}
        try:
            # 面板门禁的起点：**真正下发**才记（preview/dry_run 不算「启动过」）。
            self._launch_intent_at = time.monotonic()
            result = launcher.launch(self.config, dry_run=False, start_game=start_game)
            # XXMI 拉起游戏后会自己退出 —— 把「这一趟拉过它」记下来，供面板门禁使用。
            self._xxmi_launched_at = time.monotonic()
            return result
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"launch failed: {exc}")
            raise
        finally:
            lock.release()

    def launch_game(self) -> dict[str, Any]:
        """Explicitly start the game through XXMI/EFMI (`--nogui --xxmi EFMI`)."""
        self.session_ports.observe.log("launch_game requested from UI")
        lock = self._launch_gate()
        if not lock.acquire(blocking=False):
            self.session_ports.observe.log(uc_preflight.LAUNCH_DUPLICATE_MESSAGE)
            return {"started": False, "duplicate": True,
                    "message": uc_preflight.LAUNCH_DUPLICATE_MESSAGE}
        try:
            self._launch_intent_at = time.monotonic()
            result = launcher.launch(self.config, dry_run=False, start_game=True)
            self._xxmi_launched_at = time.monotonic()
            return result
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"launch_game failed: {exc}")
            raise
        finally:
            lock.release()

    # ------------------------------------------------------------------
    # small utilities
    # ------------------------------------------------------------------

    def force_close_game(self) -> dict[str, Any]:
        """Force-kill a hung Endfield/loader process left behind after closing."""
        log = self.session_ports.observe.log
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        killed: list[str] = []
        errors: list[str] = []
        for image in uc_preflight.FORCE_CLOSE_IMAGES:
            try:
                done = subprocess.run(
                    ["taskkill", "/F", "/IM", image, "/T"],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", creationflags=creationflags,
                )
            except Exception as exc:  # noqa: BLE001
                errors.append(uc_preflight.force_close_error(image, exc))
                continue
            closed, detail = uc_preflight.force_close_outcome(
                done.returncode, done.stdout or done.stderr or "")
            if closed:
                killed.append(image)
            elif detail:
                errors.append(uc_preflight.force_close_error(image, detail))
        result = uc_preflight.force_close_result(killed, errors)
        log(f"force_close_game: killed={killed} errors={errors}")
        return result

    def launch_migoto_loader(self) -> dict[str, Any]:
        """Compatibility entry point: always use the official XXMI GUI now."""
        self.session_ports.observe.log(
            "custom 3DMigoto loader is disabled; opening official XXMI GUI")
        return self._open_official_gui()

    def launch_official_gui(self) -> dict[str, Any]:
        """Open the official XXMI Launcher EFMI GUI without custom injection."""
        self.session_ports.observe.log("official XXMI GUI launch requested from UI")
        return self._open_official_gui()

    def _open_official_gui(self) -> dict[str, Any]:
        """拉起官方 XXMI 界面（两个入口共用一处失败留痕）。"""
        try:
            return launcher.launch_official_gui(self.config)
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"official XXMI GUI launch failed: {exc}")
            raise

    # ------------------------------------------------------------------
    # 即时装卸开关（拨动即生效的注入开关）
    # ------------------------------------------------------------------

    def _persist_injection_switch(
        self, key: str, enabled: bool, result: dict[str, Any]
    ) -> dict[str, Any]:
        """把「拨动即装卸」的结果落进配置（2026-10-03 修「这两个开关关不掉」）。

        现象：后端**确实**执行了卸载/停用，但界面立刻弹回「已开启」—— 因为前端拨完开关必然
        `loadSettings()` 从 config 整份重灌，动作做了、配置没写就被旧值覆盖回来；更糟的是
        `initialize._check_secondary_motion` / `runtime_deps.ensure_poser` 都按配置决定要不要
        注入 ⇒ 下次一键启动照样装回去。

        "要不要写"的判据在预检用例层 persist_decision（动作发生了 / 明确成功 ⇒ 写）。
        """
        plan = uc_preflight.persist_decision(result)
        if not plan.write:
            return plan.result
        setattr(self.config, key, bool(enabled))
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001 - 动作已生效，写盘失败只作提示
            plan.result["warning"] = f"动作已生效，但写配置失败：{exc}"
        plan.result["config"] = {key: bool(enabled)}
        return plan.result

    def launch_secondary_motion(self) -> dict[str, Any]:
        from ... import secondary_motion

        self.session_ports.observe.log("启动乳摇管理器 requested from UI")
        return secondary_motion.launch_manager(self.config)

    # ------------------------------------------------------------------
    # 运行态查询
    # ------------------------------------------------------------------

    def xxmi_running(self) -> dict[str, Any]:
        """XXMI Launcher 是否还在运行？

        前端用它等「XXMI 拉起终末地之后自动关闭」—— 用户要求把首次启动的提示**挪到
        XXMI 关闭之后**再弹：那一刻游戏到底起没起来已经能看出来，提示才有意义。
        """
        path = self.config.xxmi_launcher_path
        if path is None:
            return {"running": False, "reason": uc_preflight.XXMI_NOT_CONFIGURED}
        try:
            pids = launcher._image_pids(Path(str(path)).name)
        except Exception as exc:  # noqa: BLE001
            return {"running": False, "reason": uc_preflight.failure_text(msg("preflight.action_view_xxmi_status"), exc)}
        return {"running": bool(pids), "count": len(pids)}

    def game_running(self) -> dict[str, Any]:
        """终末地（Endfield.exe）现在在不在跑。

        `pids` 是给统一面板的门禁用的（2026-12-04）：要拿进程句柄去枚举模块，判「XXMI 到底
        注进去了没有」—— 光看进程名在跑就开面板是这次要修的问题。
        """
        pids: set[int] = set()
        for name in uc_preflight.GAME_IMAGE_NAMES:
            try:
                pids |= launcher._image_pids(name)
            except Exception:  # noqa: BLE001
                continue
        return {"running": bool(pids), "count": len(pids), "pids": sorted(pids)}

    # ------------------------------------------------------------------
    # 一键启动前的准备 / 热重载（顺序与跳过条件见预检用例层的 LAUNCH_STEPS）
    # ------------------------------------------------------------------

    def _run_launch_steps(self, entry: str, handlers: dict[str, Any],
                          running: bool | None = None) -> dict[str, Any]:
        """按预检用例层的清单派发步骤：顺序与跳过条件都写在 LAUNCH_STEPS 上。

        `handlers` 是 key → 动作（"怎么动手"），这里只负责照单执行与留痕。
        """
        log = self.session_ports.observe.log
        game_running = bool(self.game_running().get("running")) if running is None else running
        results: dict[str, Any] = {}
        for step, skipped in uc_preflight.launch_plan(entry, game_running=game_running):
            if skipped:
                log(f"启动流程：跳过「{step.label}」—— {skipped}")
                results[step.key] = uc_preflight.skipped_step_result(step.key)
                continue
            results[step.key] = handlers[step.key]()
        return results

    def prepare_launch(self) -> dict[str, Any]:
        """一键启动前真正要跑的东西：收编手动 Mod → 补组件 → 同步 XXMI 注入库 + 初始化自检。

        必须用 launcher.ensure_injections（它内部会调 configure_dlss5_injection 写注入库
        并同步签名），而不是 initialize.ensure_all —— 后者只管文件层、**不写注入库**。
        """
        self.session_ports.observe.log("prepare_launch requested from UI")
        results = self._run_launch_steps(uc_preflight.ENTRY_PREPARE, {
            "manual_mods": self.import_manual_mods,
            "components": self._ensure_components_for_launch,
            "injections": lambda: launcher.ensure_injections(self.config),
        })
        report = results.get("injections") or {}
        return {
            "ok": report.get("ok", True),
            "actions": report.get("actions", []),
            "warnings": report.get("warnings", []),
            "initialize": report.get("initialize", {}),
            "injection": launcher.dlss5_injection_status(self.config),
            "manual_mods": results.get("manual_mods") or {},
            "component_update": results.get("components") or {},
            # 第一次启动为 True（本次临时拉起 XXMI 生成过配置）→ UI 在拉起 XXMI 之后
            # 弹「再次启动 / 先不启动」。
            "xxmi_bootstrapped": bool(report.get("xxmi_bootstrapped", False)),
        }

    def hot_reload(self) -> dict[str, Any]:
        """**游戏正在运行时**的热重载：改配置 + 发 F10，不用重启游戏。

        做两件事：① **重铺 Mod**（复用 `prepare()`，与一键启动改的是同一套东西，不另造判据）；
        ② **发 F10**（3DMigoto 收到后才重新加载配置 / 重扫 Mod）。

        游戏没在跑就直接回明确原因、**不做任何动作** —— 免得用户以为"点了没反应"。
        ⚠️ **不要调 `prepare_launch()`**：它还会跑 `ensure_all()` ⇒ 每次展开
        `nvngx_dlssnr.dll`（103 MB，实测 4 秒），而游戏正跑着、那些文件本来就被占用
        （`WinError 5` / `WinError 32`）—— 用户报的"卡一下"就是这么来的，且对热重载毫无用处。
        """
        log = self.session_ports.observe.log
        if not bool(self.game_running().get("running")):
            return {"ok": False, "message": uc_preflight.HOT_RELOAD_NOT_RUNNING}
        log("热重载 requested from UI")

        def restage() -> dict[str, Any]:
            """重铺 staging：先清勾选里失效的 id，再按当前勾选重建（热重载唯一要跑的一步）。"""
            try:
                self._prune_missing_selection()
            except Exception as exc:  # noqa: BLE001 - 重铺失败不该拦住后面的重载
                log(f"热重载: 重铺 staging 失败（继续尝试重载）: {exc}")
            try:
                return self.prepare()
            except Exception as exc:  # noqa: BLE001 - 改配置失败也要继续试着发 F10
                log(f"热重载: 重铺 Mod 失败（仍会尝试发 F10）: {exc}")
                return {"ok": False, "message": str(exc)}

        prepared = self._run_launch_steps(
            uc_preflight.ENTRY_HOT, {"stage": restage}, running=True).get("stage") or {}
        if prepared.get("ok") is False:
            message = str(prepared.get("message") or "重铺 Mod 失败，未确认热重载生效")
            log(f"热重载失败: {message}")
            return {"ok": False, "message": message, "prepare": prepared, "f10": {}}
        sent = hot_reload.send_f10(self.config, log=log)
        message = uc_preflight.hot_reload_message(sent)
        log(f"热重载结果: {message}")
        return {"ok": bool(sent.get("ok")), "message": message,
                "prepare": prepared, "f10": sent}

    def _ensure_components_for_launch(self) -> dict[str, Any]:
        """启动前的组件自愈：先补随包资产，再补缺失的在线组件（顺序与失败归类在用例层）。"""
        log = self.session_ports.observe.log
        upgrade = bool(getattr(self.config, "auto_update_dependencies", False))
        return uc_preflight.component_refresh(
            lambda: runtime_assets.ensure_all(self.config, log=log),
            # 只有显式打开 auto_update_dependencies 才在启动前一并升级到最新。
            lambda: dlss5_fetcher.ensure_all(self.config, log=log, only_missing=not upgrade),
        )
