# SPDX-License-Identifier: AGPL-3.0-only
"""注入与安全面：安全模式、代理切换、游戏目录审计/净化/还原、官方基线修复。

这一层只剩**适配**：洗参数 → 调 `usecases/session/preflight.py` → 把结果映射回 js_api 形状。
守卫链的顺序（反作弊安全模式 → 停注入 → 审计 → 备份净化 → 还原）只写在用例层
`GUARD_STEPS` 上：这里按 `guard_stage` 记下「第几步/共几步」，不再各写一套先后说明。
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Any

from ... import launcher, reshade_integration
from ...messages import msg
from ...usecases.session import preflight as uc_preflight


class InjectGuardMixin:
    """注入与安全面：安全模式、代理切换、游戏目录审计/净化/还原、官方基线修复。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    # ------------------------------------------------------------------
    # 守卫链第 1 步：反作弊安全模式 / 代理切换
    # ------------------------------------------------------------------

    def enable_anti_cheat_safe_mode(self) -> dict[str, Any]:
        log = self.session_ports.observe.log
        log(f"{uc_preflight.guard_stage('safe_mode')}：开反作弊安全模式 requested from UI")
        try:
            return launcher.enable_anti_cheat_safe_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("开反作弊安全模式", exc))
            raise

    def restore_anti_cheat_safe_mode(self) -> dict[str, Any]:
        log = self.session_ports.observe.log
        log("撤销反作弊安全模式 requested from UI")
        try:
            return launcher.restore_anti_cheat_safe_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("撤销反作弊安全模式", exc))
            raise

    def enable_d3d12_proxy_mode(self) -> dict[str, Any]:
        log = self.session_ports.observe.log
        log("d3d12 proxy mode requested from UI")
        try:
            return launcher.enable_d3d12_proxy_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("开 d3d12 代理模式", exc))
            raise

    def restore_d3d12_proxy_mode(self) -> dict[str, Any]:
        log = self.session_ports.observe.log
        log("restore d3d12 proxy mode requested from UI")
        try:
            return launcher.restore_d3d12_proxy_mode(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("撤销 d3d12 代理模式", exc))
            raise

    def game_multi_instance_status(self) -> dict[str, Any]:
        """防多开：当前是否有终末地在跑。"""
        try:
            return launcher.check_game_multi_instance(self.config)
        except Exception as exc:  # noqa: BLE001
            return {"running": False, "processes": [], "blocked": False,
                    "message": uc_preflight.failure_text(msg("preflight.action_check_multi_instance"), exc)}

    # ------------------------------------------------------------------
    # 守卫链第 3 步：游戏目录体检（game_clean）
    # ------------------------------------------------------------------

    def game_clean_audit(self) -> dict[str, Any]:
        """列出游戏目录里所有**原版不会有**的东西（proxy、plugin payload、插件日志…）。"""
        from ... import game_clean

        log = self.session_ports.observe.log
        try:
            report = game_clean.audit(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text(
                f"{uc_preflight.guard_stage('audit')}：游戏目录体检", exc))
            return uc_preflight.audit_failure(exc)
        # ⚠️ 两个字段是**给前端补齐的**（2026-10-04 修前后端不匹配）：设置页的「游戏目录体检」
        #    结果框读 `r.injections` 与 `r.multi_instance`，而 audit 只给 findings/counts
        #    ⇒ 界面上**恒显示"第三方注入文件：0 个"**、多实例警告永不出现。数据本来就有。
        report.update(uc_preflight.audit_extras(
            report.get("findings"),
            uc_preflight.multi_instance_count(self.game_multi_instance_status())))
        return report

    def game_clean_backup_and_clean(self, include_plugin_data: bool = True) -> dict[str, Any]:
        """先整体备份，再把游戏目录净化成原版（只移动不删除，可一键还原）。

        2026-11-29 用户实测（「按了还原游戏本体之后 poser 居然还注入了」）：净化只搬文件、
        不动开关 —— 游戏目录当场清干净，但 poser_injection 仍为 True，下一次「一键启动」又按
        开关把 plugin/poser.dll 与 loader proxy 铺回来。

        现在三件事一起做（判据在预检用例层）：
          1) 游戏正在跑就**直接拒绝**（"部分成功"正是上面那次误判的来源）；
          2) 净化成功就把所有会往游戏目录写东西的开关**同步关掉并落盘**；
          3) 净化失败明确说出"没完成"和失败项（含是谁锁着文件），不再只回"已移走 N 项"。
        """
        from ... import game_clean

        log = self.session_ports.observe.log
        if bool(self.game_running().get("running")):
            log(f"{uc_preflight.guard_stage('purge')}：游戏正在运行，已拒绝")
            return uc_preflight.restore_running_refusal()
        stopped = self._stop_restore_blockers()
        log(f"{uc_preflight.guard_stage('purge')}：备份并净化游戏目录 requested from UI")
        result = game_clean.backup_and_clean(
            self.config, log=log, include_plugin_data=bool(include_plugin_data),
            include_user_data=bool(include_plugin_data))
        log(str(result.get("message", "")))
        result["stopped_processes"] = stopped
        if not result.get("ok", True):
            explained = self._explain_restore_failure(result)
            if uc_preflight.should_retry_restore(explained):
                time.sleep(0.5)
                log("还原游戏本体：已结束占文件进程，自动重试一次…")
                retried = game_clean.backup_and_clean(
                    self.config, log=log, include_plugin_data=bool(include_plugin_data),
                    include_user_data=bool(include_plugin_data))
                retried["stopped_processes"] = stopped
                retried["killed_pids"] = explained.get("killed_pids") or []
                if not retried.get("ok", True):
                    return self._explain_restore_failure(retried)
                result = retried
            else:
                return explained
        disabled = self._disable_injection_switches_for_vanilla()
        result["switches_disabled"] = disabled
        result["message"] = (str(result.get("message") or "")
                             + uc_preflight.switches_disabled_suffix(disabled))
        return result

    def _stop_restore_blockers(self) -> list[str]:
        """还原前先收掉**会锁住游戏目录 dll** 的后台进程（官方启动器与它的 SDK）。

        现场（用户原话「还原游戏本体一直报错，但我游戏都没开」）：Endfield.exe 没在跑，但
        Games.exe / GameSDK.exe 把 d3dcompiler_47.dll、plugin/poser.dll 映射进了自己的进程
        ⇒ 移动时报 WinError 5 / WinError 32。收不掉也要继续试还原。
        """
        try:
            return list(launcher._stop_file_blockers_for_restore(self.config))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"结束占用进程失败（忽略）: {exc}", level="WARN")
            return []

    def _explain_restore_failure(self, result: dict[str, Any]) -> dict[str, Any]:
        """还原没做成：查明是谁锁着文件、该收的收掉，再把整段说明写回 result。"""
        log = self.session_ports.observe.log
        errors = uc_preflight.restore_errors(result)
        holders = self._locked_file_holders(result)
        # ★ 2026-11-29 用户要求「加个进程追踪，提示要关掉哪个」：真正锁文件的是游戏目录自带的
        #   PlatformProcess.exe —— 它不在托盘里、名字也不在任何名单中。属于"还原本来就该收掉的"
        #   那几个直接按 PID 结束；其它的只列出来让用户自己关。
        targets = uc_preflight.blocked_pids(holders, launcher._restore_blocker_images(self.config))
        killed = launcher._kill_process_ids(targets) if targets else []
        if killed:
            log("还原游戏本体：按持锁进程结束 " + "、".join(str(pid) for pid in killed))
        locked = uc_preflight.restore_files_locked(errors)
        result["locked_by"] = holders
        result["killed_pids"] = killed
        result["locked_by_other_process"] = locked
        result["message"] = uc_preflight.restore_incomplete_message(
            errors=errors, holders=holders, killed=killed, locked=locked)
        log("还原游戏本体未完成：" + "；".join(errors[:5]))
        return result

    def _disable_injection_switches_for_vanilla(self) -> list[str]:
        """还原为原版后，把「会往游戏目录写东西」的开关全部关掉并落盘。

        这些开关是**下次启动铺不铺**的唯一依据（只清文件不关开关，用户点完还原看起来
        "游戏干净了"，下一次「一键启动」又原样铺回去 ⇒ 他会以为还原无效）。该关哪些由
        预检用例层 vanilla_switch_keys 判（只列当前开着的，幂等）。
        """
        keys = uc_preflight.vanilla_switch_keys(lambda key: getattr(self.config, key, False))
        for key in keys:
            setattr(self.config, key, uc_preflight.vanilla_switch_value(key))
        if keys:
            try:
                self.config.save()
            except Exception as exc:  # noqa: BLE001
                self.session_ports.observe.log(f"还原后保存开关失败（内存已关）: {exc}", level="WARN")
            self.session_ports.observe.log("还原游戏本体：已关闭注入开关 " + "、".join(keys))
            if self.config.xxmi_launcher_path is not None:
                try:
                    launcher.configure_dlss5_injection(
                        self.config, enabled=bool(getattr(self.config, "dlss5_injection", False)), persist=False)
                except Exception as exc:  # noqa: BLE001
                    self.session_ports.observe.log(f"还原后刷新 XXMI 注入库失败（忽略）: {exc}", level="WARN")
        return keys

    def _locked_file_holders(self, result: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        """查「哪个进程锁着刚才没搬走的那些文件」（Restart Manager，2026-11-29）。

        把 backup_and_clean 回传的失败项映射成绝对路径再查；查不到就返回空 —— 它不是判据，
        只是提示来源。
        """
        from ... import winlocks

        game_dir = Path(str(result.get("game_dir") or ""))
        paths = [game_dir / str((item or {}).get("relative") or "")
                 for item in (result.get("failed") or [])
                 if str((item or {}).get("relative") or "") and str(game_dir)]
        return winlocks.lock_holders(paths) if paths else {}

    # ------------------------------------------------------------------
    # 守卫链第 5 步：从备份还原游戏目录
    # ------------------------------------------------------------------

    def game_clean_restore(self, stamp: str = "") -> dict[str, Any]:
        """从备份还原游戏目录（回到净化前）。"""
        from ... import game_clean

        log = self.session_ports.observe.log
        if bool(self.game_running().get("running")):
            return uc_preflight.restore_running_refusal()
        log(f"{uc_preflight.guard_stage('restore')}：从备份还原游戏目录 requested from UI")
        return game_clean.restore(self.config, stamp=stamp, log=log)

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
            self.session_ports.observe.log(uc_preflight.failure_text("读取官方基线状态", exc))
            return {"ok": False, "has_baseline": False, "files": [],
                    "message": uc_preflight.failure_text(msg("preflight.action_read_baseline_status"), exc)}

    # 2026-12-04 删除：`game_original_backup`（本地副本采集）随「不再从游戏里搬备份」一起下线。
    # 原版基线现在只来自官方接口，见下面的 game_original_fetch_official。

    def game_original_check(self) -> dict[str, Any]:
        """手动跑一次「启动前核对」（与一键启动同一套逻辑）。"""
        from ... import game_original

        log = self.session_ports.observe.log
        log("check game original baseline requested from UI")
        try:
            return game_original.preflight(self.config, log=log)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("核对官方基线", exc))
            raise

    def game_original_open_dir(self) -> dict[str, Any]:
        """在资源管理器里打开基线目录（不存在就如实报错，不自动创建）。"""
        from ... import game_original

        path = game_original.base_dir(self.config)
        if not path.is_dir():
            return {"ok": False, "message": msg("game_original.base_dir_missing", path=path)}
        try:
            os.startfile(str(path))  # type: ignore[attr-defined]
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": uc_preflight.failure_text(msg("preflight.action_open_baseline_dir"), exc)}
        return {"ok": True, "message": msg("common.opened_path", path=path)}

    def game_original_import_official(self, json_path: str = "") -> dict[str, Any]:
        """导入官方清单 JSON（预留接口：抓包得到的 latest_games 可直接喂进来）。"""
        from ... import game_original

        log = self.session_ports.observe.log
        log(f"import official baseline: {json_path!r}")
        try:
            return game_original.import_official(self.config, json_path)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("导入官方基线", exc))
            return {"ok": False, "message": uc_preflight.failure_text(msg("preflight.action_import_baseline"), exc)}

    def game_original_fetch_official(self) -> dict[str, Any]:
        """从官方接口拉一次基线（设置页「获取官方基线」按钮；**只在这个动作里联网**）。"""
        from ... import game_original

        log = self.session_ports.observe.log
        log("fetch official baseline from launcher api")
        try:
            return game_original.fetch_official(self.config, log=log)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("获取官方基线", exc))
            return {"ok": False, "message": uc_preflight.failure_text(msg("preflight.action_fetch_baseline"), exc)}

    def game_original_plan_repair(self) -> dict[str, Any]:
        """核对「游戏目录 vs 官方」，给出修复计划（只读；没有官方基线时会先拉一次）。"""
        from ... import game_original

        log = self.session_ports.observe.log
        log("plan repair against official baseline")
        try:
            return game_original.plan_repair(self.config, log=log)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("核对官方文件大小", exc))
            return {"ok": False, "state": "error", "need_download": [], "need_remove": [],
                    "message": uc_preflight.failure_text(msg("preflight.action_verify_official_sizes"), exc)}

    _OFFICIAL_MAX_RETRIES = 3
    _OFFICIAL_DOWNLOAD_TIMEOUT = 30

    def game_original_apply_repair(self) -> dict[str, Any]:
        """执行修复：后台把「与官方大小不符」的文件逐个补回，跑完再复检一次。

        用户 2026-12-04 的口径：修复进度要能在**下载页**看见、跑完再检查大小，还对不上就提示
        「可能存在其他未完全还原项，请通过官方启动器修复剩余部分」。
        """
        from ... import game_clean, game_original

        with self._official_lock:
            if (self._official_task or {}).get("running"):
                return {"ok": False, "message": msg("game_original.repair_already_running")}
        if game_clean._game_running():
            return {"ok": False, "message": msg("game_original.game_running_exit_first")}
        self._stop_restore_blockers()
        plan = game_original.plan_repair(
            self.config, log=self.session_ports.observe.log)
        state = str(plan.get("state") or "")
        if state in uc_preflight.VERIFY_FAILED_STATES:
            return plan
        probe_failed = list(plan.get("probe_failed") or [])
        pending = list(plan.get("need_download") or [])
        if probe_failed and not pending:
            # 拉取不到官方文件信息时不能提前净化，也不能报 nothing_to_do（否则前端会误以为
            # 已与官方一致而直接继续启动 XXMI）。
            return {"ok": False, "state": "probe_failed", "plan": plan,
                    "message": str(plan.get("message")
                                   or msg("baseline.probe_failed_summary", count=len(probe_failed)))}
        if plan.get("need_remove"):
            game_clean.backup_and_clean(self.config, log=self.session_ports.observe.log)
        items = [{
            "relative": item.get("relative"),
            "status": "等待中",
            "size": int(item.get("official_size") or 0),
            "local_size": int(item.get("local_size") or 0),
            "message": "",
        } for item in pending]
        self._official_cancel.clear()
        with self._official_lock:
            self._official_task = {
                "running": bool(items),
                "cancelled": False,
                "items": items,
                "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "done_bytes": 0,
                "total_bytes": sum(int(item.get("size") or 0) for item in items),
                "speed_bps": 0.0,
                "message": (msg("game_original.repairing_files", count=len(items)) if items
                            else str(plan.get("message") or msg("game_original.matches_official"))),
                "log": [],
            }
        if not items:
            if plan.get("ok") is False:
                return {"ok": False, "state": state or "probe_failed", "plan": plan,
                        "message": str(plan.get("message") or "")}
            return {"ok": True, "nothing_to_do": True, "plan": plan,
                    "message": str(plan.get("message") or "")}
        threading.Thread(target=self._official_repair_worker, daemon=True).start()
        return {"ok": True, "queued": len(items), "plan": plan,
                "message": msg("game_original.repair_started", count=len(items))}

    def game_original_cancel_repair(self) -> dict[str, Any]:
        """取消正在进行的官方文件修复，避免网络阻塞时一直卡在下载中。"""
        self._official_cancel.set()
        with self._official_lock:
            task = self._official_task
            if task and task.get("running"):
                task["cancelled"] = True
                task["message"] = msg("game_original.repair_cancelling")
                for item in task.get("items") or []:
                    if str(item.get("status") or "") == "等待中":
                        item["status"] = "已取消"
        self.session_ports.observe.log("官方文件修复：用户请求取消")
        return {"ok": True, "cancelled": True,
                "message": msg("game_original.repair_cancelled")}

    def _download_official_with_retry(self, relative: str, expected_size: int,
                                      item: dict[str, Any], log: Any) -> dict[str, Any]:
        from ... import game_original

        result: dict[str, Any] = {"ok": False, "message": ""}
        task = self._official_task
        base_done = sum(
            int(it.get("received") or (it.get("size") if str(it.get("status") or "") == "已完成" else 0) or 0)
            for it in (task.get("items") or []) if it is not item
        ) if task else 0
        started_at = time.time()

        def _on_progress(written: int, _total: int) -> None:
            item["received"] = int(written)
            if task is not None:
                cur_done = base_done + int(written)
                task["done_bytes"] = cur_done
                elapsed = max(0.05, time.time() - started_at)
                task["speed_bps"] = float(written) / elapsed

        for attempt in range(1, self._OFFICIAL_MAX_RETRIES + 1):
            if self._official_cancel.is_set():
                return {"ok": False, "cancelled": True,
                        "message": msg("game_original.repair_cancelled")}
            item["status"] = ("下载中" if attempt == 1
                              else f"重试中 ({attempt}/{self._OFFICIAL_MAX_RETRIES})")
            item["received"] = 0
            started_at = time.time()
            try:
                result = game_original.download_official_file(
                    self.config,
                    relative,
                    timeout=self._OFFICIAL_DOWNLOAD_TIMEOUT,
                    expected_size=expected_size,
                    log=log,
                    cancel_check=self._official_cancel.is_set,
                    on_progress=_on_progress,
                )
            except Exception as exc:  # noqa: BLE001
                result = {"ok": False, "message": str(exc)}
            if result.get("ok") or result.get("cancelled") or self._official_cancel.is_set():
                return result
            if attempt < self._OFFICIAL_MAX_RETRIES:
                log(f"官方补回 {relative} 失败，第 {attempt + 1} 次自动重试…（{result.get('message') or ''}）")
                if self._official_cancel.wait(float(attempt)):
                    return {"ok": False, "cancelled": True,
                            "message": msg("game_original.repair_cancelled")}
        return result

    def _official_repair_worker(self) -> None:
        """官方文件修复的后台线程：**逐项下载（失败自动重试 + 可取消）→ 复检 → 收尾**。"""
        from ... import game_original

        log = self.session_ports.observe.log
        task = self._official_task
        if task is None:
            return
        try:
            for item in task.get("items") or []:
                if self._official_cancel.is_set():
                    item["status"] = "已取消"
                    item["message"] = msg("game_original.repair_cancelled")
                    continue
                relative = str(item.get("relative") or "")
                started = time.time()
                result = self._download_official_with_retry(
                    relative, int(item.get("size") or 0), item, log)
                if result.get("cancelled") or self._official_cancel.is_set():
                    item["status"] = "已取消"
                    item["message"] = msg("game_original.repair_cancelled")
                    continue
                item["status"] = "已完成" if result.get("ok") else "失败"
                item["message"] = str(result.get("message") or "")
                if result.get("ok"):
                    task["done_bytes"] = int(task.get("done_bytes") or 0) + int(result.get("size") or 0)
                task["speed_bps"] = float(result.get("size") or 0) / max(0.001, time.time() - started)
            if self._official_cancel.is_set():
                task["cancelled"] = True
                task["message"] = msg("game_original.repair_cancelled")
                return
            # ★ 复检（用户要求「下载完再检查大小」）：重跑一次计划，只看还剩几项。
            verify = game_original.plan_repair(self.config, log=log)
            remaining = uc_preflight.verify_remaining(verify)
            task["verify"] = {
                "state": verify.get("state"),
                "anchor_state": verify.get("anchor_state"),
                "remaining": remaining,
                "message": verify.get("message"),
            }
            task["message"] = uc_preflight.official_verify_message(verify, remaining)
        except Exception as exc:  # noqa: BLE001
            log(f"官方文件修复线程异常：{exc}", level="ERROR")
            task["message"] = msg("game_original.repair_failed", error=exc)
        finally:
            task["speed_bps"] = 0.0
            task["running"] = False

    def game_original_purge_backup(self) -> dict[str, Any]:
        """清理旧的本地备份副本（2026-12-04：不再从游戏里搬，官方 CDN 才是唯一真源）。"""
        from ... import game_original

        try:
            return game_original.purge_legacy_backup(
                self.config, log=self.session_ports.observe.log)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": uc_preflight.failure_text(msg("preflight.action_purge_legacy_backup"), exc)}

    # ------------------------------------------------------------------
    # 守卫链第 2 步：停注入 / 恢复注入
    # ------------------------------------------------------------------

    def audit_game_injections(self) -> dict[str, Any]:
        """Report third-party loader DLLs / plugin payloads in the game folder.

        A proxy named `d3dcompiler_47.dll`/`vulkan-1.dll`/... both replaces the genuine
        system module and injects `plugin/*.dll` into the game. Such leftovers invalidate
        every crash report, so the UI surfaces them.
        """
        try:
            return reshade_integration.audit_game_dir_injections(self.config)
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "suspicious": [], "disabled": [],
                    "message": uc_preflight.failure_text(msg("preflight.action_audit_game_injections"), exc)}

    def clear_all_game_injections(self) -> dict[str, Any]:
        """**清除游戏目录里所有第三方注入**（先备份，可一键还原）—— 手动触发版。

        用户 2026-10-04 原话：「一键还原终末地清除所有第三方注入，**默认开**，开了之后
        **不管是不是管理器注入的，都要去掉（要备份）**」。

        与「启动前自动清除」开关**共用同一条实现**（game_clean.backup_and_clean）：proxy DLL、
        plugin 下的 dll、d3dx.ini、ShaderFixes、OptiScaler、ReShade 残留…判定依据是"原版会不会
        有这个文件"，所以不管是谁铺的都会被移走；移走前先整体备份，随时可还原。
        """
        from ... import game_clean

        log = self.session_ports.observe.log
        log("clear all game injections requested from UI")
        try:
            result = game_clean.backup_and_clean(self.config, log=log)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("清除游戏目录注入", exc))
            raise
        message = uc_preflight.cleared_injections_message(result)
        if message:
            result["message"] = message
        return result

    def restore_all_game_injections(self) -> dict[str, Any]:
        """把上一次「清除所有第三方注入」搬走的东西**原样放回**（按备份清单）。"""
        from ... import game_clean

        log = self.session_ports.observe.log
        if bool(self.game_running().get("running")):
            return uc_preflight.restore_running_refusal()
        log(f"{uc_preflight.guard_stage('restore')}：撤销清除 requested from UI")
        try:
            return game_clean.restore(self.config, log=log)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("撤销清除", exc))
            raise

    def game_backups(self) -> dict[str, Any]:
        """列出游戏目录备份（给"撤销清除"挑用；也用于排查"备份在哪"）。"""
        from ... import game_clean

        try:
            return {"ok": True, "backups": game_clean.list_backups(self.config)}
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "backups": [],
                    "message": uc_preflight.failure_text(msg("preflight.action_list_game_backups"), exc)}

    def clean_game_injections(self) -> dict[str, Any]:
        """Park loader proxies next to the game and restore the original module."""
        log = self.session_ports.observe.log
        log(f"{uc_preflight.guard_stage('stop_injection')}：停注入 requested from UI")
        try:
            result = reshade_integration.disable_game_dir_injections(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("停注入", exc))
            raise
        for line in uc_preflight.clean_injection_logs(result):
            log(line)
        return result

    def restore_game_injections(self) -> dict[str, Any]:
        """Undo :meth:`clean_game_injections` from its manifest."""
        log = self.session_ports.observe.log
        log(f"{uc_preflight.guard_stage('restore')}：恢复注入 requested from UI")
        try:
            return reshade_integration.restore_game_dir_injections(self.config)
        except Exception as exc:  # noqa: BLE001
            log(uc_preflight.failure_text("恢复注入", exc))
            raise
