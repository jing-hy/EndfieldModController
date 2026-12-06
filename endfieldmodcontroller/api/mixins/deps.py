# SPDX-License-Identifier: AGPL-3.0-only
"""依赖报告与批量安装/更新进度。"""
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


class DepsMixin:
    """依赖报告与批量安装/更新进度。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _dependency_report(self):
        mods = self._mods()
        selected = set(self.config.selected_mods or [])
        if selected:
            mods = [mod for mod in mods if mod.id in selected or mod.is_dependency]
        report = dependencies.dependency_report(
            self.config.library_path,
            mods,
            self.config.dependency_manifest_path,
        )
        report.setdefault("manifest", {}).update(runtime_deps.builtin_report(self.config))
        # 随包分发的 DLSS 运行库 / DLSS5 组件（压缩分卷，缺失时首次启动自动展开）
        # Lite 跳过这两段：它们列的全是 ReShade / DLSS5 侧组件（本版本不装也不展开）。
        if not edition.is_lite():
            try:
                report["manifest"].update(runtime_assets.asset_report(self.config))
            except Exception:  # noqa: BLE001
                pass
            # 有公开上游的 DLSS5 组件（可在依赖页一键在线安装）
            try:
                report["manifest"].update(dlss5_fetcher.component_report(self.config))
            except Exception:  # noqa: BLE001
                pass
        # 乳摇插件也作为一个依赖项出现在列表里（与其他依赖同构，不单列按钮）
        try:
            from ... import secondary_motion as sbm_mod
            from ... import updates as updates_mod

            state = sbm_mod.status(self.config)
            local = updates_mod._sbm_local_version(self.config)
            report["manifest"]["secondary_motion"] = {
                "display": "ShakingBreastManager（次级运动插件）",
                # 版本号读不到（工具目录没配 / 文件被删）时**只显示「已安装」** ——
                # 用户 2026-10-03：「已安装（版本号读不到）就不要显示版本号就行」。
                # 读不到版本是内部细节，摆到状态列里只会让人以为装坏了。
                "status": (f"v{local} 已安装" if (state["manager_exists"] and local)
                           else ("已安装" if state["manager_exists"]
                                 else "未安装（点上方「自动安装/更新」会从官方仓库拉取并装好）")),
                "present": bool(state["manager_exists"]),
                "required": False,
                "source": "GitHub Sp1cHless/Arknights-Endfield-Plugin-Secondary-bodyphysics",
                "install_dir": state.get("tool_dir") or "",
            }
        except Exception:  # noqa: BLE001
            pass
        # ⚠️ 2026-10-19：EndfieldJiggle（触摸形变 Mod）**不再作为依赖页组件列出** ——
        # 用户要求「触摸 mod 移出自带、自动识别进辅助 mod」：它现在装在 Mod 库里，
        # 在「辅助 Mod」页用普通勾选开关；更新入口在它卡片的「⋯ → 更新到最新版」。
        # 「本管理器」也作为一项依赖并列显示，而且**排在最上面**（用户要求）
        try:
            manifest = {"endfieldmodcontroller": self._app_dependency_entry()}
            manifest.update(report.get("manifest") or {})
            report["manifest"] = manifest
        except Exception:  # noqa: BLE001
            pass
        return report

    def dependency_status(self) -> dict[str, Any]:
        return self._dependency_report()

    def update_dependencies(self, dry_run: bool = True) -> dict[str, Any]:
        manifest = dependencies.load_manifest(self.config.dependency_manifest_path)
        results = dependencies.update_all(manifest, self.config.library_path, dry_run=dry_run)
        return {"dry_run": dry_run, "results": [r.__dict__ for r in results]}

    def start_dependency_update(self, dry_run: bool = False, only_missing: bool = False, include_builtin: bool = False) -> dict[str, Any]:
        # 正在跑的是**自更新**时不接手（它马上要退出程序换 exe，这时开组件下载没有意义）——
        # 明确拒绝并落日志，别让用户以为"点了更新组件"（2026-10-16）。
        if (self._dep_task or {}).get("app_update"):
            busy = self._dep_busy_result("更新组件")
            if busy is not None:
                return busy
        if self._dep_task and self._dep_task.get("running"):
            return self.get_dependency_progress()
        self._dep_task = {
            "running": True,
            "dry_run": dry_run,
            "only_missing": only_missing,
            "include_builtin": include_builtin,
            "current": 0,
            "total": 0,
            "percent": 0.0,
            "message": "准备安装缺失依赖..." if only_missing else "准备中...",
            "log": [],
            "results": [],
        }

        progress, byte_progress, bump = self._make_dep_progress()

        def worker() -> None:
            assert self._dep_task is not None
            try:
                if include_builtin:
                    self._dep_task["total"] = 3          # 只有 XXMI / XXMI-Libs / EFMI
                    self._dep_task["current"] = 0
                    # 同上：显式点「安装内置组件」也要真的装（force=True）
                    results = runtime_deps.ensure_all(self.config, progress, force=True,
                                                          log=lambda m: launcher._append_log(self.config, m))
                    self._dep_task["results"] = [result.__dict__ for result in results]
                    self._dep_task["current"] = len(results)
                    self._dep_task["percent"] = 100.0
                    self._dep_task["message"] = "内置运行环境已处理"
                    return
                manifest = dependencies.load_manifest(self.config.dependency_manifest_path)
                if only_missing:
                    mods = self._mods()
                    selected = set(self.config.selected_mods or [])
                    if selected:
                        mods = [mod for mod in mods if mod.id in selected or mod.is_dependency]
                    required = core.collect_required_dependency_names(mods)
                    manifest = dependencies.select_missing_dependencies(manifest, self.config.library_path, required)
                # 本次要处理的依赖项数就是分母（这条路径只装依赖清单，不含其它阶段）
                self._dep_task["total"] = max(len(manifest), 1)
                self._dep_task["current"] = 0
                results = dependencies.update_all(
                    manifest,
                    self.config.library_path,
                    dry_run=dry_run,
                    progress=progress,
                    byte_progress=byte_progress,
                )
                self._dep_task["current"] = len(results)
                # 完成时对齐：保证"100%"和"N/N 项"一致（过程中不动分母，见 stage/进度回调）
                self._dep_task["total"] = max(len(results), 1)
                self._dep_task["results"] = [r.__dict__ for r in results]
                self._dep_task["percent"] = 100.0
                self._dep_task["message"] = "完成"
            except Exception as exc:  # noqa: BLE001
                self._dep_task["message"] = f"失败: {exc}"
                self._dep_task["log"].append(f"失败: {exc}")
            finally:
                self._dep_task["running"] = False

        threading.Thread(target=worker, name="mc-dependency-update", daemon=True).start()
        return self.get_dependency_progress()

    def _make_dep_progress(self):
        """构造 (progress, byte_progress, bump) 三件套，供依赖任务使用。

        全局进度 = **已完成项数 / 预估总项数**，覆盖全部下载阶段：随包资产、
        XXMI/XXMI-Libs/EFMI、DLSS5 在线组件、依赖清单、乳摇。

        为什么这么做（2026-10-01 用户反馈「进度条和实际下载不符，现在进度条只管 3 个组件，
        我需要全都管」）：以前每个模块通过 `progress(current, total, …)` **各自覆盖**
        `task["total"]`，谁最后调用谁说了算 —— 最后调的是 `runtime_deps.ensure_all`（它报
        `total=3`），于是进度条就只剩"3 个组件"。现在各模块报的 (current,total) **只用于
        显示"当前在做什么"**，全局进度改由 `bump()` 按实际完成的项数累加。
        """

        def progress(current: int, total: int, key: str, status: str) -> None:
            task = self._dep_task
            if task is None:
                return
            task["message"] = f"{key}: {status}"
            task["log"].append(f"{key}: {status}")

        def byte_progress(index: int, total: int, key: str, received: int, expected: int) -> None:
            task = self._dep_task
            if task is None:
                return
            done = int(task.get("current", 0))
            total_items = max(int(task.get("total", 0)), 1)
            inner = (received / expected) if expected else 0.0
            # **字节口径**：累计"已下字节 / 预期总字节"，前端进度条优先用它 ——
            # 用户 2026-10-03：「进度条不要一卡一卡的，应该跟着实际大小走」。
            # 原因：项数口径下 138 MB 的资产包**只算 1 项**，进度条涨到 1/N 就停住，
            # 直到那一项整个下完才跳一下，看起来就是"一卡一卡"。
            # ⚠️⚠️ **必须按组件 key 记账，绝不能直接累加**（2026-10-07 用户报「88968.2 MB /
            # 246303.5 MB 这下载又是啥 bug」——在「依赖更新」里看到的）：
            # 这个回调是**每 256 KB 调一次**（见 `dependencies._download` 的读取循环），
            # 而 `received` / `expected` 给的是"**当前这一个文件**的累计已下值 / 总大小"。
            # 直接累加 ⇒ 一个 240 MB 的包下完时会滚成 240 MB × ≈960 次 ≈ **230 GB**
            # （实测显示 246303.5 MB，真实是 240.5 MB，正好虚高约 1024 倍；分子 88968.2 MB
            # 对应的真实值是 86.9 MB，两者百分比仍一致，所以肉眼看着"进度对、数字疯了"）。
            # 正确口径：**同一个 key 反复回调就覆盖那一条**，只有换了组件（新 key）
            # 才把上一项的最终值并进总量 —— 这样"一键更新"跨组件仍然累加得对。
            ledger = task.setdefault("_byte_ledger", {})
            prev_received, prev_expected = ledger.get(key) or (0, 0)
            ledger[key] = (int(received), int(expected))
            task["computed_bytes"] = max(
                0, int(task.get("computed_bytes", 0)) - int(prev_received) + int(received))
            if expected:
                task["expected_bytes"] = max(
                    0, int(task.get("expected_bytes", 0)) - int(prev_expected) + int(expected))
            # 项数口径保留（某些下载拿不到 Content-Length 时它仍可用）
            task["percent"] = min(99.0, (done + min(max(inner, 0.0), 1.0)) / total_items * 100.0)
            exp_all = int(task.get("expected_bytes", 0))
            if exp_all > 0:
                # ⚠️ **取一位小数**（2026-10-03 用户报「23.76781745624384% 这是什么百分数」）——
                # 原来这里直出浮点，前端模板 `{{ percent }}%` 原样显示一长串小数。
                # 后端保留一位（内部排序/比较够用），**显示一律由前端取整**。
                task["byte_percent"] = round(min(99.0, task["computed_bytes"] / exp_all * 100.0), 1)
            if expected:
                task["message"] = f"{key}: {received / 1048576:.1f}/{expected / 1048576:.1f} MB"
            else:
                task["message"] = f"{key}: 下载中 {received / 1048576:.1f} MB"

            # 实时速度（依赖页顶部那个卡片）：用前后两次采样的字节差 / 时间差。
            # 指数平滑一下，否则数字会随每个分块剧烈跳动、看不出趋势。
            import time as _t

            now = _t.time()
            prev_bytes, prev_at = task.get("_speed_bytes"), task.get("_speed_at")
            if prev_bytes is not None and prev_at is not None and now > prev_at:
                instant = (int(received) - int(prev_bytes)) / (now - prev_at)
                if instant >= 0:
                    old_speed = float(task.get("speed_bps") or 0.0)
                    task["speed_bps"] = instant if old_speed <= 0 else old_speed * 0.6 + instant * 0.4
            task["_speed_bytes"] = int(received)
            task["_speed_at"] = now
            task["bytes_received"] = int(received)

        def bump(count: int = 1, label: str = "") -> None:
            """某个阶段完成：把已完成项数加上 count 并刷新全局进度。"""
            task = self._dep_task
            if task is None:
                return
            task["current"] = int(task.get("current", 0)) + max(int(count), 0)
            task["total"] = max(int(task.get("total", 0)), task["current"], 1)
            task["percent"] = min(99.0, task["current"] / task["total"] * 100.0)
            if label:
                task["message"] = label

        return progress, byte_progress, bump

    def _estimate_update_total(self) -> int:
        """预估"一键更新"总共要处理多少项（用于进度条的分母）。"""
        # ⚠️ 2026-10-03 校准：**不要写 `len(...) or 1`**。
        # 用户实测「一键更新完成：实际 14 项，预估 9 项（预估公式待校准）」，
        # 我把 dry_run 的 14 项真值逐项对齐后发现：随包资产(5) + 内置(4) + dlss5 组件(3)
        # + 乳摇(1) + Poser(1) = 14 **完全正确**，多出来的那一项就是
        # `len(依赖清单) or 1` —— 清单为空时 `0 or 1` **凭空加了 1 项**。
        # 依赖清单为空 = 真的没有要处理的依赖项，就该加 0。
        est = 0
        # Lite 不含 ReShade：随包资产与 DLSS5 组件这两类**一项都不会跑**，分母里也不能算，
        # 否则进度条永远到不了 100%（"完成，但总差几项"那种假失败）。
        lite = edition.is_lite()
        if not lite:
            try:
                est += len(runtime_assets.manifest_entries(self.config))
            except Exception:  # noqa: BLE001 - 读不到就当没有，别虚报
                pass
        if self.config.use_builtin_runtime:
            est += 4                                  # XXMI / XXMI-Libs / EFMI / Poser
        if not lite:
            est += len(dlss5_fetcher.COMPONENTS)      # ReShade 底座 / DLSS5-Feeder / iMMERSE
        try:
            est += len(dependencies.load_manifest(self.config.dependency_manifest_path))
        except Exception:  # noqa: BLE001
            pass
        est += 1                                      # 乳摇（第三方工具）
        est += 1                                      # Endfield Poser（第三方插件）
        est += 1                                      # EndfieldJiggle（触摸形变 Mod，EFMI Mod 包）
        return max(est, 1)

    def start_full_update(self, dry_run: bool = False) -> dict[str, Any]:
        # 同 `start_dependency_update`：正在跑自更新时明确拒绝而不是静默返回它的进度。
        if (self._dep_task or {}).get("app_update"):
            busy = self._dep_busy_result("一键更新组件")
            if busy is not None:
                return busy
        if self._dep_task and self._dep_task.get("running"):
            return self.get_dependency_progress()
        self._dep_task = {
            "running": True,
            "dry_run": dry_run,
            "only_missing": False,
            "include_builtin": True,
            "full": True,
            "current": 0,
            "total": 0,
            "percent": 0.0, "byte_percent": 0.0, "computed_bytes": 0, "expected_bytes": 0,
            "message": "准备自动安装/更新...",
            "log": [],
            "results": [],
        }

        progress, byte_progress, bump = self._make_dep_progress()

        def worker() -> None:
            assert self._dep_task is not None
            from types import SimpleNamespace as _NS
            try:
                launcher._append_log(self.config, "[组件] 一键更新：开始（先读依赖清单与 Mod 库）")
                # 全局进度分母：**一开始就按"实际要处理的项数"算好，中途不再变动**。
                # 用户 2026-10-01 反馈「从 0 开始最开始是共 11 项，然后 12 项搞好又变成 12 项」
                # —— 原因是用"预估"当分母，而真实运行时会按"只装缺失的"过滤依赖项，
                # 到结束时我又把分母校正成实际值，于是数字中途跳变。现在提前算准。
                manifest_all = dependencies.load_manifest(self.config.dependency_manifest_path)
                mods_for_deps = self._mods()
                selected_for_deps = set(self.config.selected_mods or [])
                if selected_for_deps:
                    mods_for_deps = [m for m in mods_for_deps
                                     if m.id in selected_for_deps or m.is_dependency]
                required_names = core.collect_required_dependency_names(mods_for_deps)
                missing_specs = dependencies.select_missing_dependencies(
                    manifest_all, self.config.library_path, required_names)
                combined_specs = {key: spec for key, spec in manifest_all.items() if spec.enabled}
                combined_specs.update(missing_specs)
                try:
                    # ⚠️ **不要写 `len(...) or 1`**（2026-10-04 修）：清单为空 = 真的没有要
                    # 处理的项，`0 or 1` 会**凭空把分母加 1**，于是完成时"100%"和"N/N 项"
                    # 对不上（多出的一项永远补不齐）。`_estimate_update_total()` 里已经因为
                    # 同一个写法踩过一次并留了注释，这里是漏改的同一处。
                    asset_count = len(runtime_assets.manifest_entries(self.config))
                except Exception:  # noqa: BLE001
                    asset_count = 0
                self._dep_task["total"] = max(
                    len(combined_specs), 1,
                ) + 3 + len(dlss5_fetcher.COMPONENTS) + asset_count + 1
                # 把预估值单独留一份：完成时用它和实际项数比对，差得多就说明预估公式要校准
                self._dep_task["estimated_total"] = self._dep_task["total"]
                self._dep_task["current"] = 0
                results = []
                # 每阶段新增了几项：写进日志，用来校准"分母应该固定成多少"。
                # 用户要求「总项目应该是固定值，如果检查了没问题也计入」—— 要满足它，
                # 就得先知道哪个阶段最后少产出了条目（见完成分支的比对日志）。
                _stage_mark = [0]

                def _phase(label: str):
                    """阶段计时（2026-11-07）：把「在做哪一步 / 用了多久」写进**用户看得到**的日志。

                    用户报「更新依赖，为什么最开始一下这么慢，在干什么」—— 实测那 41 秒里
                    `launch.log` 一行都没有：前面几幕（清单、随包资产）只写任务日志，而真正最慢的
                    「查上游最新版」是网络请求、前面也没有"开始"提示。耗时步骤一律先报开始、
                    完成再报秒数，别再让界面看起来像卡死。
                    """
                    started = time.time()
                    launcher._append_log(self.config, f"[组件] {label}：开始")

                    def done(extra: str = "") -> None:
                        elapsed = time.time() - started
                        tail = f"，{extra}" if extra else ""
                        launcher._append_log(
                            self.config, f"[组件] {label}：完成 用时 {elapsed:.1f}s{tail}")
                    return done

                def stage_done() -> None:
                    """一个阶段跑完：把"已完成项数"设为当前累计的结果条数。

                    用**绝对量**（`len(results)`）而不是增量，重复调用也安全。
                    """
                    task = self._dep_task
                    if task is None:
                        return
                    added = len(results) - _stage_mark[0]
                    _stage_mark[0] = len(results)
                    task["current"] = len(results)
                    task["total"] = max(int(task.get("total", 0)), len(results), 1)
                    task["percent"] = min(99.0, len(results) / task["total"] * 100.0)
                    task["log"].append(
                        f"阶段完成：新增 {added} 项，累计 {len(results)}/{task['total']} 项"
                    )
                _phase_assets = _phase("随包 DLSS 运行库检查")
                # ① 随包分发的 DLSS 运行库（压缩分卷）：离线可用，缺失/损坏才展开。
                #    放在最前 —— 后面的 DLSS5 组件与游戏目录补齐都可能用到它。
                try:
                    if dry_run:
                        for name, item in runtime_assets.asset_report(self.config).items():
                            results.append(_NS(
                                key=f"nvngx:{name}",
                                status=str(item.get("status") or ""),
                                message=f"内置 {item.get('packed') or ''}".strip(),
                            ))
                    else:
                        for asset in runtime_assets.ensure_all(
                            self.config,
                            log=lambda line: self._dep_task["log"].append(line),
                        ):
                            results.append(_NS(
                                key=f"nvngx:{asset.name}",
                                # 状态口径：只有真正的 error/failed 才算"失败"；
                                # missing / missing_source / skipped 属于"缺/跳过"，
                                # 不该被统计进"完成，但有 N 项失败"（2026-10-01 修）。
                                status={
                                    "present": "已就位", "extracted": "已展开",
                                    "missing": "缺失", "missing_source": "缺少资产包",
                                    "skipped": "跳过", "error": "失败", "failed": "失败",
                                }.get(str(asset.status), str(asset.status) or "完成"),
                                message=asset.message,
                            ))
                except Exception as exc:  # noqa: BLE001
                    results.append(_NS(key="nvngx", status="失败", message=str(exc)))
                _phase_assets()
                stage_done()
                _phase_builtin = _phase("内置组件（XXMI / Libs / EFMI）")
                if self.config.use_builtin_runtime:
                    if dry_run:
                        results.extend(runtime_deps.dry_run_results(self.config))
                    else:
                        # BuiltinResult 的 status 是英文（installed/up_to_date/error…），
                        # 前端按"失败"两个字统计失败项，直接塞进去会**漏报**；这里统一成中文
                        # （2026-10-01 修：用户看到"完成，但有 1 项失败"却不知道是哪一项）。
                        # force=True：用户在依赖页**亲手点**的「一键更新全部组件」是显式指令，
                        # 不受「启动时自动更新」开关限制（2026-10-03 修「告诉我更新完了，
                        # 但是一键启动又说没有」—— 这条没传 force 时，关着那个开关的用户点了
                        # 更新也只会"检查不下载"，界面报完成、组件还是旧的）。
                        for item in runtime_deps.ensure_all(self.config, progress, byte_progress,
                                        log=lambda m: launcher._append_log(self.config, m),
                                        force=True):
                            results.append(_NS(
                                key=item.key,
                                status={
                                    "installed": "已安装", "up_to_date": "已是最新",
                                    "present": "已就位", "skipped": "跳过",
                                    "error": "失败", "failed": "失败", "missing": "缺失",
                                }.get(str(item.status), str(item.status) or "完成"),
                                message=item.message,
                                version=item.version,
                                path=item.path,
                            ))
                _phase_builtin()
                stage_done()
                _phase_dlss5 = _phase("DLSS5 组件")
                # ② DLSS5 组件：有公开上游的那几个（ReShade 底座 / DLSS5-Feeder / iMMERSE shader）
                try:
                    if dry_run:
                        for key, item in dlss5_fetcher.component_report(self.config).items():
                            results.append(_NS(
                                key=key,
                                status=str(item.get("status") or ""),
                                message=str(item.get("source") or ""),
                            ))
                    else:
                        for item in dlss5_fetcher.ensure_all(
                            self.config,
                            log=lambda line: self._dep_task["log"].append(line),
                        ):
                            results.append(_NS(
                                key=str(item.get("key") or "dlss5"),
                                status=str(item.get("status") or "完成"),
                                message=str(item.get("message") or ""),
                            ))
                except Exception as exc:  # noqa: BLE001
                    results.append(_NS(key="dlss5", status="失败", message=str(exc)))
                _phase_dlss5()
                stage_done()
                _phase_deps = _phase("依赖清单")
                # 复用开头已算好的清单（分母就是按它定的，别再重复算一遍）
                manifest = manifest_all
                combined = combined_specs
                results.extend(dependencies.update_all(
                    combined,
                    self.config.library_path,
                    dry_run=dry_run,
                    enabled_only=False,
                    progress=progress,
                    byte_progress=byte_progress,
                ))
                _phase_deps()
                stage_done()
                _phase_extras = _phase("乳摇 / Poser")
                # 乳摇插件（第三方工具）也走同一个更新流程，不再单列按钮
                try:
                    from types import SimpleNamespace

                    from ... import updates as updates_mod

                    # ⚠️ 这里原是 `log=progress and None` —— `progress` 是函数（恒真），
                    # `and None` 让整个表达式**恒等于 None**，等于白写一句。语义就是"不传日志
                    #   回调"（进度由 progress/byte_progress 两条通道上报）。改成显式 None。
                    # ⚠️⚠️ 2026-11-28 用户报「下载到最后会卡好久」：实测 21:20:39「乳摇 / Poser
                    #   开始」→ 21:22:14 完成，**94.6 秒里任务日志一行都没有**（查上游版本 + 下
                    #   乳摇/Poser 包全在同一步，网络慢时就是纯静默）。现在把这三步的日志接上。
                    def _extras_log(message: str) -> None:
                        self._dep_task["log"].append(str(message))

                    _extras_log("[组件] 乳摇/Poser：正在检查上游版本…（网络慢时会停在这一步）")
                    ureport = updates_mod.check_updates(self.config, log=_extras_log)
                    sm = ureport.get("secondary_motion") or {}
                    current = sm.get("current") or ""
                    latest = sm.get("latest") or ""
                    download_url = sm.get("download_url") or ""
                    # 「没装就装上」+「有新版就更新」。之前只判断 update_available，
                    # 于是本机**根本没装**时反被判成"已是最新"，用户看到的却是"未找到工具目录"。
                    need_install = not current
                    need_update = bool(current and latest and sm.get("update_available"))
                    if (need_install or need_update) and download_url:
                        if dry_run:
                            results.append(SimpleNamespace(
                                key="secondary_motion",
                                status="待安装" if need_install else "可更新",
                                message=(f"未安装 → {latest}" if need_install else f"{current} → {latest}"),
                            ))
                        else:
                            outcome = updates_mod.update_secondary_motion(
                                self.config, url=download_url, log=_extras_log)
                            results.append(SimpleNamespace(
                                key="secondary_motion",
                                status=(("已安装" if need_install else "已更新")
                                        if outcome.get("ok") else "失败"),
                                message=outcome.get("message") or outcome.get("note", ""),
                            ))
                    else:
                        results.append(SimpleNamespace(key="secondary_motion", status="已是最新",
                                                       message=f"v{current or '?'}"))
                    # Endfield Poser（摆姿 / MMD 播放）：与乳摇同一条更新流程、共用上面
                    # 那次 check_updates 结果（不重复联网）。这一步只负责把安装包下到
                    # runtime\poser；游戏目录里的文件由启动时的自检调它自己的安装向导补齐。
                    try:
                        from ... import poser as poser_mod

                        pp = ureport.get("poser") or {}
                        current_p = str(pp.get("current") or "")
                        latest_p = str(pp.get("latest") or "")
                        need_install_p = not current_p
                        need_update_p = bool(current_p and latest_p and pp.get("update_available"))
                        if need_install_p or need_update_p:
                            if dry_run:
                                results.append(SimpleNamespace(
                                    key="poser",
                                    status="待安装" if need_install_p else "可更新",
                                    message=(f"未安装 → {latest_p}" if need_install_p
                                             else f"{current_p} → {latest_p}")))
                            elif not getattr(self.config, "poser_injection", True):
                                results.append(SimpleNamespace(key="poser", status="跳过",
                                                               message="启动页已关闭该组件"))
                            else:
                                outcome = poser_mod.ensure_pack(self.config, _extras_log)
                                results.append(SimpleNamespace(
                                    key="poser",
                                    status="已安装" if outcome.get("ok") else "失败",
                                    message=str(outcome.get("message") or outcome.get("version") or "")))
                        else:
                            results.append(SimpleNamespace(key="poser", status="已是最新",
                                                           message=latest_p or current_p or "?"))
                    except Exception as exc:  # noqa: BLE001
                        results.append(SimpleNamespace(key="poser", status="跳过", message=str(exc)))
                    # ⚠️ 2026-10-19：EndfieldJiggle（触摸形变 Mod）已从依赖/组件清单移出 ——
                    # 它是 Mod 库里的普通辅助 Mod，更新入口在它卡片的「⋯ → 更新到最新版」
                    #（`api.jiggle_update`），不再参与「一键更新全部组件」。
                except Exception as exc:  # noqa: BLE001
                    from types import SimpleNamespace as _NS

                    results.append(_NS(key="secondary_motion", status="跳过", message=str(exc)))
                _phase_extras()
                # 完成：**把分子分母对齐到实际完成项数**，保证"100%"和"N/N 项"一定一致。
                # ⚠️ 这里踩过两次、两个要求必须同时满足：
                #   ① 过程中分母不许变（用户「从 0 开始最开始是共 11 项，然后 12 项搞好又变成
                #      12 项」）→ 过程中只上调、不下调，见 stage_done()；
                #   ② 完成时"100%"必须和"N/N"对得上（用户 2026-09-29 实测反馈「现在显示的是
                #      100% · 已完成 12/13 项」）→ 预估分母比实际项数多时，在**最后一刻**对齐。
                #      此时进度已经结束，不会造成过程中跳变。
                done_items = len(results)
                self._dep_task["results"] = [result.__dict__ for result in results]
                self._dep_task["current"] = done_items
                self._dep_task["total"] = max(done_items, 1)
                self._dep_task["percent"] = 100.0
                # ⚠️⚠️ **`byte_percent` 也要一起对齐**（2026-10-03 用户报
                #     「**动态显示安装完成，但是进度条才走了一半**」）。
                # 原因：前端进度条**优先用 `byte_percent`**（DepsPage.vue:234），
                # 而它原先只按"预估总字节"算 —— 预估偏大时就永远走不到 100。
                # 这里完成即终态，把它和 `expected_bytes` 一并收敛到实际值，
                # 免得"字节数"那一行也停在半路。
                self._dep_task["byte_percent"] = 100.0
                self._dep_task["bytes_received"] = int(
                    self._dep_task.get("computed_bytes")
                    or self._dep_task.get("bytes_received") or 0)
                self._dep_task["expected_bytes"] = int(
                    self._dep_task.get("computed_bytes")
                    or self._dep_task.get("expected_bytes") or 0)
                self._dep_task["message"] = "完成"
                # ★ **日志分级 + 失败引导离线包**（用户 2026-10-12 原话：「如果检测 github
                #   下载失败，需要在日志中用红色提示，然后弹窗建议使用 q 群离线包，然后下载成功
                #   日志最后也要用绿色字说明」）。约定：行首 `!!` = 错误（前端红字），
                #   `✓` = 成功（前端绿字）。**只有真的失败才提示离线包** ——
                #   中途"换线路/重试"那些是正常自动切换，不许当失败报（老教训）。
                failed_items = [item for item in results
                                if str(getattr(item, "status", "")) in
                                {"error", "missing", "missing_source"}]
                if failed_items:
                    names = "、".join(str(getattr(item, "key", "") or "?")
                                      for item in failed_items[:4])
                    self._dep_task["log"].append(f"!! 有 {len(failed_items)} 项没装上：{names}")
                    hint = ("连不上 GitHub？可以加 QQ 群 1045239747（验证答案 jing_hy）拿"
                            "「离线依赖包」，回到本页点「导入依赖包…」即可，全程不需要访问 GitHub。")
                    self._dep_task["offline_hint"] = hint
                    self._dep_task["log"].append("!! " + hint)
                else:
                    self._dep_task["log"].append(
                        f"✓ 全部组件已就绪（本次处理 {done_items} 项，下载完成）")
                estimated = int(self._dep_task.get("estimated_total") or 0)
                if estimated and estimated != done_items:
                    self._dep_task["log"].append(
                        f"一键更新完成：实际 {done_items} 项，预估 {estimated} 项（预估公式待校准）"
                    )
                # 「每次下载第一人称 mod 时都要改」（用户 2026-10-04）：这一整轮装完，
                # 立刻把第一人称的 `[endfield-enhancer]`（中文 + 与 EFMI 共存必需项）
                # 与中文字体写进**生效那份** ReShade.ini —— 用户装完组件常常直接进游戏，
                # 不走一键启动。幂等；失败只记一行日志，不影响"已完成 N 项"的结论。
                try:
                    synced = self._sync_firstperson_ini_after_install()
                    if synced.get("enhancer") or synced.get("style") or synced.get("created"):
                        self._dep_task["log"].append(
                            "第一人称设置已写入生效那份 ReShade.ini"
                            f"（{synced.get('enhancer', 0)} 项 + 字体 {synced.get('style', 0)} 项）"
                        )
                except Exception as exc:  # noqa: BLE001
                    self._dep_task["log"].append(f"第一人称设置同步失败（忽略）: {exc}")
            except Exception as exc:  # noqa: BLE001
                self._dep_task["message"] = f"失败: {exc}"
                # 红字 + 弹窗引导离线包（只有真失败才提示；中途换线路不算失败）
                self._dep_task["log"].append(f"!! 下载失败：{exc}")
                hint = ("连不上 GitHub？可以加 QQ 群 1045239747（验证答案 jing_hy）拿"
                        "「离线依赖包」，回到本页点「导入依赖包…」即可，全程不需要访问 GitHub。")
                self._dep_task["offline_hint"] = hint
                self._dep_task["log"].append("!! " + hint)
            finally:
                self._dep_task["running"] = False

        threading.Thread(target=worker, name="mc-full-update", daemon=True).start()
        return self.get_dependency_progress()

    def pending_component_updates(self) -> dict[str, Any]:
        """**读随包版本表**，给出「有哪些组件该更新了」——纯本地，不联网。

        用户 2026-10-03：「那个一键启动检查更新**还是要加**，但是是**随包资源里配一张
        版本表**，每次比对那个表，然后**随管理器更新而更新**，对旧版本**没有这个表，
        如果表不存在就跳过**」。

        为什么不用联网版（`check_component_updates`）：那次实测要 **6.1 秒**
        （GitHub 的 XXMI/Libs/EFMI + reshade.me + 乳摇 + Poser），
        放在"一键启动前"就是"点一下干等 6 秒"——用户明确说过「反应很慢」。
        读表是微秒级，所以可以放心放在启动路径上。

        **表不存在**（旧版本 exe 没有这个文件）⇒ 返回空列表 ⇒ 前端直接跳过。
        """
        # ⚠️ **同一轮里被连调两次时，不要重算、更不要重复写日志**（2026-10-05 用户报
        # 「**下载完成会有两个一样的动态**」）。日志铁证：同一秒两条一模一样的
        # `版本表比对：secondary_motion 2.3.5→3.1.2`（18:47:18.564 与 .615）——
        # 前端于是把同一条"有新版本"提示弹了两遍，用户看到的就是"两个一样的动态"。
        # 判据：结果缓存 3 秒；缓存命中直接返回，**不再打日志**（日志重复才是用户看见的那份）。
        import time as _time

        cached = getattr(self, "_pending_updates_cache", None)
        if cached and (_time.monotonic() - cached[0]) < 3.0:
            return dict(cached[1])

        from ... import component_versions

        installed: dict[str, str] = {}
        # 内置组件：读各自的 marker
        try:
            from ... import runtime_deps

            root = self.config.builtin_runtime_path / "XXMI"
            marker = runtime_deps._read_marker(root) or {}
            installed["XXMI"] = str(marker.get("version") or "")
            installed["XXMI-Libs"] = str(marker.get("XXMI-Libs_version") or "")
            installed["EFMI"] = str(marker.get("EFMI_version") or "")
            # Poser 的版本另存（与上面同一处的写法保持一致）
            try:
                from ... import poser

                installed["Poser"] = str(poser.installed_version(self.config) or "")
            except Exception:            # noqa: BLE001
                pass
        except Exception as exc:         # noqa: BLE001
            launcher._append_log(self.config, f"版本表比对：读内置组件版本失败（{exc}）")
        # 外部组件：复用现成的 component_versions()
        try:
            from ... import updates

            versions = updates.component_versions(self.config)
            # ⚠️ 这里列的是"版本表里**外部**那些键"，与 `component_versions.json` 的
            # `external` 段一一对应 —— 加了新组件要同步加进来，否则它**永远不参与
            # 一键启动前的"有新版本"提示**（表里写了也白写）。
            # ⚠️ 加了新组件必须同步加进来（RabbitFX 2026-10-18 接入），否则它在
            # 一键启动前**永远不参与"有新版本"提示**（表里写了也白写）。
            # ⚠️ 2026-10-19：jiggle_efmi 从这里移出 —— 它已不是依赖/组件（改走 Mod 库），
            # 留着会让一键启动弹「有新版本，去下载页更新」，而下载页已经没有它的条目。
            for key in ("reshade", "secondary_motion", "rabbitfx"):
                row = versions.get(key) or {}
                installed[key] = str(row.get("version") or "")
        except Exception as exc:         # noqa: BLE001
            launcher._append_log(self.config, f"版本表比对：读外部组件版本失败（{exc}）")

        outdated = component_versions.outdated(installed)
        if outdated:
            launcher._append_log(
                self.config,
                "版本表比对：" + "、".join(
                    f"{o['key']} {o['current']}→{o['latest']}" for o in outdated))
        result = {"ok": True, "outdated": outdated, "installed": installed}
        self._pending_updates_cache = (_time.monotonic(), dict(result))
        return result

    def get_dependency_progress(self) -> dict[str, Any]:
        if self._dep_task is None:
            # ⚠️ 2026-10-04：**没有依赖任务时也要给速度**。一键启动 / 「安装内置组件」
            # 这些路径不经过 `_dep_task`（它们直接在 launcher / runtime_deps 里跑），
            # 但下载确实在发生 —— 速度由 `fastnet` 全局采样。不给的话用户看到的就是
            # 「进度条在动、速度卡一直横线」（2026-10-04 用户原话）。
            from ... import fastnet as _fastnet

            return {"running": False, "current": 0, "total": 0, "percent": 0.0, "message": "未开始",
                    "log": [], "results": [], "speed_bps": _fastnet.global_speed(),
                    "bytes_received": 0}
        snapshot = dict(self._dep_task)
        # 速度只在"刚刚还在下载"时有效：下载之间的空档（解压 / 安装 / 校验）超过 3 秒就报 0，
        # 否则卡片会一直挂着一个早就不动的速度值，看着像卡住了。
        import time as _t

        sampled_at = snapshot.get("_speed_at")
        if not snapshot.get("running") or not sampled_at or (_t.time() - float(sampled_at)) > 3.0:
            snapshot["speed_bps"] = 0.0
        if float(snapshot.get("speed_bps") or 0.0) <= 0:
            # 本任务的采样还没到（例如走的是 `progress=` 而不是 `byte_progress=` 的那条路）
            # ⇒ 用全局采样兜底 —— 同一次下载，别让界面显示成"没有速度"
            from ... import fastnet as _fastnet

            snapshot["speed_bps"] = _fastnet.global_speed()
        snapshot.pop("_speed_bytes", None)
        snapshot.pop("_speed_at", None)
        return snapshot
