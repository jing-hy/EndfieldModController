# SPDX-License-Identifier: AGPL-3.0-only
"""启动入口：预览、真实启动、官方 GUI、强制关闭与运行态查询。"""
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


class LaunchMixin:
    """启动入口：预览、真实启动、官方 GUI、强制关闭与运行态查询。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def launch_failure_status(self) -> dict[str, Any]:
        """连续启动失败的当前档位（设置页/排查时看，也给测试用）。"""
        from ... import crashwatch

        return crashwatch.strong_repair_status(self.config)

    def _reprepare_in_background(self) -> None:
        """后台重铺 staging 与控制器（见 `set_hotkey_takeover` 里的说明）。

        为什么单独抽出来：那个接口必须**立刻返回**（用户 2026-10-06：「这个按钮反应也太慢了吧，
        过了好几秒才会同步…」），重活丢到这里跑；失败只写日志，不打断用户操作。
        """
        try:
            self.prepare()
            launcher._append_log(self.config, "游戏内 Mod 面板：后台重铺完成")
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"游戏内 Mod 面板：后台重铺失败 —— {exc}")

    # ------------------------------------------------------------------
    # library / activation
    # ------------------------------------------------------------------

    def prepare(self, active_ids: list[str] | None = None) -> dict[str, Any]:
        # active_ids 为 None 时沿用**"真正要 stage 的"选择**（`effective_selected_mods`：
        # 「皮肤 Mod」总开关关掉时返回空），避免无参调用（CLI / 自检）把选择清空，
        # 也避免"一键启动关了皮肤、再点一次生成控制器又把它装回去"。
        if active_ids is None:
            active_ids = list(self.config.effective_selected_mods)
        # ★ 触摸形变 Mod（EndfieldJiggle）：它现在是库里的普通辅助 Mod，**"生成控制器"
        #   这条路上也要保证它在库**（否则用户点这个按钮而不是一键启动时会漏掉它）。
        #   已有则零动作；没有就自动装（本地载荷零网络）。
        try:
            from ... import efmi_jiggle

            efmi_jiggle.ensure_in_library(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001 —— 可选 Mod，绝不拦生成控制器
            launcher._append_log(self.config, f"WARN EndfieldJiggle 自动安装失败（忽略）: {exc}")
        if not getattr(self.config, "efmi_injection", True):
            launcher._append_log(
                self.config, "皮肤 Mod 已关闭：本次生成控制器不放入任何皮肤（Mods 会清空）"
            )
        # ⚠️ 空列表**照样往下走**：`stage_and_prepare` 对显式空列表会清空 Mods
        #    （`_stage_empty`），而"全部激活"只在 `all_when_empty=True` 时才发生。
        #    以前这里"跳过 staging"，结果上一次的 `MC_*` 留着照样被 EFMI 加载（幽灵 Mod）。
        try:
            result = activation.stage_and_prepare(
                self.config.library_path,
                self.config.staging_mods_path,
                self.config.runtime_path,
                selected_ids=active_ids,
                # 默认 False：不改写 Mod 自带热键（见 activation.stage_and_prepare 的说明）
                hotkey_takeover=bool(getattr(self.config, "hotkey_takeover", False)),
                # 默认 False：保留同角色互斥；用户打开"强行关闭互斥"拨钮后放行同角色多个 Mod
                allow_same_character=bool(getattr(self.config, "allow_same_character_mods", False)),
                # 依赖去重/内外优先级（用户 2026-10-02）：默认内部（`_deps\`）优先
                prefer_internal_dependencies=bool(
                    getattr(self.config, "prefer_internal_dependencies", True)
                ),
            )
        except activation.LibraryGuardError as exc:
            # "不要动用户的 Mod 库"（用户 2026-10-01 硬规则）：staging 与库重叠时拒绝执行。
            # 这里转成一句可读的界面提示，而不是抛一堆栈给前端。
            launcher._append_log(self.config, f"已拒绝 staging（保护 Mod 库）: {exc}")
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
        # 皮肤总开关关掉时 `active_ids` 是空的（那是"不加载"的意思）——
        # **别把用户自己的勾选清掉**，否则他在界面上会看到勾选全没了。
        if getattr(self.config, "efmi_injection", True):
            self.config.selected_mods = list(active_ids)
        self.config.save()
        # 依赖的账要写进日志（用户 2026-10-02 要求"去重 + 内外部优先级"）：用了哪一份、
        # 屏蔽了哪几份、为什么 —— 不写的话界面上只会"少一个 Mod"，用户无从判断。
        for line in activation.dependency_note(result.get("activation") or {}):
            launcher._append_log(self.config, line)
        # ⚠️ 空选择（皮肤总开关关掉 / 一个都没勾）时 `stage_and_prepare` 走的是 `_stage_empty`
        #    分支，**返回的字典里没有 `actions_manifest`** —— 以前这里能早退，所以从没暴露；
        #    现在改成"一律往下走清空"，就必须容错（2026-10-02 被新测试当场逮到）。
        actions = ((result.get("actions_manifest") or {}).get("actions")) or []
        controller_dir = result.get("controller_dir") or str(self.config.controller_dir)
        reshade_info = launcher.prepare_reshade_runtime(self.config, Path(controller_dir))
        launcher._append_log(
            self.config,
            f"prepare complete: actions={len(actions)} patches={int(result.get('patch_count') or 0)}",
        )
        return {
            "activation": result.get("activation") or {},
            "patch_count": int(result.get("patch_count") or 0),
            "action_count": len(actions),
            "controller_dir": controller_dir,
            "activation_reshade_dir": result.get("reshade_dir") or "",
            "user_ini_path": result.get("user_ini_path") or str(self.config.user_ini_path),
            "reshade_addon": reshade_info.get("addon", ""),
            # 注意：这个键原先在同一个 dict 字面量里出现两次（371 行被 374 行静默覆盖），
            # staging 的结果永远看不到 —— 2026-10-01 拆成 activation_reshade_dir + reshade_dir。
            "reshade_dir": reshade_info.get("reshade_dir", ""),
            # Mods 目录里**不是我们生成**的目录（用户手动放的）：一个都不动，只如实上报。
            "kept_manual": list(result.get("kept_manual") or []),
            # 因为 Mods 里已有同名/同 namespace 的手动目录而主动跳过、没有重复 stage 的 Mod。
            "skipped_manual_conflict": list(result.get("skipped_manual_conflict") or []),
            "staged": [str(m.get("name") or "") for m in (result.get("mods") or [])],
        }

    def launch_preview(self, start_game: bool = False) -> dict[str, Any]:
        return launcher.launch(self.config, dry_run=True, start_game=start_game)

    def _launch_gate(self) -> Any:
        """启动流程的**互斥闸**（模块级单例，进程内有效）。

        ★ 2026-10-06 加：以前 `launch` / `launch_game` 谁调都直接往下跑，
        前端在启动期间再次提交（按钮没挡住 / 请求重复送达）就会**各跑一遍完整流程**
        —— 实测"点一次启动"出现 4 个 XXMI Launcher，日志里连着四条 `launch command`，
        每个实例各挂一套 EFMI。这里用**非阻塞**锁：拿不到就如实回一句"正在进行中"，
        不排队、不重复执行（排队反而会让用户点几次就启动几次）。
        """
        lock = getattr(type(self), "_launch_lock", None)
        if lock is None:
            lock = threading.Lock()
            type(self)._launch_lock = lock
        return lock

    def launch(self, start_game: bool = False) -> dict[str, Any]:
        launcher._append_log(self.config, f"launch requested from UI (start_game={start_game})")
        lock = self._launch_gate()
        if not lock.acquire(blocking=False):
            launcher._append_log(self.config, "启动流程正在进行中 —— 已忽略这次重复请求")
            return {"started": False, "duplicate": True,
                    "message": "启动流程正在进行中（已忽略这次重复请求）"}
        try:
            # 面板门禁的起点：**真正下发**才记（preview/dry_run 不算「启动过」）。
            self._launch_intent_at = time.monotonic()
            result = launcher.launch(self.config, dry_run=False, start_game=start_game)
            # XXMI 拉起游戏后会自己退出 —— 这里把「这一趟拉过它」记下来，供面板门禁使用。
            self._xxmi_launched_at = time.monotonic()
            return result
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"launch failed: {exc}")
            raise
        finally:
            lock.release()

    def launch_game(self) -> dict[str, Any]:
        """Explicitly start the game through XXMI/EFMI (`--nogui --xxmi EFMI`)."""
        launcher._append_log(self.config, "launch_game requested from UI")
        lock = self._launch_gate()
        if not lock.acquire(blocking=False):
            launcher._append_log(self.config, "启动流程正在进行中 —— 已忽略这次重复请求")
            return {"started": False, "duplicate": True,
                    "message": "启动流程正在进行中（已忽略这次重复请求）"}
        try:
            self._launch_intent_at = time.monotonic()
            result = launcher.launch(self.config, dry_run=False, start_game=True)
            self._xxmi_launched_at = time.monotonic()
            return result
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"launch_game failed: {exc}")
            raise
        finally:
            lock.release()

    # ------------------------------------------------------------------
    # small utilities
    # ------------------------------------------------------------------

    def force_close_game(self) -> dict[str, Any]:
        """Force-kill a hung Endfield/loader process left behind after closing."""
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        killed: list[str] = []
        errors: list[str] = []
        for image in ("Endfield.exe", "migoto_loader2.exe", "loader.exe"):
            try:
                result = subprocess.run(
                    ["taskkill", "/F", "/IM", image, "/T"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=creationflags,
                )
                if result.returncode == 0:
                    killed.append(image)
                elif not any(marker in (result.stdout or "") for marker in ("not found", "No tasks", "没有运行", "没有找到", "找不到")):
                    errors.append(f"{image}: {result.stdout.strip() or result.stderr.strip()}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{image}: {exc}")
        launcher._append_log(self.config, f"force_close_game: killed={killed} errors={errors}")
        return {"ok": not errors, "killed": killed, "errors": errors}

    def launch_migoto_loader(self) -> dict[str, Any]:
        """Compatibility entry point: always use the official XXMI GUI now."""
        launcher._append_log(self.config, "custom 3DMigoto loader is disabled; opening official XXMI GUI")
        try:
            return launcher.launch_official_gui(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"official XXMI GUI launch failed: {exc}")
            raise

    def launch_official_gui(self) -> dict[str, Any]:
        """Open the official XXMI Launcher EFMI GUI without custom injection."""
        launcher._append_log(self.config, "official XXMI GUI launch requested from UI")
        try:
            return launcher.launch_official_gui(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"official XXMI GUI launch failed: {exc}")
            raise

    # ------------------------------------------------------------------
    # DLSS5 / 第一人称注入（本方案唯一注入路径）
    # ------------------------------------------------------------------

    def _persist_injection_switch(
        self, key: str, enabled: bool, result: dict[str, Any]
    ) -> dict[str, Any]:
        """把「拨动即装卸」的结果落进配置（2026-10-03 修「这两个开关关不掉」）。

        现象（用户 2026-10-03 实测，日志可查）：点 ShakingBreastManager / Endfield Poser
        的开关，后端**确实**执行了卸载/停用（`runtime\\logs` 里有动作记录），但界面立刻
        又弹回「已开启」，怎么点都关不掉。

        根因：前端拨完开关必然 `refreshState() + loadSettings()`，而 `loadSettings()`
        是**从 config 整份重灌**的 —— 动作做了、配置没写，界面就被旧值覆盖回来。
        更糟的是 `initialize._check_secondary_motion` / `runtime_deps.ensure_poser`
        都按配置决定要不要注入，配置没变 ⇒ 下次一键启动照样装回去。

        **写配置的判据 = 「动作确实发生了」或「明确成功」**：
        * `ok=True`（含"本来就是目标状态、无需改动"这种幂等成功）⇒ 写；
        * `ok=False` 但 `actions` 非空（做了一半，例如"找不到 sbm 注入源"时仍写好了
          管理器配置）⇒ 也写 —— 用户点的就是"开/关"，**他的意愿必须被记下**，
          否则下次自检会按旧配置把它反向做回去；遗留问题由 `message`/`warnings` 告知。
        * 失败且什么都没做（未定位到游戏目录、dll 被游戏占用…）⇒ 一个字都不改，
          前端会把开关拨回原位并弹窗；这里负责把原因补成**人话**（`remove_injection`
          失败时原本只有 `warnings`，界面只能弹「未知原因」）。

        返回里 `{config: {键: 值}}` 是给前端的信号：**出现了就别再把开关拨回去**。
        """
        if not isinstance(result, dict):
            result = {"ok": True}
        warnings = [str(w) for w in (result.get("warnings") or [])]
        ok = result.get("ok", True) is not False
        acted = bool(result.get("actions"))
        if not (ok or acted):
            message = str(result.get("message") or "").strip()
            result["message"] = message or ("；".join(warnings) if warnings else "没能完成这个动作")
            return result
        setattr(self.config, key, bool(enabled))
        try:
            self.config.save()
        except Exception as exc:  # noqa: BLE001 - 动作已生效，写盘失败只作提示
            result["warning"] = f"动作已生效，但写配置失败：{exc}"
        result["config"] = {key: bool(enabled)}
        return result

    def launch_secondary_motion(self) -> dict[str, Any]:
        from ... import secondary_motion

        launcher._append_log(self.config, "启动乳摇管理器 requested from UI")
        return secondary_motion.launch_manager(self.config)

    # ------------------------------------------------------------------
    # EndfieldJiggle（触摸形变 Mod，第三方 EFMI Mod 包，本程序只做集成）
    #   与乳摇 / Poser **不是一类**：它不装游戏目录、不用 loader，只是往 EFMI 的
    #   `Mods` 里铺一个目录 ⇒ 「开关」= 铺进 / **真移出** `Mods`（EFMI 是
    #   `include_recursive = Mods`，改名挡不住加载）。上游 GPL-3.0-only 且声明不转授
    #   其中的游戏衍生兼容材料 ⇒ 只从官方 Release 下纯 Mod 包，不随包分发。
    # ------------------------------------------------------------------

    def xxmi_running(self) -> dict[str, Any]:
        """XXMI Launcher 是否还在运行？

        前端用它等「XXMI 拉起终末地之后自动关闭」—— 用户要求把首次启动的提示**挪到
        XXMI 关闭之后**再弹（原话：「之前说 xxmi 拉起的时候出的那个弹窗改成 xxmi 关闭
        后出，xxmi 会在拉起终末地后自动关闭」）。那一刻游戏到底起没起来已经能看出来，
        提示才有意义。
        """
        path = self.config.xxmi_launcher_path
        if path is None:
            return {"running": False, "reason": "未配置 XXMI Launcher"}
        try:
            pids = launcher._image_pids(Path(str(path)).name)
        except Exception as exc:  # noqa: BLE001
            return {"running": False, "reason": str(exc)}
        return {"running": bool(pids), "count": len(pids)}

    def game_running(self) -> dict[str, Any]:
        """终末地（Endfield.exe）现在在不在跑。

        前端在 XXMI 退出之后用它判断"游戏到底起没起来" —— 用户要求：
        「可以在 xxmi 退出后检测终末地状态，如果在拉起后 10s 内退出就弹弹窗」。
        """
        pids: set[int] = set()
        for name in ("Endfield.exe", "Endfield"):
            try:
                pids |= launcher._image_pids(name)
            except Exception:  # noqa: BLE001
                continue
        # `pids` 是给统一面板的门禁用的（2026-12-04）：要拿进程句柄去枚举模块，
        # 判「XXMI 到底注进去了没有」——光看进程名在跑就开面板是这次要修的问题。
        return {"running": bool(pids), "count": len(pids), "pids": sorted(pids)}

    def prepare_launch(self) -> dict[str, Any]:
        """一键启动前真正要跑的东西：收编手动 Mod + 同步 XXMI 注入库 + 完整初始化自检。

        必须用 launcher.ensure_injections（它内部会调 configure_dlss5_injection 写注入库
        并同步签名），而不是 initialize.ensure_all —— 后者只管文件层，**不写注入库**。
        """
        launcher._append_log(self.config, "prepare_launch requested from UI")
        synced = self.import_manual_mods()
        # 一键启动里**顺带一键更新**（用户要求）：
        #   ① 随包资产缺失 → 就地展开（离线、秒级）
        #   ② 在线组件只补**缺失**的，已就位就完全跳过（不联网、不拖慢启动）
        #   ③ 只有显式打开 auto_update_dependencies 才在启动前一并升级到最新
        component_update = self._ensure_components_for_launch()
        report = launcher.ensure_injections(self.config)
        return {
            "ok": report.get("ok", True),
            "actions": report.get("actions", []),
            "warnings": report.get("warnings", []),
            "initialize": report.get("initialize", {}),
            "injection": launcher.dlss5_injection_status(self.config),
            "manual_mods": synced,
            "component_update": component_update,
            # 第一次启动为 True（本次临时拉起 XXMI 生成过配置）→ UI 在拉起 XXMI 之后
            # 弹「再次启动 / 先不启动」
            "xxmi_bootstrapped": bool(report.get("xxmi_bootstrapped", False)),
        }

    def hot_reload(self) -> dict[str, Any]:
        """**游戏正在运行时**的热重载：改配置 + 发 F10，不用重启游戏。

        用户 2026-10-04 原话：「加一个热重载，如果终末地在运行，现在一键启动那个位置左右切成
        两个按钮，左边一键启动，右边热重载，点了热重载能包括改配置按 f10 等等」。

        做两件事：
          ① **重铺 Mod** —— 直接复用 `prepare()`（收编手动 Mod + 按当前勾选重建 staging），
             与「一键启动」改的是同一套东西，**不另造一份判据**；
             ⚠️ **不要调 `prepare_launch()`**（2026-10-06 修）：它还会跑 `ensure_all()`
             ⇒ 每次展开 `nvngx_dlssnr.dll`（103 MB，实测 4 秒），而游戏正跑着、那些文件
             本来就被占用（`WinError 5` / `WinError 32`）—— 用户报的"卡一下"就是这么来的，
             而且对热重载毫无用处（游戏进程已经加载完了，磁盘上换掉也不会重新读）。
          ② **发 F10** —— `hot_reload.send_f10()`：3DMigoto 收到后才会重新加载配置 / 重扫 Mod
             （机制与两条硬约束见该模块的模块级说明：必须 SendInput、必须游戏在前台）。

        游戏没在跑就直接回明确原因、**不做任何动作** —— 免得用户以为"点了没反应"。
        """
        if not bool(self.game_running().get("running")):
            return {"ok": False,
                    "message": "终末地当前没有运行 —— 先点「一键启动」；热重载只对运行中的游戏生效"}
        launcher._append_log(self.config, "热重载 requested from UI")

        def log(message: str) -> None:
            launcher._append_log(self.config, message)

        # ① **先按当前勾选重建 staging**（2026-10-04 补，这是"运行中切换 Mod 能不能生效"的关键）：
        #    前端勾选/取消勾选 Mod 只走 `save_config`（改 `selected_mods`），真正把 Mod 铺进
        #    `Mods\` 的是 `activation.stage_and_prepare`，而它只在 `_prune_missing_selection()`
        #    里被调用 —— 那条路**只有一键启动/完整性检查会走**。所以热重载以前**根本没动 `Mods\`**，
        #    用户「关掉一个、打开一个、点热重载」在游戏里自然看不出任何变化
        #    （用户 2026-10-04 原话：「就是能在终末地运行的时候，我切换 Mod，比如关掉一个，
        #      打开一个，然后点热重载，能在游戏生效」）。
        try:
            self._prune_missing_selection()
        except Exception as exc:  # noqa: BLE001 - 重铺失败不该拦住后面的重载
            log(f"热重载: 重铺 staging 失败（继续尝试重载）: {exc}")

        # ⚠️ **只重铺 Mod，不要跑 `prepare_launch()`**（2026-10-06 修）：后者会走
        #    `ensure_all()` ⇒ 每次展开 `nvngx_dlssnr.dll`（103 MB，实测 4 秒），
        #    而游戏正跑着、那些文件本来就被占用（日志里 `WinError 5 拒绝访问` /
        #    `WinError 32 另一个程序正在使用`）⇒ 用户感受到的"卡一下"就是这么来的，
        #    而且对热重载**毫无用处**（游戏进程已经加载完了，磁盘上换掉也不会重新读）。
        #    热重载真正需要的只有两件：**重铺 Mod**（`prepare()`）+ **发 F10**。
        try:
            prepared: dict[str, Any] = self.prepare()
        except Exception as exc:  # noqa: BLE001 - 改配置失败也要继续试着发 F10，并如实报告
            log(f"热重载: 重铺 Mod 失败（仍会尝试发 F10）: {exc}")
            prepared = {"ok": False, "message": str(exc)}
        sent = hot_reload.send_f10(self.config, log=log)
        if sent.get("ok"):
            message = f"已热重载：配置已重铺 + 已向 {sent.get('window')!r} 发送 F10"
        else:
            message = str(sent.get("message") or "热重载失败")
        launcher._append_log(self.config, f"热重载结果: {message}")
        return {"ok": bool(sent.get("ok")), "message": message,
                "prepare": prepared, "f10": sent}

    def _ensure_components_for_launch(self) -> dict[str, Any]:
        """启动前的组件自愈：先补随包资产，再补缺失的在线组件。"""
        def log(message: str) -> None:
            launcher._append_log(self.config, message)

        result: dict[str, Any] = {"assets": [], "components": [], "errors": []}
        try:
            for item in runtime_assets.ensure_all(self.config, log=log):
                result["assets"].append({
                    "name": item.name, "group": item.group,
                    "status": item.status, "message": item.message,
                })
        except Exception as exc:  # noqa: BLE001
            result["errors"].append(f"随包资产: {exc}")
        try:
            upgrade = bool(getattr(self.config, "auto_update_dependencies", False))
            for item in dlss5_fetcher.ensure_all(self.config, log=log, only_missing=not upgrade):
                result["components"].append({
                    "key": item.get("key", ""),
                    "status": item.get("status", ""),
                    "message": item.get("message", ""),
                })
        except Exception as exc:  # noqa: BLE001
            result["errors"].append(f"在线组件: {exc}")
        return result
