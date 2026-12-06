# SPDX-License-Identifier: AGPL-3.0-only
"""完整性与回滚、强制修复、运行库。"""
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


from .core import _is_admin

class MaintenanceMixin:
    """完整性与回滚、强制修复、运行库。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def force_repair(self) -> dict[str, Any]:
        """**强力修复**：还原终末地（含第三方注入）→ 清空依赖并重新下载。

        用户原话（2026-10-05）：「**如果连续启动三次失败，加个弹窗，做个强力修复功能，
        一键还原终末地，然后清空依赖并重新下载**，注意：**还原终末地需要把其他第三方的
        也还原掉**」。

        两步，**顺序不能反**：
          ① **还原终末地**：走 `game_clean.backup_and_clean` —— 它的判据是"原版会不会有
             这个文件"，所以**不管是谁铺的**（本程序铺的、别的工具铺的、整合包残留）
             一律备份移走、并把系统原版模块补回游戏目录 ⇒ 目录回到纯原版。
             这正是用户强调的"把其他第三方的也还原掉"。
          ② **清空依赖并重新下载**：复用 `reset_dependencies_and_redownload`，但
             `restore_first=False`（①已经净化过，再"还原"会把第三方注入放回去）、
             `keep_game_backup=True`（保留①的净化备份，用户仍能「撤销清除」）。

        ① 失败就**中止**、不许往下清 —— 数据安全红线：失败保留原状。
        """
        from ... import crashwatch, game_clean

        launcher._append_log(self.config, "强力修复: 开始（还原终末地 → 清空依赖重下）")

        # 游戏在跑就不许动游戏目录：净化要搬走它正占用的 dll，必然失败并留半截现场
        try:
            if self.game_running().get("running"):
                return {"ok": False, "aborted": "game_running",
                        "message": "游戏正在运行 —— 请先完全退出游戏，再点「强力修复」。"}
        except Exception:  # noqa: BLE001 —— 判不出来时不拦，交给净化自己处理占用
            pass

        # ① 还原终末地（把不管谁铺的第三方注入都搬走 + 补回系统原版）
        try:
            cleaned = game_clean.backup_and_clean(
                self.config, log=lambda message: launcher._append_log(self.config, message))
        except Exception as exc:  # noqa: BLE001
            launcher._append_log(self.config, f"强力修复: 中止 —— 净化游戏目录出错（{exc}）")
            return {"ok": False, "aborted": "clean_failed",
                    "message": f"已中止：净化游戏目录时出错（{exc}）。没有清空任何东西。"}
        if not cleaned.get("ok", True):
            detail = cleaned.get("message") or "未知原因"
            launcher._append_log(self.config, f"强力修复: 中止 —— {detail}")
            return {"ok": False, "aborted": "clean_failed", "clean": cleaned,
                    "message": f"已中止：没能把游戏目录还原成原版（{detail}）。没有清空任何东西。"}

        moved = cleaned.get("moved") or []
        launcher._append_log(
            self.config,
            f"强力修复: 游戏目录已还原成原版（移走第三方注入 {len(moved)} 项，"
            f"备份 {cleaned.get('backup_dir') or '（本次无需备份）'}）")

        # ② 清空依赖并重新下载（前端负责第三步：跳依赖页 + 开始一键下载）
        reset = self.reset_dependencies_and_redownload(restore_first=False, keep_game_backup=True)
        crashwatch.reset_launch_failures(self.config)
        return {
            "ok": bool(reset.get("ok")),
            "clean": cleaned,
            "reset": reset,
            "moved": len(moved),
            "backup_dir": cleaned.get("backup_dir") or "",
            "message": (
                f"强力修复完成：游戏目录已还原成原版（移走 {len(moved)} 项第三方注入，"
                f"备份在 {cleaned.get('backup_dir') or '（本次无需备份）'}），"
                f"依赖已清空（{len(reset.get('removed') or [])} 项）—— 接下来重新下载依赖。"
            ),
        }

    def check_integrity(self) -> dict[str, Any]:
        return integrity.check_integrity(self.config)

    def repair_integrity(self) -> dict[str, Any]:
        result = integrity.repair_integrity(
            self.config,
            log=lambda message: launcher._append_log(self.config, f"repair: {message}"),
        )
        launcher.prepare_reshade_runtime(self.config, self.config.controller_dir)
        result["integrity"] = integrity.check_integrity(self.config)
        return result

    def sbm_data_status(self) -> dict[str, Any]:
        """乳摇（SBM）角色参数现状：本地几个角色、来源是谁、上次检查补了什么。

        用户 2026-10-01 要求「在作者改之前，mod 管理器自行拉取新的参数文件」——
        这条接口给界面/排查用（真实拉取在后台预热线程里，24 小时节流）。
        """
        from ... import sbm_data_sync

        return sbm_data_sync.status(self.config)

    def vc_runtime_status(self) -> dict[str, Any]:
        """VC++ 运行库的版本与结论（只读；自检里也报同一条）。"""
        from ... import initialize as _initialize

        found = _initialize._vc_runtime_versions()
        return {
            "ok": True,
            "versions": {n: v.get("version", "") for n, v in sorted(found.items())},
            "missing": [n for n, v in found.items() if v.get("missing")],
            "outdated": _initialize.vc_runtime_outdated(found),
            "minimum": ".".join(str(x) for x in _initialize.VC_RUNTIME_MIN),
            "url": _initialize.VC_RUNTIME_URL,
            "message": _initialize.vc_runtime_summary(found),
        }

    def install_vc_runtime(self) -> dict[str, Any]:
        """从**微软官方**下载 VC++ 运行库并静默安装，然后复检版本。

        ⚠️ 这是"装系统组件"，所以**只在用户点了确认之后**才走这里 —— 不做任何
        自动静默安装（用户红线：不要背着人改系统）。来源写死官方短链
        `aka.ms/vs/17/release/vc_redist.x64.exe`（2026-10-05 实测国内可直连），
        不经过任何第三方站点。
        """
        from ... import fastnet, initialize as _initialize

        # ⚠️ **先确认是管理员**：静默安装系统组件必须提权，否则只会拿回一个
        # 看不懂的退出码（1603 之类）。正式 exe 带 `--uac-admin`、正常跑就是管理员；
        # 源码模式 / 手动 python 跑的时候不是 ⇒ 这里明确说清该怎么办，别糊一个错误码。
        if not _is_admin():
            return {
                "ok": False,
                "message": ("装 VC++ 运行库需要管理员权限。请用 EndfieldModController.exe 启动"
                            "（它会自动请求提权），或右键「以管理员身份运行」；也可以手动装："
                            + _initialize.VC_RUNTIME_URL),
            }

        dest_dir = Path(self.config.runtime_path) / "downloads"
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return {"ok": False, "message": f"建下载目录失败: {exc}"}
        dest = dest_dir / "VC_redist.x64.exe"

        url = _initialize.VC_RUNTIME_URL
        launcher._append_log(self.config, f"VC++ 运行库: 开始下载 {url}")
        try:
            fastnet.download(
                url, dest,
                log=lambda message: launcher._append_log(self.config, message),
                timeout=180,
            )
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"下载失败：{exc}（也可以手动装：{url}）"}
        if not dest.is_file() or dest.stat().st_size < 1_000_000:
            return {"ok": False, "message": f"下载到的文件不对劲（{dest}），已中止；可手动装：{url}"}

        launcher._append_log(self.config, f"VC++ 运行库: 静默安装 {dest.name}")
        try:
            proc = subprocess.run(
                [str(dest), "/install", "/quiet", "/norestart"],
                capture_output=True, text=True, timeout=900,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": f"安装程序没能跑起来：{exc}（可手动双击 {dest}）"}

        found = _initialize._vc_runtime_versions()
        # 0 = 成功；3010 = 成功但要重启；1638 = 已经装了不旧的版本（也算成功）
        code = int(getattr(proc, "returncode", -1))
        ok = code in (0, 3010, 1638)
        launcher._append_log(
            self.config,
            f"VC++ 运行库: 安装程序退出码 {code} → {'成功' if ok else '失败'}；现版本 "
            f"{_initialize.vc_runtime_summary(found)}")
        detail = (proc.stdout or "").strip() or (proc.stderr or "").strip()
        return {
            "ok": ok,
            "exit_code": code,
            "versions": {n: v.get("version", "") for n, v in sorted(found.items())},
            "missing": [n for n, v in found.items() if v.get("missing")],
            "message": (
                f"现版本：{_initialize.vc_runtime_summary(found)}"
                + ("（安装程序要求重启后才生效，方便的话重启一次）" if code == 3010 else "")
                + ("" if ok else f"；安装程序退出码 {code}。可手动双击 {dest} 再试"
                   + (f"（{detail[:200]}）" if detail else ""))
            ),
        }

    def reset_dependencies_and_redownload(
        self, *, restore_first: bool = True, keep_game_backup: bool = False,
    ) -> dict[str, Any]:
        """**依赖清空重新下载**（设置页最上面那个红按钮，用户 2026-10-02 要求）。

        用户原话：「设置页做一个依赖清空重新下载，**红色**，放在最上面，按了之后**清空除了
        mod 库和 exe 的所有文件和文件夹**，然后**还原终末地本体**，然后**跳转到依赖页开始
        一键下载依赖**」。

        三步（前端负责第三步的跳转与触发，这里做前两步）：
          ① 还原终末地本体（最近一次净化备份）；
          ② 清掉程序**自己的**运行数据：`runtime\\`（组件、缓存、日志、游戏备份、状态）
             与 `config.json`；然后用内存里的配置**原样写回**（路径设置全保留）。
          ③ 前端跳依赖页并开始「一键下载依赖」。

        ⚠️ 两条安全约束（为什么这里不写成"除了库和 exe 全删"）：
          * **只删认得的**：数据根里可能有用户自己放的东西（截图、笔记、别的工具），
            "除 X 全删"会连它们一起干掉；所以白名单只有 `runtime\\`、`assets\\` 与 `config.json*`。
          * **路径不许丢**：删 `config.json` 前先把库/备份仓/游戏目录这些记下来、马上写回 ——
            否则把库放在自定义盘的用户重启后会发现"库没了"（数据根换了、路径回到默认）。
        （用户 2026-10-02 追加：「assets\\ 也要删」—— 那 130 MB 随包资产会在下一步重新下载展开。）

        ⚠️ 两个参数是给**强力修复**（`force_repair`）复用的，界面按钮仍按默认值走：
          * `restore_first=False` —— 调用方**已经先把游戏目录净化成原版**了，
            这里再"还原"等于把刚搬走的第三方注入**又放回去**（方向正好相反）；
          * `keep_game_backup=True` —— **别把净化备份一起删掉**：那是用户唯一能
            「撤销清除」的东西，清依赖不必连它一起清（备份语义红线：可找到、可还原）。
        """
        import shutil

        from ... import game_clean

        base = Path(self.config.base_dir)
        runtime = Path(self.config.runtime_path)

        # ① 还原游戏本体（没有过净化备份时它自己会如实报"无需还原"）
        if restore_first:
            try:
                restore_info: dict[str, Any] = self.game_clean_restore("")
            except Exception as exc:  # noqa: BLE001
                restore_info = {"ok": False, "message": f"还原时出错：{exc}"}
        else:
            restore_info = {"ok": True, "skipped": True,
                            "message": "调用方已先净化过游戏目录，这里不再还原（否则会把第三方注入放回）"}

        # ⚠️⚠️ **还原失败就不许往下清**（2026-10-04 审计发现的 P0）。
        #
        # 原来的顺序是「还原 → 无条件 rmtree(runtime)」，而 `restore_info` 的 ok/errors
        # **返回后从未被检查**。而 `runtime\game_backup\` 里放的是**唯一一份"净化前"的
        # 游戏目录文件** —— 还原本身就失败（清单损坏 / 备份源缺失 / 文件被占用）时再把它
        # 删掉，用户就永久停在"净化后"的状态：游戏目录缺 `d3dcompiler_47.dll` / `vulkan-1.dll`，
        # 第三方注入器已被移走，**而且再也没有任何办法还原**。
        # 同时被删掉的还有 `_state\crash_memory.json` / `proven_combos.json` / `file_watch.json`。
        # 这里的取舍很明确：**宁可让用户手动再点一次，也不能把唯一的还原点清掉。**
        if not restore_info.get("ok", True) or restore_info.get("errors"):
            # ⚠️⚠️ **"没有备份可还原" ≠ "还原失败"**（2026-10-05 修 —— 用户实测
            # 「依赖清空并重新下载按了报错」，日志原话：
            # `依赖清空: 已中止 —— 游戏本体还原未成功（没有找到任何游戏目录备份）`）。
            #
            # 为什么必然发生：这个按钮**第一次**跑的顺序是「① 还原游戏本体 → ② `rmtree(runtime)`」，
            # 而唯一的还原点 `runtime\game_backup\` **就在 runtime 里，被第 ② 步一起删掉**。
            # 于是第二次点就变成"没有找到任何游戏目录备份"，撞上下面这条保护 ⇒ 报错中止，
            # 用户从此再也点不动这个按钮；可这时游戏目录**本来就是上次还原过的样子**
            # （没有任何"该还原却还原不了"的东西）。
            #
            # 这条保护的目的是「**别把唯一还原点删掉**」（见下面的注释）。而
            # **没有备份 ⇒ 没有还原点可删** ⇒ 直接放行；只有"确实还有备份、却还原不了"
            # （清单损坏 / 文件被占用 / 备份源缺失）才继续中止。
            backups_left: list[Any] = []
            try:
                from ... import game_clean

                backups_left = game_clean.list_backups(self.config)
            except Exception:  # noqa: BLE001 —— 判不出来时保守按"有备份"处理（保持原保护）
                backups_left = [{"unknown": True}]
            if backups_left:
                detail = restore_info.get("message") or "；".join(
                    str(x) for x in (restore_info.get("errors") or [])) or "未知原因"
                launcher._append_log(
                    self.config, f"依赖清空: 已中止 —— 游戏本体还原未成功（{detail}）")
                return {
                    "ok": False,
                    "aborted": "restore_failed",
                    "message": (
                        "已中止：**没能把游戏本体还原成原版**，所以这次没有清空任何东西。\n\n"
                        f"原因：{detail}\n\n"
                        "为什么必须中止：`runtime\\game_backup` 里是你唯一一份「净化前」的备份，"
                        "清空 runtime 会把它一起删掉 —— 那样游戏目录就再也回不去了。\n\n"
                        "可以先把游戏目录里被移走的文件手动放回（备份就在 runtime\\game_backup 下），"
                        "或者点「一键还原游戏本体」成功之后再回来清空。"
                    ),
                    "restore": restore_info,
                }
            launcher._append_log(
                self.config,
                "依赖清空: 没有游戏目录备份可还原（游戏目录已是上次还原过的状态）→ 继续清空")

        # ② 先记住关键路径（删完配置要原样写回）
        preserved: dict[str, Any] = {}
        for key in ("library_dir", "mod_backup_dir", "mod_backup_enabled", "game_exe",
                    "staging_mods_dir", "xxmi_launcher", "reshade_injection"):
            if hasattr(self.config, key):
                preserved[key] = getattr(self.config, key)

        removed: list[str] = []
        failed: list[str] = []
        # `keep_game_backup=True`：**别把净化备份一起删掉**（强力修复用）。
        # 那条路径刚刚把游戏目录里的第三方注入搬进了 `runtime\game_backup\<时间戳>\`，
        # 那是用户唯一能「撤销清除」的东西 —— 清依赖不必连它一起清。
        keep_names = {game_clean.BACKUP_DIR_NAME} if keep_game_backup else set()
        if runtime.is_dir():
            if keep_names:
                for item in sorted(runtime.iterdir(), key=lambda path: (path.is_file(), path.name)):
                    if item.name in keep_names:
                        removed.append(f"{item.name}（保留：净化备份，可在设置页「撤销清除」还原）")
                        continue
                    try:
                        if item.is_dir():
                            shutil.rmtree(item)
                        else:
                            item.unlink()
                        removed.append(item.name)
                    except OSError:
                        failed.append(item.name)
            else:
                try:
                    shutil.rmtree(runtime)
                    removed.append(str(runtime))
                except OSError:
                    # 本进程还占着的文件（比如当前正在写的日志）删不掉 —— 逐个再试一遍，
                    # 真删不掉的如实列出来，别假装清干净了
                    for item in sorted(runtime.iterdir(), key=lambda path: (path.is_file(), path.name)):
                        try:
                            if item.is_dir():
                                shutil.rmtree(item)
                            else:
                                item.unlink()
                            removed.append(item.name)
                        except OSError:
                            failed.append(item.name)
        for cfg in list(base.glob("config.json*")):
            try:
                cfg.unlink()
                removed.append(cfg.name)
            except OSError:
                failed.append(cfg.name)
        # ④ 随包资产也清掉（用户 2026-10-02：「assets\\ 也要删」）——
        #    它会由下一步的「一键下载依赖」从 Release 拉 `assets-bundle.zip` 重新展开
        #    （约 130 MB，需要网络；国内通常要开加速器）。删不掉就如实说。
        assets = base / "assets"
        if assets.is_dir():
            try:
                shutil.rmtree(assets)
                removed.append(str(assets))
            except OSError as exc:
                failed.append(f"assets（{exc}）")

        # ③ 用内存里的配置重新落盘（路径保留；组件标记原本就在 runtime 里、已随它删掉）
        try:
            for key, value in preserved.items():
                setattr(self.config, key, value)
            self.config.ensure_dirs()
            self.config.save()
            self._mods_cache = None
        except Exception as exc:  # noqa: BLE001
            failed.append(f"写回配置失败：{exc}")

        launcher._append_log(
            self.config,
            f"依赖清空: 已删除 {len(removed)} 项，未删掉 {len(failed)} 项"
            + (f"（{', '.join(failed[:5])}）" if failed else "")
            + "；接着会重新下载依赖")
        return {
            "ok": True,
            "removed": removed,
            "failed": failed,
            "restore": restore_info,
            "kept": ["Mod 库", "Mod 备份仓", "程序 exe", "路径设置"],
        }

    def rollback(self) -> dict[str, Any]:
        import shutil

        actions = []
        errors = []
        warnings = []
        managed = self.config.managed_mods_path
        try:
            actions.extend(f"removed {item}" for item in activation.cleanup_staging(
                self.config.staging_mods_path, self.config.library_path))
        except OSError as exc:
            errors.append(f"remove managed staging failed: {exc}")
        if managed.exists():
            try:
                shutil.rmtree(managed)
                actions.append(f"removed {managed}")
            except OSError as exc:
                errors.append(f"remove managed staging failed: {exc}")
        # ⚠️ `.mc.bak` 家族统一还原（2026-10-04）：原来这里只处理 `d3dx_user.ini` 的
        # `.mc.bak`，而 EFMI 的 `d3dx.ini.mc.bak`、两份 `ReShade.ini.mc.bak`、
        # `user_ini_path.txt.mc.bak` **没有任何还原创口**（用户只能在资源管理器里翻出来改名）。
        # 现在交给 `launcher.restore_ini_backups()`（它枚举我们写过的那些 ini）。
        try:
            ini_restore = launcher.restore_ini_backups(self.config)
            actions.extend(ini_restore.get("actions") or [])
            warnings.extend(ini_restore.get("warnings") or [])
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"还原 ini 备份失败: {exc}")
        backup = self.config.user_ini_path.with_suffix(self.config.user_ini_path.suffix + ".mc.bak")
        if backup.is_file():
            try:
                shutil.copy2(backup, self.config.user_ini_path)
                actions.append(f"restored {self.config.user_ini_path}")
            except OSError as exc:
                errors.append(f"restore d3dx_user.ini failed: {exc}")
        xxmi = launcher.restore_xxmi_extra_libraries(self.config)
        if xxmi.get("ok"):
            actions.append(f"restored {xxmi.get('config_path')}")
        else:
            warnings.append(str(xxmi.get("message")))
        integration = reshade_integration.remove_existing_reshade(self.config)
        actions.extend(f"removed {path}" for path in integration.get("removed", []))
        actions.extend(f"restored {path}" for path in integration.get("restored", []))
        safe = launcher.restore_anti_cheat_safe_mode(self.config)
        actions.extend(safe.get("actions", []))
        warnings.extend(safe.get("warnings", []))
        return {"ok": not errors, "actions": actions, "warnings": warnings, "errors": errors}
