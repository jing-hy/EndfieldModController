# SPDX-License-Identifier: AGPL-3.0-only
"""跑前跑后要给人看到的屏障：风险包、冲突、公告、崩溃与看门狗、杀软。"""
from __future__ import annotations

from typing import Any

from ... import diagnostics, launcher

from ...messages import msg
from ...usecases.session import preflight as uc_preflight


class RiskMixin:
    """跑前跑后要给人看到的屏障：风险包、冲突、公告、崩溃与看门狗、杀软。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def crash_bundle_status(self) -> dict[str, Any]:
        """前端轮询用：取走刚生成的崩溃包（含终末地日志的 zip），只提示一次。

        五个来源（崩溃包 / 强修复计数 / 注入通知）走**同一个轮询**带出去，免得前端为它们
        各开一条定时器；哪条算风险由预检用例层统一判（见 usecases/session/preflight.py）。
        """
        from ... import crashwatch, injecttrace

        fresh = crashwatch.take_bundle()
        notice = injecttrace.pending_notice()
        return {
            "watch": crashwatch.watch_state(),
            "fresh": fresh if uc_preflight.risk_from_crash_bundle(fresh) else None,
            "latest": crashwatch.latest_bundle(self.config),
            # 连续启动失败的计数 —— 与崩溃包**同一个轮询**里带出去，
            # 免得前端为它再开一条定时器（用户 2026-10-05 要求"连续 3 次失败就弹窗"）。
            "strong_repair": crashwatch.strong_repair_status(self.config),
            # 「这局游戏没带上 ReShade / Mod」（2026-11-30）：一键启动默认只打开 XXMI 窗口，
            # 用户若改从官方启动器进游戏，注入库里的 d3d12/d3d11 一个都不会进进程。
            # 以前只写日志 ⇒ 用户来问「ReShade 注入不进去」；这里带出去让界面主动说清楚。
            # **不清除**（前端按 key 去重、弹完调 dismiss_injection_notice）。
            "injection_notice": notice if uc_preflight.risk_from_injection(notice) else None,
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

        ⚠ 先做一次勾选清理（_prune_missing_selection）：用户手动删掉库里的文件之后，
        勾选里会留下"找不到的旧 id"，界面上显示"选中 0 个"却还在报冲突风险
        （2026-10-01 反馈的 bug）。

        ⚠ "要不要拦"与公告那条线**共用预检用例层的同一套判据**（risk_from_conflicts +
        launch_blocked）：以前这里直接用门面给的 blocking，与公告各判一套，两个入口对
        "同一件事"的说法会对不上。
        """
        from ... import crashwatch

        self._prune_missing_selection()
        risks = crashwatch.prelaunch_risks(self.config)
        found = uc_preflight.collect_risks(uc_preflight.risk_from_conflicts(risks))
        risks["blocking"] = uc_preflight.launch_blocked(found)
        return risks

    def conflict_groups(self) -> dict[str, Any]:
        """当前 Mod 资源冲突的**结构化**列表（每组含涉及的 Mod 名与库内 id）。

        给前端「选择要保留的 Mod」弹窗用 —— 用户 2026-10-01 要求：「如果确定是皮肤冲突
        导致崩溃，弹窗加个选项，一键关闭其中一个（自行选择）… 选择要保留的，**每组冲突
        单独下拉框**」。

        数据直接取最近一次自检落盘的冲突结论（已算好的事实）—— 这是**用户主动处理**
        冲突的入口，不该像"启动前提示"那样按当前 staging 过滤：进 Mod 库页点一次
        「生成控制器」就会刷新这份结论。
        """
        return self._conflict_state_report()

    def _conflict_state_report(self) -> dict[str, Any]:
        """读回最近一次自检的冲突结论（自检没写过就返回空，判据在预检用例层）。"""
        return uc_preflight.conflict_report(diagnostics.mod_conflict_state(self.config))

    def resolve_mod_conflicts(self, keep: list[str] | None = None) -> dict[str, Any]:
        """按用户的选择**取消勾选**冲突里没被保留的那些 Mod，然后重新生成控制器。

        用户 2026-10-01 要求：冲突时给"一键关闭其中一个（自行选择）"，弹窗里**每组一个
        下拉框**选要保留的。这里只改**勾选**（selected_mods）—— **绝不动用户的 Mod 库**
        （数据安全红线）；改完立刻跑一次 prepare() 把 staging 清干净，否则用户进游戏还是撞。
        该取消谁、要不要重新生成，由预检用例层 conflict_plan 算（这里只执行）。
        """
        plan = uc_preflight.conflict_plan(
            self._conflict_state_report(), keep, self.config.selected_mods)
        if plan.refuse:
            return {"ok": False, "message": plan.refuse}
        if not plan.drop:
            return {"ok": True, "changed": False, "dropped": [], "kept": list(plan.keep),
                    "message": msg("risk.no_conflicts_to_uncheck")}
        names = {mod.id: mod.name for mod in self._mods()}
        dropped_names = [names.get(mod_id, mod_id) for mod_id in plan.drop]
        self.config.selected_mods = list(plan.remaining)
        self.config.save()
        self._invalidate_mods()
        launcher._append_log(
            self.config,
            f"冲突处理：取消勾选 {'、'.join(dropped_names)}（保留 {len(plan.keep)} 个），已重铺 Mods")
        summary: dict[str, Any] = {"skipped": True}
        if plan.remaining:
            result = self.prepare(list(plan.remaining))
            summary = {
                "patch_count": result.get("patch_count"),
                "action_count": result.get("action_count"),
            }
        return {
            "ok": True,
            "changed": True,
            "dropped": list(plan.drop),
            "dropped_names": dropped_names,
            "kept": list(plan.keep),
            "selected": list(plan.remaining),
            "prepare": summary,
            "message": msg("risk.unchecked_mods", names="、".join(dropped_names),
                            tail=msg("risk.regenerated_controller") if plan.remaining
                            else msg("risk.no_mod_selected_skipped")),
        }

    # ------------------------------------------------------------------
    # 公告 / 异常状态预警（仓库里的 alerts.json）
    # ------------------------------------------------------------------

    def prelaunch_alerts(self) -> dict[str, Any]:
        """「一键启动」前的异常状态检查：有 critical 预警就必须强制确认。

        与 prelaunch_risks（Mod 冲突）的分工：**本方法的数据来自仓库里的 alerts.json**
        （作者随时改、不用发版），而且**每次点一键启动都返回**（不记已读、没有开关）；
        前端会强制停留 hold_seconds 秒，并给三个选项：还原配置 / 保持配置但不启动 / 仍然启动。

        "要不要拦"与 Mod 冲突那条线共用预检用例层的判据（risk_from_alerts + alerts_verdict）。
        """
        from ... import alerts

        overview = alerts.overview(
            self.config,
            log=self.session_ports.observe.log,
        )
        return uc_preflight.alerts_verdict(overview, alerts.DEFAULT_HOLD_SECONDS)

    def alert_action(self, alert_id: str = "", action: str = "") -> dict[str, Any]:
        """用户在异常状态弹窗里选的动作。

        * restore = **还原配置**（主选项）：关掉所有注入开关 + 把游戏目录第三方文件备份移走；
        * hold = 保持配置但不启动（什么都不动）；
        * launch = 仍然启动（只留日志痕迹）。

        "这次到底算哪个动作"由预检用例层 alert_choice 判（认不出的值一律按仍然启动）。
        """
        from ... import alerts

        ident = str(alert_id or "").strip()
        choice, label = uc_preflight.alert_choice(action)
        self.session_ports.observe.log(f"异常状态预警「{ident}」：用户选择「{label}」")
        if choice == "restore":
            result = alerts.safe_mode(self.config, log=self.session_ports.observe.log)
            return {"ok": bool(result.get("ok")), "action": "restore", "result": result}
        if choice == "hold":
            return {"ok": True, "action": "hold"}
        return {"ok": True, "action": "launch"}

    def undo_alert_safe_mode(self) -> dict[str, Any]:
        """撤销「还原配置」：把注入开关恢复成还原前的样子（游戏目录文件用「一键还原」搬回）。"""
        from ... import alerts

        return alerts.undo_safe_mode(self.config, log=self.session_ports.observe.log)

    def announcements_seen(self, ids: list[str] | None = None) -> dict[str, Any]:
        """把弹过的公告标记为已读（**只对 info/warning 有意义**；critical 每次都要弹）。"""
        from ... import alerts

        alerts.mark_seen(self.config, ids)
        self._announcements, remaining = uc_preflight.announcements_after_seen(
            self._announcements, ids)
        return {"ok": True, "remaining": remaining}

    def _file_watchdog(self) -> dict[str, Any] | None:
        """关键文件被反复删掉时给前端的提醒（用户 2026-10-01 要求）。

        **只读**：只做存在性判断 + 读历史计数，不下载、不补齐（补齐是自检的事）。
        「这次算不算要报警」由预检用例层 risk_from_watchdog 判（与崩溃包那边同一套口径）；
        **弹窗挂在一键启动那条路上**（前端负责）。

        这里顺手调一次 filewatch.scan()：它自带"**每个进程只真正采样一次**"的节流，
        所以重复调用是空操作 —— 但能保证"刚打开管理器、后台预热还没跑完就点一键启动"
        时也拿得到本进程的采样结果，而不是少算一次。
        """
        try:
            from ... import filewatch

            filewatch.scan(self.config)
            report = filewatch.pending(self.config)
        except Exception:  # noqa: BLE001 —— 提醒功能坏掉绝不能影响界面
            return None
        return report if uc_preflight.risk_from_watchdog(report) else None

    def file_watchdog_ack(self, keys: list[str] | None = None) -> dict[str, Any]:
        """用户已经看过提醒 → 记下，避免下次启动重复弹同一件事。"""
        from ... import filewatch

        return filewatch.ack(self.config, list(keys or []))

    # ── 杀毒软件（2026-10-04 用户要求：「杀毒有没有办法处理，或者检测加弹窗」）──────
    # 与 filewatch 分工：那个回答"我们的文件是不是反复不见了"，这里回答
    # "**杀毒对哪个文件动过手**"（Defender 隔离清单里的真实路径）以及
    # "**把该放过的目录加进白名单**"。

    def _antivirus_snapshot(self) -> dict[str, Any] | None:
        """**只读缓存**，绝不在这里跑 PowerShell。

        为什么：get_state() 是界面每次刷新都会走的热路径，而一条 Defender 查询要 1~3 秒
        —— 挂在这儿会让"打开管理器"这一下明显卡住（用户对启动慢很敏感）。
        真正的检测走 antivirus_check()（前端在启动页异步调一次）。
        """
        from ... import antivirus

        return antivirus.cached()

    def antivirus_check(self) -> dict[str, Any]:
        """检测一次杀毒相关的事实，并按设置**顺手把白名单加好**。

        * 条数少、幂等、进程内只真跑一次（antivirus.scan_once 自带节流）；
        * 开关 defender_exclusions_enabled **默认开**（用户 2026-10-04：「3 默认开」）——
          发现该放过的目录不在白名单里就自动加上，而不是再弹一个窗让用户自己去点；
        * 非管理员 / 没有 Defender 时**如实返回 supported=False**，前端据此降级成"提示"。
        """
        from ... import antivirus

        try:
            return antivirus.scan_once(self.config, log=self.session_ports.observe.log)
        except Exception:  # noqa: BLE001 —— 这条线坏掉绝不能影响启动
            return uc_preflight.antivirus_failure(self.session_ports)

    def antivirus_apply_exclusions(self) -> dict[str, Any]:
        """手动把该放过的目录加进 Defender 白名单（弹窗上的按钮走这条）。"""
        from ... import antivirus

        result = antivirus.apply_exclusions(
            self.config, log=self.session_ports.observe.log)
        antivirus.reset_cache()          # 加了之后重新读一次，界面上的状态才是真的
        return result

    def antivirus_restore(self, path: str) -> dict[str, Any]:
        """把被隔离的文件从 Defender 隔离区还原回原位置。"""
        from ... import antivirus

        return antivirus.restore(self.config, path, log=self.session_ports.observe.log)

    def collect_crash_report(self) -> dict[str, Any]:
        """立刻收集一次崩溃现场并写成报告（不等游戏退出）。

        ⚠️ **判据必须与包内报告 / 崩溃监控一致**（2026-10-02 修）：这里原本看的是
        "CrashSight 证据非空" —— 那只表示"游戏目录里有一份 CrashSight 记录"，而游戏
        自己的 reportException（被捕获的异常）**每次运行都会打**，不等于崩溃。
        后果：正常退出也被判成「崩溃判定: CrashSight 记录到异常」，还会连带挂上
        "Mod 资源冲突"的归因，让用户白去折腾 Mod。统一走 crashwatch.is_crash
        （只有真的上传了崩溃转储 uploadCrash 才算崩）。
        """
        from ... import crashwatch

        evidence = crashwatch.collect_evidence(self.config)
        path = crashwatch.write_report(self.config, evidence)
        return {
            "ok": True,
            "path": str(path),
            "crashed": crashwatch.is_crash(evidence),
            "crash_dirs": [item.get("report_dir") for item in (evidence.get("crashes") or [])],
        }
