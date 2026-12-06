# SPDX-License-Identifier: AGPL-3.0-only
"""跑前跑后要给人看到的屏障：风险包、冲突、公告、崩溃与看门狗、杀软。"""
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


class RiskMixin:
    """跑前跑后要给人看到的屏障：风险包、冲突、公告、崩溃与看门狗、杀软。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def crash_bundle_status(self) -> dict[str, Any]:
        """前端轮询用：取走刚生成的崩溃包（含终末地日志的 zip），只提示一次。"""
        from ... import crashwatch, injecttrace

        fresh = crashwatch.take_bundle()
        return {
            "watch": crashwatch.watch_state(),
            "fresh": fresh or None,
            "latest": crashwatch.latest_bundle(self.config),
            # 连续启动失败的计数 —— 与崩溃包**同一个轮询**里带出去，
            # 免得前端为它再开一条定时器（用户 2026-10-05 要求"连续 3 次失败就弹窗"）。
            "strong_repair": crashwatch.strong_repair_status(self.config),
            # 「这局游戏没带上 ReShade / Mod」（2026-11-30）：一键启动默认只打开 XXMI 窗口，
            # 用户若改从官方启动器进游戏，注入库里的 d3d12/d3d11 一个都不会进进程。
            # 以前只写日志 ⇒ 用户来问「ReShade 注入不进去」；这里带出去让界面主动说清楚。
            # **不清除**（前端按 key 去重、弹完调 dismiss_injection_notice）。
            "injection_notice": injecttrace.pending_notice(),
        }

    def dismiss_injection_notice(self, key: str = "") -> dict[str, Any]:
        """前端弹过「这局游戏没带上 ReShade / Mod」之后调 —— 同一条不再重复弹。"""
        from ... import injecttrace

        return {"ok": injecttrace.dismiss_notice(key)}

    def crash_watch_state(self) -> dict[str, Any]:
        """崩溃监控线程状态。"""
        from ... import crashwatch

        return crashwatch.watch_state()

    def prelaunch_risks(self) -> dict[str, Any]:
        """一键启动前的风险检查：这套 Mod 会不会崩（静态冲突 + 崩溃记忆）。

        前端在「一键启动」里、**拉起 XXMI 之前**调它；有风险就弹确认框说明是什么
        冲突、由用户决定"仍然启动 / 先去清理"（用户 2026-09-30 要求）。

        ⚠ 先做一次 :meth:`_prune_missing_selection`：用户手动删掉库里的文件之后，
        勾选里会留下"找不到的旧 id"，界面上显示"选中 0 个"却还在报冲突风险
        （2026-10-01 反馈的 bug）。
        """
        from ... import crashwatch

        self._prune_missing_selection()
        return crashwatch.prelaunch_risks(self.config)

    def conflict_groups(self) -> dict[str, Any]:
        """当前 Mod 资源冲突的**结构化**列表（每组含涉及的 Mod 名与库内 id）。

        给前端「选择要保留的 Mod」弹窗用 —— 用户 2026-10-01 要求：「如果确定是皮肤冲突
        导致崩溃，弹窗加个选项，一键关闭其中一个（自行选择）… 再弹一个，选择要保留的，
        在冲突的中间下拉框选择要保留的，**每组冲突单独下拉框**」。

        数据直接取最近一次自检落盘的 `runtime\\_state\\mod_conflicts.json`（已算好的事实）
        —— 这是**用户主动处理**冲突的入口，不该像"启动前提示"那样按当前 staging 过滤：
        进 Mod 库页点一次「生成控制器」就会刷新这份结论。
        """
        return self._conflict_state_report()

    def _conflict_state_report(self) -> dict[str, Any]:
        """读回最近一次自检的冲突结论（自检没写过就返回空）。"""
        state = diagnostics.mod_conflict_state(self.config)
        conflicts = [str(item) for item in (state.get("conflicts") or [])]
        groups = [g for g in (state.get("groups") or []) if isinstance(g, dict)]
        if state.get("ok") is not False:
            conflicts, groups = [], []
        return {
            "ok": True,
            "groups": groups,
            "conflicts": conflicts,
            "checked_at": str(state.get("at_text") or ""),
        }

    def resolve_mod_conflicts(self, keep: list[str] | None = None) -> dict[str, Any]:
        """按用户的选择**取消勾选**冲突里没被保留的那些 Mod，然后重新生成控制器。

        用户 2026-10-01 要求：冲突时给"一键关闭其中一个（自行选择）"，弹窗里**每组一个
        下拉框**选要保留的。这里只改**勾选**（`selected_mods`）—— **绝不动用户的 Mod 库**
        （数据安全红线）；改完立刻跑一次 `prepare()` 把 staging 清干净，否则用户进游戏还是撞。
        """
        keep_ids = {str(item) for item in (keep or []) if str(item)}
        report = self._conflict_state_report()
        involved: list[str] = []
        for group in report.get("groups") or []:
            for entry in group.get("mods") or []:
                mod_id = str(entry.get("id") or "")
                if mod_id:
                    involved.append(mod_id)
        involved = list(dict.fromkeys(involved))
        if not involved:
            return {"ok": False,
                    "message": "当前没有可以自动处理的冲突（可能已经清过，或是手动放进 Mods 的目录）"}

        drop = [mod_id for mod_id in involved if mod_id not in keep_ids]
        if not drop:
            return {"ok": True, "changed": False, "dropped": [], "kept": sorted(keep_ids),
                    "message": "没有需要取消勾选的 Mod"}
        remaining = [mod_id for mod_id in (self.config.selected_mods or [])
                     if mod_id not in set(drop)]
        names = {mod.id: mod.name for mod in self._mods()}
        dropped_names = [names.get(mod_id, mod_id) for mod_id in drop]
        self.config.selected_mods = remaining
        self.config.save()
        self._invalidate_mods()
        launcher._append_log(
            self.config,
            f"冲突处理：取消勾选 {'、'.join(dropped_names)}（保留 {len(keep_ids)} 个），重新生成控制器")
        summary: dict[str, Any] = {"skipped": True}
        if remaining:
            result = self.prepare(remaining)
            summary = {
                "patch_count": result.get("patch_count"),
                "action_count": result.get("action_count"),
            }
        return {
            "ok": True,
            "changed": True,
            "dropped": drop,
            "dropped_names": dropped_names,
            "kept": sorted(keep_ids),
            "selected": remaining,
            "prepare": summary,
            "message": ("已取消勾选 " + "、".join(dropped_names)
                        + ("；并重新生成了控制器" if remaining else "；已无选中 Mod，跳过生成")),
        }

    # ------------------------------------------------------------------
    # 公告 / 异常状态预警（仓库里的 alerts.json）
    # ------------------------------------------------------------------

    def prelaunch_alerts(self) -> dict[str, Any]:
        """「一键启动」前的异常状态检查：有 critical 预警就必须强制确认。

        与 `prelaunch_risks`（Mod 冲突）的分工：**本方法的数据来自仓库里的 `alerts.json`**
        （作者随时改、不用发版），而且**每次点一键启动都返回**（不记已读、没有开关）；
        前端会强制停留 `hold_seconds` 秒，并给三个选项：还原配置 / 保持配置但不启动 / 仍然启动。
        """
        from ... import alerts

        overview = alerts.overview(
            self.config,
            log=lambda message: launcher._append_log(self.config, message),
        )
        critical = list(overview.get("critical") or [])
        return {
            "blocking": bool(critical),
            "alerts": critical,
            "hold_seconds": int(overview.get("hold_seconds") or alerts.DEFAULT_HOLD_SECONDS),
        }

    def alert_action(self, alert_id: str = "", action: str = "") -> dict[str, Any]:
        """用户在异常状态弹窗里选的动作。

        * `restore` = **还原配置**（主选项）：关掉所有注入开关 + 把游戏目录第三方文件备份移走；
        * `hold` = 保持配置但不启动（什么都不动）；
        * `launch` = 仍然启动（只留日志痕迹）。
        """
        from ... import alerts

        ident = str(alert_id or "").strip()
        choice = str(action or "").strip().lower()
        if choice == "restore":
            result = alerts.safe_mode(
                self.config, log=lambda message: launcher._append_log(self.config, message)
            )
            launcher._append_log(self.config, f"异常状态预警「{ident}」：用户选择「还原配置」")
            return {"ok": bool(result.get("ok")), "action": "restore", "result": result}
        if choice == "hold":
            launcher._append_log(self.config, f"异常状态预警「{ident}」：用户选择「保持配置但不启动」")
            return {"ok": True, "action": "hold"}
        launcher._append_log(self.config, f"异常状态预警「{ident}」：用户选择「仍然启动」")
        return {"ok": True, "action": "launch"}

    def undo_alert_safe_mode(self) -> dict[str, Any]:
        """撤销「还原配置」：把注入开关恢复成还原前的样子（游戏目录文件用「一键还原」搬回）。"""
        from ... import alerts

        return alerts.undo_safe_mode(
            self.config, log=lambda message: launcher._append_log(self.config, message)
        )

    def announcements_seen(self, ids: list[str] | None = None) -> dict[str, Any]:
        """把弹过的公告标记为已读（**只对 info/warning 有意义**；critical 每次都要弹）。"""
        from ... import alerts

        alerts.mark_seen(self.config, ids)
        seen = {str(i) for i in (ids or [])}
        self._announcements = [a for a in self._announcements if str(a.get("id")) not in seen]
        return {"ok": True, "remaining": len(self._announcements)}

    def _file_watchdog(self) -> dict[str, Any] | None:
        """关键文件被反复删掉时给前端的提醒（用户 2026-10-01 要求）。

        **只读**：只做存在性判断 + 读历史计数，不下载、不补齐（补齐是自检的事）。
        判定规则见 `filewatch` 模块开头；**弹窗挂在一键启动那条路上**（前端负责）。

        这里顺手调一次 `filewatch.scan()`：它自带"**每个进程只真正采样一次**"的节流，
        所以重复调用是空操作 —— 但能保证"刚打开管理器、后台预热还没跑完就点一键启动"
        时也拿得到本进程的采样结果，而不是少算一次。
        """
        try:
            from ... import filewatch

            filewatch.scan(self.config)
            return filewatch.pending(self.config)
        except Exception:  # noqa: BLE001 —— 提醒功能坏掉绝不能影响界面
            return None

    def file_watchdog_ack(self, keys: list[str] | None = None) -> dict[str, Any]:
        """用户已经看过提醒 → 记下，避免下次启动重复弹同一件事。"""
        from ... import filewatch

        return filewatch.ack(self.config, list(keys or []))

    # ── 杀毒软件（2026-10-04 用户要求：「杀毒有没有办法处理，或者检测加弹窗」）──────
    # 与 `filewatch` 分工：那个回答"我们的文件是不是反复不见了"，这里回答
    # "**杀毒对哪个文件动过手**"（Defender 隔离清单里的真实路径）以及
    # "**把该放过的目录加进白名单**"。

    def _antivirus_snapshot(self) -> dict[str, Any] | None:
        """**只读缓存**，绝不在这里跑 PowerShell。

        为什么：`get_state()` 是界面每次刷新都会走的热路径，而一条 Defender 查询要
        1~3 秒 —— 挂在这儿会让"打开管理器"这一下明显卡住（用户对启动慢很敏感）。
        真正的检测走 `antivirus_check()`（前端在启动页异步调一次）。
        """
        from ... import antivirus

        return antivirus.cached()

    def antivirus_check(self) -> dict[str, Any]:
        """检测一次杀毒相关的事实，并按设置**顺手把白名单加好**。

        * 条数少、幂等、进程内只真跑一次（`antivirus.scan_once` 自带节流）；
        * 开关 `defender_exclusions_enabled` **默认开**（用户 2026-10-04：「3 默认开」）——
          发现该放过的目录不在白名单里就自动加上，而不是再弹一个窗让用户自己去点；
        * 非管理员 / 没有 Defender 时**如实返回 `supported=False`**，前端据此降级成"提示"。
        """
        from ... import antivirus

        try:
            return antivirus.scan_once(self.config, log=lambda m: launcher._append_log(self.config, m))
        except Exception as exc:  # noqa: BLE001 —— 这条线坏掉绝不能影响启动
            return {"supported": False, "note": f"检测失败：{exc}", "detections": [],
                    "missing": [], "exclusions": [], "wanted": [], "applied": None,
                    "admin": False}

    def antivirus_apply_exclusions(self) -> dict[str, Any]:
        """手动把该放过的目录加进 Defender 白名单（弹窗上的按钮走这条）。"""
        from ... import antivirus

        result = antivirus.apply_exclusions(
            self.config, log=lambda m: launcher._append_log(self.config, m))
        antivirus.reset_cache()          # 加了之后重新读一次，界面上的状态才是真的
        return result

    def antivirus_restore(self, path: str) -> dict[str, Any]:
        """把被隔离的文件从 Defender 隔离区还原回原位置。"""
        from ... import antivirus

        return antivirus.restore(self.config, path, log=lambda m: launcher._append_log(self.config, m))

    def collect_crash_report(self) -> dict[str, Any]:
        """立刻收集一次崩溃现场并写成报告（不等游戏退出）。"""
        from ... import crashwatch

        evidence = crashwatch.collect_evidence(self.config)
        path = crashwatch.write_report(self.config, evidence)
        return {
            "ok": True,
            "path": str(path),
            # ⚠️ **判据必须与包内报告 / 崩溃监控一致**（2026-10-02 修）：这里原本是
            # `bool(evidence.get("crash_sight"))` —— 那只表示"CrashSight 目录里有记录"，
            # 而游戏自己的 `reportException`（被捕获的异常）**每次运行都会打**，不等于崩溃。
            # 后果：正常退出也被判成「崩溃判定: CrashSight 记录到异常」，还会连带挂上
            # "Mod 资源冲突"的归因，让用户白去折腾 Mod（外部反馈 #11 就是这个现象：他的
            # 界面说崩溃，而同一份日志里写的是「未检测到崩溃（正常退出）」）。
            # 统一走 `crashwatch.is_crash`（只有真的上传了崩溃转储 uploadCrash 才算崩）。
            "crashed": crashwatch.is_crash(evidence),
            "crash_dirs": [c.get("report_dir") for c in (evidence.get("crashes") or [])],
        }
