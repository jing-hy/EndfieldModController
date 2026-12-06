# SPDX-License-Identifier: AGPL-3.0-only
"""注入与安全面：安全模式、代理切换、游戏目录审计/净化/还原、官方基线修复。"""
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


class InjectGuardMixin:
    """注入与安全面：安全模式、代理切换、游戏目录审计/净化/还原、官方基线修复。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def enable_anti_cheat_safe_mode(self) -> dict[str, Any]:
        launcher._append_log(self.config, "anti-cheat safe mode requested from UI")
        try:
            return launcher.enable_anti_cheat_safe_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"anti-cheat safe mode failed: {exc}")
            raise

    def restore_anti_cheat_safe_mode(self) -> dict[str, Any]:
        launcher._append_log(self.config, "restore anti-cheat safe mode requested from UI")
        try:
            return launcher.restore_anti_cheat_safe_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"restore anti-cheat safe mode failed: {exc}")
            raise

    def enable_d3d12_proxy_mode(self) -> dict[str, Any]:
        launcher._append_log(self.config, "d3d12 proxy mode requested from UI")
        try:
            return launcher.enable_d3d12_proxy_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"d3d12 proxy mode failed: {exc}")
            raise

    def restore_d3d12_proxy_mode(self) -> dict[str, Any]:
        launcher._append_log(self.config, "restore d3d12 proxy mode requested from UI")
        try:
            return launcher.restore_d3d12_proxy_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"restore d3d12 proxy mode failed: {exc}")
            raise

    # ------------------------------------------------------------------
    # game directory injection audit
    # ------------------------------------------------------------------

    def game_multi_instance_status(self) -> dict[str, Any]:
        """防多开：当前是否有终末地在跑。"""
        try:
            return launcher.check_game_multi_instance(self.config)
        except Exception as exc:  # noqa: BLE001
            return {"running": False, "processes": [], "blocked": False, "message": str(exc)}

    # ------------------------------------------------------------------
    # 游戏目录体检 / 备份净化 / 还原（game_clean）
    # ------------------------------------------------------------------

    def game_clean_audit(self) -> dict[str, Any]:
        """列出游戏目录里所有**原版不会有**的东西（proxy、plugin payload、插件日志…）。"""
        from ... import game_clean

        try:
            report = game_clean.audit(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"game clean audit failed: {exc}")
            return {"ok": False, "message": str(exc), "findings": [],
                    "injections": 0, "multi_instance": 0}
        # ⚠️ 两个字段是**给前端补齐的**（2026-10-04 修前后端不匹配）：设置页的
        # 「游戏目录体检」结果框读 `r.injections` 与 `r.multi_instance`，而 audit 只给
        # `findings`/`counts` ⇒ 界面上**恒显示"第三方注入文件：0 个"**、多实例警告永不出现。
        # 数据都是真实存在的（findings 条数 + 正在跑的终末地进程数），这里如实补上。
        if isinstance(report, dict):
            report.setdefault("injections", len(report.get("findings") or []))
            try:
                multi = launcher.check_game_multi_instance(self.config)
                report["multi_instance"] = len(multi.get("processes") or [])
            except Exception:  # noqa: BLE001 —— 进程枚举失败不该让体检整体失败
                report["multi_instance"] = 0
        return report

    def game_clean_backup_and_clean(self, include_plugin_data: bool = True) -> dict[str, Any]:
        """先整体备份，再把游戏目录净化成原版（只移动不删除，可一键还原）。

        2026-11-29 用户实测（原话：「按了还原游戏本体之后 poser 居然还注入了，这是绝对
        不允许的行为」）：根因是净化只搬文件、不动开关 —— 游戏目录当场清干净了，但
        poser_injection / secondary_motion_injection 仍是 True，下一次「一键启动」又按开关
        把 plugin/poser.dll 与 loader proxy 铺回来。用户走官方启动器时看到的「poser 还注入」，
        就是这份被铺回的文件（游戏目录里的 proxy 会加载 plugin 下所有 dll）。

        现在三件事一起做：
          1) 游戏正在跑就**直接拒绝**（运行中搬 proxy/dll 会因占用失败，而"部分成功"
             正是上面那次误判的来源）；
          2) 净化成功就把所有会往游戏目录写东西的开关**同步关掉并落盘**；
          3) 净化失败明确说出"没完成"和失败项，不再只回一句"已移走 N 项"。
        """
        from ... import game_clean

        running = False
        try:
            running = bool(self.game_running().get("running"))
        except Exception:  # noqa: BLE001
            running = False
        if running:
            launcher._append_log(self.config, "还原游戏本体：游戏正在运行，已拒绝")
            return {
                "ok": False,
                "moved": [],
                "backup_dir": "",
                "message": (
                    "终末地正在运行 —— 还原要移动游戏目录里的 proxy 与插件 dll，"
                    "运行中会因占用失败。\n\n请先退出游戏，再点一次「还原游戏本体」。"
                ),
            }

        # 2026-11-29：先把**会锁住游戏目录 dll** 的后台进程收掉。
        # 现场（用户原话「还原游戏本体一直报错，但我游戏都没开」）：Endfield.exe 没在跑，
        # 但官方启动器与它的 SDK（Games.exe / GameSDK.exe）在后台，把
        # d3dcompiler_47.dll / plugin/poser.dll 映射进了自己的进程 ⇒ 移动时报
        # WinError 5（拒绝访问）/ WinError 32（另一个程序正在使用）。
        stopped_processes: list[str] = []
        try:
            stopped_processes = launcher._stop_file_blockers_for_restore(self.config)
        except Exception as exc:  # noqa: BLE001 —— 收不掉也要继续试还原
            launcher._append_log(self.config, f"WARN 结束占用进程失败（忽略）: {exc}")

        launcher._append_log(self.config, "backup & clean game dir requested from UI")
        result = game_clean.backup_and_clean(
            self.config,
            log=lambda message: launcher._append_log(self.config, message),
            include_plugin_data=bool(include_plugin_data),
        )
        launcher._append_log(self.config, str(result.get("message", "")))

        result["stopped_processes"] = stopped_processes
        if not result.get("ok", True):
            errors = [str(item) for item in (result.get("errors") or [])]
            locked = any(
                ("WinError 5" in item) or ("WinError 32" in item) or ("拒绝访问" in item)
                for item in errors
            )
            # ★ 2026-11-29 用户要求「加个进程追踪，提示要关掉哪个」：真正锁文件的是游戏目录
            #   自带的 PlatformProcess.exe —— 它不在托盘里、名字也不在任何名单中，用户只能瞎猜。
            #   这里用 Restart Manager 把「哪个 PID / 哪个程序 / 锁着哪个文件」查出来；
            #   属于"还原本来就该收掉的"那几个，直接按 PID 结束；其它的只列出来让用户自己关。
            holders = self._locked_file_holders(result)
            killed: list[int] = []
            allowed = {str(name).lower() for name in launcher._restore_blocker_images(self.config)}
            targets = sorted({
                int(row.get("pid") or 0)
                for rows in holders.values() for row in rows
                if str(row.get("name") or "").lower() in allowed and int(row.get("pid") or 0) > 0
            })
            if targets:
                killed = launcher._kill_process_ids(targets)
                if killed:
                    launcher._append_log(
                        self.config,
                        "还原游戏本体：按持锁进程结束 " + "、".join(str(pid) for pid in killed),
                    )
            result["locked_by"] = holders
            result["killed_pids"] = killed

            head = f"还原没有完成：{len(errors)} 项没移走。"
            if holders:
                lines = [
                    f"{row.get('name') or '未知程序'}（PID {row.get('pid')}）锁着 {Path(path).name}"
                    for path, rows in holders.items() for row in rows
                ]
                head += chr(10) + chr(10) + "占用它们的是：" + chr(10) + "· " + (chr(10) + "· ").join(lines[:8])
                if killed:
                    head += chr(10) + chr(10) + f"已结束其中 {len(killed)} 个进程，请再点一次「还原游戏本体」。"
                else:
                    head += (
                        chr(10) + chr(10) +
                        "上面的进程本程序没能结束（可能是受保护进程）。请在任务管理器里把它们结束掉，"
                        "或者重启电脑，再点一次「还原游戏本体」。"
                    )
            elif locked:
                head += (
                    chr(10) + chr(10) +
                    "这些文件正被其它进程占用，但查不出具体是哪个（可能来自系统服务或杀毒软件）。"
                    "把官方启动器彻底退出（托盘也要退）后再点一次「还原游戏本体」。"
                )
            elif errors:
                head += "请退出游戏、关闭启动器后重试。"
            detail = chr(10) + "· " + (chr(10) + "· ").join(errors[:8]) if errors else ""
            result["message"] = head + detail
            result["locked_by_other_process"] = locked
            launcher._append_log(self.config, "还原游戏本体未完成：" + "；".join(errors[:5]))
            return result

        disabled = self._disable_injection_switches_for_vanilla()
        result["switches_disabled"] = disabled
        joined = chr(12289).join(disabled)
        suffix = (
            f"；已同时关闭 {len(disabled)} 个注入开关（{joined}），下次启动不会再铺回来"
            if disabled
            else "；注入开关本来就是关的，下次启动不会铺回来"
        )
        result["message"] = str(result.get("message") or "") + suffix
        return result

    def _disable_injection_switches_for_vanilla(self) -> list[str]:
        """还原为原版后，把「会往游戏目录写东西」的开关全部关掉并落盘。

        这些开关是**下次启动铺不铺**的唯一依据。只清文件不关开关，用户点完还原看起来
        "游戏干净了"，下一次「一键启动」又原样铺回去 —— 用户就会以为还原无效。
        """
        wanted = (
            "poser_injection",
            "secondary_motion_injection",
            "minimal_injection",
            "dlss5_addon_enabled",
            "firstperson_addon_enabled",
        )
        disabled: list[str] = []
        for key in wanted:
            if bool(getattr(self.config, key, False)):
                setattr(self.config, key, False)
                disabled.append(key)
        if not bool(getattr(self.config, "reshade_disabled", False)):
            self.config.reshade_disabled = True
            disabled.append("reshade_disabled")
        if disabled:
            try:
                self.config.save()
            except Exception as exc:  # noqa: BLE001
                launcher._append_log(self.config, f"WARN 还原后保存开关失败（内存已关）: {exc}")
            launcher._append_log(self.config, "还原游戏本体：已关闭注入开关 " + "、".join(disabled))
        return disabled

    def _locked_file_holders(self, result: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        """查「哪个进程锁着刚才没搬走的那些文件」（Restart Manager，2026-11-29）。

        用户原话：「加个进程追踪，提示要关掉哪个」—— 以前只说"被其它进程占用"，而真凶是
        游戏目录自带的 `PlatformProcess.exe`（不在托盘里、名字也不在任何名单中）。
        这里把 `backup_and_clean` 回传的失败项映射成绝对路径再查；查不到就返回空 ——
        它不是判据，只是提示来源。
        """
        from ... import winlocks

        game_dir = Path(str(result.get("game_dir") or ""))
        paths: list[Path] = []
        for item in (result.get("failed") or []):
            relative = str((item or {}).get("relative") or "")
            if relative and str(game_dir):
                paths.append(game_dir / relative)
        if not paths:
            return {}
        return winlocks.lock_holders(paths)

    def game_clean_restore(self, stamp: str = "") -> dict[str, Any]:
        """从备份还原游戏目录（回到净化前）。"""
        from ... import game_clean

        launcher._append_log(self.config, "restore game dir from backup requested from UI")
        return game_clean.restore(
            self.config, stamp=stamp,
            log=lambda message: launcher._append_log(self.config, message),
        )

    def game_clean_backups(self) -> dict[str, Any]:
        from ... import game_clean

        return {"backups": game_clean.list_backups(self.config)}

    # ------------------------------------------------------------------
    # 游戏原版基线（game_original，2026-12-02）
    # ------------------------------------------------------------------

    def game_original_status(self) -> dict[str, Any]:
        """原版基线的一眼状态（设置页与诊断包共用）。"""
        from ... import game_original
        try:
            return game_original.status(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"game original status failed: {exc}")
            return {"ok": False, "message": str(exc), "has_baseline": False, "files": []}

    # 2026-12-04 删除：`game_original_backup`（本地副本采集）随「不再从游戏里搬备份」一起下线。
    # 原版基线现在只来自官方接口，见上面的 game_original_fetch_official。

    def game_original_check(self) -> dict[str, Any]:
        """手动跑一次「启动前核对」（与一键启动同一套逻辑）。"""
        from ... import game_original
        launcher._append_log(self.config, "check game original baseline requested from UI")
        try:
            return game_original.preflight(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"game original check failed: {exc}")
            raise

    def game_original_open_dir(self) -> dict[str, Any]:
        """在资源管理器里打开基线目录（不存在就如实报错，不自动创建）。"""
        from ... import game_original
        path = game_original.base_dir(self.config)
        if not path.is_dir():
            return {"ok": False, "message": f"基线目录还不存在：{path}"}
        try:
            os.startfile(str(path))  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"打开失败：{exc}"}
        return {"ok": True, "message": f"已打开 {path}"}

    def game_original_import_official(self, json_path: str = "") -> dict[str, Any]:
        """导入官方清单 JSON（预留接口：抓包得到的 latest_games 可直接喂进来）。"""
        from ... import game_original
        launcher._append_log(self.config, f"import official baseline: {json_path!r}")
        try:
            return game_original.import_official(self.config, json_path)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"import official baseline failed: {exc}")
            return {"ok": False, "message": str(exc)}

    def game_original_fetch_official(self) -> dict[str, Any]:
        """从官方接口拉一次基线（设置页「获取官方基线」按钮；**只在这个动作里联网**）。"""
        from ... import game_original

        launcher._append_log(self.config, "fetch official baseline from launcher api")
        try:
            return game_original.fetch_official(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"fetch official baseline failed: {exc}")
            return {"ok": False, "message": str(exc)}

    def game_original_plan_repair(self) -> dict[str, Any]:
        """核对「游戏目录 vs 官方」，给出修复计划（只读；没有官方基线时会先拉一次）。"""
        from ... import game_original

        launcher._append_log(self.config, "plan repair against official baseline")
        try:
            return game_original.plan_repair(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"plan repair failed: {exc}")
            return {"ok": False, "state": "error", "message": str(exc),
                    "need_download": [], "need_remove": []}

    def game_original_apply_repair(self) -> dict[str, Any]:
        """执行修复：后台把「与官方大小不符」的文件逐个补回，跑完再复检一次。

        用户 2026-12-04 的口径：修复进度要能在**下载页**看见、跑完再检查大小，
        还对不上就提示「可能存在其他未完全还原项，请通过官方启动器修复剩余部分」。
        """
        from ... import game_clean, game_original

        with self._official_lock:
            if (self._official_task or {}).get("running"):
                return {"ok": False, "message": "已经有一个官方文件修复任务在跑"}
        if game_clean._game_running():
            return {"ok": False, "message": "游戏正在运行 —— 先退出再修复（文件被占用会失败）"}
        plan = game_original.plan_repair(
            self.config, log=lambda message: launcher._append_log(self.config, message))
        state = str(plan.get("state") or "")
        if state in ("no_game_dir", "official_unknown", "error"):
            return plan
        pending = list(plan.get("need_download") or [])
        items = [{
            "relative": item.get("relative"),
            "status": "等待中",
            "size": int(item.get("official_size") or 0),
            "local_size": int(item.get("local_size") or 0),
            "message": "",
        } for item in pending]
        with self._official_lock:
            self._official_task = {
                "running": bool(items),
                "items": items,
                "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "done_bytes": 0,
                "total_bytes": sum(int(item.get("size") or 0) for item in items),
                "speed_bps": 0.0,
                "message": (f"正在补回 {len(items)} 个官方文件" if items
                            else str(plan.get("message") or "与官方一致")),
                "log": [],
            }
        if not items:
            return {"ok": True, "nothing_to_do": True, "plan": plan,
                    "message": str(plan.get("message") or "")}
        threading.Thread(target=self._official_repair_worker, daemon=True).start()
        return {"ok": True, "queued": len(items), "plan": plan,
                "message": f"已开始补回 {len(items)} 个官方文件（进度见下载页）"}

    def _official_repair_worker(self) -> None:
        """官方文件修复的后台线程：**逐项下载 → 复检 → 收尾**。"""
        from ... import game_original

        task = self._official_task
        if task is None:
            return
        for item in task.get("items") or []:
            relative = str(item.get("relative") or "")
            item["status"] = "下载中"
            started = time.time()
            result = game_original.download_official_file(
                self.config, relative, expected_size=int(item.get("size") or 0),
                log=lambda message: launcher._append_log(self.config, message))
            item["status"] = "已完成" if result.get("ok") else "失败"
            item["message"] = str(result.get("message") or "")
            if result.get("ok"):
                task["done_bytes"] = int(task.get("done_bytes") or 0) + int(result.get("size") or 0)
            elapsed = max(0.001, time.time() - started)
            task["speed_bps"] = float(result.get("size") or 0) / elapsed
        # ★ 复检（用户要求「下载完再检查大小」）：重跑一次计划，只看还剩几项。
        verify = game_original.plan_repair(
            self.config, log=lambda message: launcher._append_log(self.config, message))
        remaining = [item.get("relative") for item in verify.get("need_download") or []]
        task["verify"] = {
            "state": verify.get("state"),
            "anchor_state": verify.get("anchor_state"),
            "remaining": remaining,
            "message": verify.get("message"),
        }
        task["speed_bps"] = 0.0
        task["running"] = False
        if verify.get("ok"):
            task["message"] = "官方文件已修复完成：游戏目录与官方一致"
        elif str(verify.get("state") or "") in ("no_game_dir", "official_unknown", "error"):
            task["message"] = str(verify.get("message") or "复检失败")
        else:
            task["message"] = ("还有 %d 个文件与官方不一致 —— 可能存在其他未完全还原项，"
                               "请通过官方启动器修复剩余部分") % len(remaining)

    def game_original_purge_backup(self) -> dict[str, Any]:
        """清理旧的本地备份副本（2026-12-04：不再从游戏里搬，官方 CDN 才是唯一真源）。"""
        from ... import game_original

        try:
            return game_original.purge_legacy_backup(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": str(exc)}

    def audit_game_injections(self) -> dict[str, Any]:
        """Report third-party loader DLLs / plugin payloads in the game folder.

        A proxy named ``d3dcompiler_47.dll``/``vulkan-1.dll``/... both replaces
        the genuine system module and injects ``plugin/*.dll`` into the game.
        Such leftovers invalidate every crash report, so the UI surfaces them.
        """
        try:
            return reshade_integration.audit_game_dir_injections(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"audit game injections failed: {exc}")
            return {"ok": False, "message": str(exc), "suspicious": [], "disabled": []}

    def clear_all_game_injections(self) -> dict[str, Any]:
        """**清除游戏目录里所有第三方注入**（先备份，可一键还原）—— 手动触发版。

        用户 2026-10-04 原话：「一键还原终末地清除所有第三方注入，**默认开**，
        开了之后**不管是不是管理器注入的，都要去掉（要备份）**」。

        与「启动前自动清除」开关**共用同一条实现**（`game_clean.backup_and_clean`），
        覆盖面最广：proxy DLL、`plugin\\*.dll`、3DMigoto 的 `d3dx.ini` / `ShaderFixes\\` /
        `loader_debug.log`、OptiScaler、ReShade 残留、DLSS5 专属运行库、被替换的 nvngx…
        **判定依据是"原版会不会有这个文件"**，所以不管是谁铺的都会被移走；
        移走前先整体备份到 `runtime\\game_backup\\<时间戳>\\`，随时可还原。
        """
        launcher._append_log(self.config, "clear all game injections requested from UI")
        from ... import game_clean

        try:
            result = game_clean.backup_and_clean(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"clear all game injections failed: {exc}")
            raise
        moved = result.get("moved") or []
        if moved:
            result["message"] = (
                f"已清除 {len(moved)} 项第三方注入；备份在 {result.get('backup_dir')}"
                "（同页「撤销清除」可原样放回）"
            )
        return result

    def restore_all_game_injections(self) -> dict[str, Any]:
        """把上一次「清除所有第三方注入」搬走的东西**原样放回**（按备份清单）。"""
        launcher._append_log(self.config, "restore all game injections requested from UI")
        from ... import game_clean

        try:
            result = game_clean.restore(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"restore all game injections failed: {exc}")
            raise
        return result

    def game_backups(self) -> dict[str, Any]:
        """列出游戏目录备份（给"撤销清除"挑用；也用于排查"备份在哪"）。"""
        from ... import game_clean

        try:
            return {"ok": True, "backups": game_clean.list_backups(self.config)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": str(exc), "backups": []}

    def clean_game_injections(self) -> dict[str, Any]:
        """Park loader proxies next to the game and restore the original module."""
        launcher._append_log(self.config, "clean game dir injections requested from UI")
        try:
            result = reshade_integration.disable_game_dir_injections(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"clean game injections failed: {exc}")
            raise
        for item in result.get("disabled", []):
            launcher._append_log(self.config, f"game injection disabled: {item}")
        for item in result.get("restored", []):
            launcher._append_log(self.config, f"game module restored: {item}")
        for item in result.get("plugins", []):
            launcher._append_log(self.config, f"plugin payload disabled: {item}")
        return result

    def restore_game_injections(self) -> dict[str, Any]:
        """Undo :meth:`clean_game_injections` from its manifest."""
        launcher._append_log(self.config, "restore game dir injections requested from UI")
        try:
            return reshade_integration.restore_game_dir_injections(self.config)
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"restore game injections failed: {exc}")
            raise
