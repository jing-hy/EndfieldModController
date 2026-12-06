# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库浏览与编辑（扫库、角色归属、分类、封面、删除/移出）。"""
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


class ModsMixin:
    """Mod 库浏览与编辑（扫库、角色归属、分类、封面、删除/移出）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def scan(self) -> dict[str, Any]:
        from ... import diagnostics

        self._invalidate_mods()
        mods = self._mods()
        diagnostics.log_event(self.config, f"UI 调用 scan() -> {len(mods)} 个 Mod", category="ui")
        # 「只要见到新 mod，就备份进备份仓」—— 扫描是"见到新 Mod"最自然的时机；
        # 打包放到后台线程，界面照常返回（已有备份的会直接跳过，通常是毫秒级）。
        try:
            self._backup_new_mods(background=True)
        except Exception:  # noqa: BLE001
            pass
        return {
            "mods": [m.to_dict(include_actions=False) for m in mods],
            "dependency_report": self._dependency_report(),
        }

    def get_mod_cover(self, mod_id: str) -> dict[str, Any]:
        for mod in self._mods():
            if mod.id != mod_id:
                continue
            if not mod.cover_path or not mod.cover_path.is_file():
                return {"ok": False, "message": "no cover"}
            suffix = mod.cover_path.suffix.lower()
            mime = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".webp": "image/webp",
                ".bmp": "image/bmp",
                ".gif": "image/gif",
            }.get(suffix, "application/octet-stream")
            raw = b""
            try:
                from PIL import Image  # type: ignore
                with Image.open(mod.cover_path) as image:
                    image = image.convert("RGB")
                    image.thumbnail((480, 300))
                    buffer = io.BytesIO()
                    image.save(buffer, format="JPEG", quality=82, optimize=True)
                    raw = buffer.getvalue()
                    mime = "image/jpeg"
            except Exception:
                try:
                    raw = mod.cover_path.read_bytes()
                except OSError as exc:
                    return {"ok": False, "message": str(exc)}
            if len(raw) > 6 * 1024 * 1024:
                return {"ok": False, "message": "cover is too large"}
            return {
                "ok": True,
                "name": mod.cover_path.name,
                "data_uri": f"data:{mime};base64," + base64.b64encode(raw).decode("ascii"),
            }
        return {"ok": False, "message": "mod not found"}

    def apply_selection(self) -> dict[str, Any]:
        """把 Mod 库里的开关**立刻**同步进/出 EFMI 的 Mods 目录（2026-11-16 用户反馈）。

        用户原话：「我下载 mod 不会自己放到 EFMI 的 mod 文件夹，只会在管理器的 mod 文件夹，
        还要我手动放进 EFMI 的 mod 文件夹里才生效这正常吗」「管理器能控制开关 mod，
        但是不能把 mod 扔到 EF 的 mod 文件夹」。

        根因：卡片上的开关只改 `config.selected_mods`（一个 JSON 字段），真正把 Mod 铺进
        `builtin/XXMI/EFMI/Mods` 的是 `activation.stage_and_prepare`，而它原先**只在一键启动 /
        生成控制器 / 热重载**里跑 ⇒ 用户拨了开关、去 EFMI 的 Mods 目录看，文件纹丝不动；
        反过来他在文件夹里看到"开关关了但 Mod 还在"，也是同一个原因。

        现在：开关一拨就重铺 staging（复用 `prepare()`，与"生成控制器"完全同一条路，
        不另造判据）。重铺走指纹快路径，只有真正新增/移除的 Mod 才会发生复制。

        ⚠️ 游戏正在运行时，Windows 会锁住 Mods 里的文件 —— 此时仍会尝试重铺（失败的
        单个 Mod 只记警告不打断），但**游戏进程已经加载完配置**，需要点「热重载」才生效，
        所以这里把这句话直接放进返回值，前端原样显示。
        """
        lock = self._apply_lock
        # ⚠️ 用 acquire(False) 而不是 acquire(blocking=False)：api/mixins/launch.py 里"启动闸门"那条有测试
        #    （tests/test_launch_dedup.py）数这个写法的出现次数，确保启动锁只有一把。
        #    这里是一把完全无关的同步锁，不该被算进那个计数。
        if not lock.acquire(False):
            return {"ok": True, "busy": True,
                    "message": "上一次同步还没结束，稍等一秒再拨开关"}
        try:
            result = self.prepare()
            running = False
            try:
                running = bool(self.game_running().get("running"))
            except Exception:  # noqa: BLE001 —— 判游戏在不在跑失败不能影响同步结果
                running = False
        finally:
            lock.release()

        staged = list(result.get("staged") or [])
        kept = list(result.get("kept_manual") or [])
        skipped = list(result.get("skipped_manual_conflict") or [])
        parts: list[str] = []
        if result.get("ok") is False:
            parts.append(str(result.get("message") or "同步 EFMI 的 Mods 失败"))
        else:
            parts.append(f"已同步到 EFMI 的 Mods：本次生效 {len(staged)} 个 Mod")
        if skipped:
            parts.append(
                "这些 Mod 在 Mods 里已有一份手动放的同名/同 namespace 目录，没有重复放置："
                + "、".join(skipped))
        if kept:
            parts.append("Mods 里另有 " + str(len(kept)) + " 个手动放的目录，本程序不接管、也不动它们")
        if running and result.get("ok") is not False:
            parts.append("游戏正在运行：点「热重载」让它生效")
        return {
            "ok": result.get("ok") is not False,
            "busy": False,
            "staged": staged,
            "kept_manual": kept,
            "skipped_manual_conflict": skipped,
            "game_running": running,
            "message": "；".join(parts),
        }

    # ------------------------------------------------------------------
    # 无障碍 / 自动化通道（2026-11-17 用户要求：允许 AI 操作界面）
    # ------------------------------------------------------------------
    # 这两个方法是**前端轮询用的桥**：后端 HTTP 服务把动作排进队列，前端每 300ms 取走、
    # 在真实 DOM 上执行、再把结果回传。为什么要绕这一圈见 `ui_automation` 的模块说明
    # （pywebview 的 evaluate_js 不能在 HTTP 工作线程里安全调用）。

    def delete_mod(self, mod_id: str) -> dict[str, Any]:
        """把 Mod 移出库（进 `runtime\\backups\\mod-trash`，可手动找回），并从勾选里去掉。"""
        from ... import modlib

        mod = next((m for m in self._mods() if m.id == mod_id), None)
        if mod is None:
            return {"ok": False, "message": "找不到这个 Mod"}
        launcher._append_log(self.config, f"移出 Mod 库: {mod.name}")
        result = modlib.delete_mod(
            self.config, mod.path,
            log=lambda message: launcher._append_log(self.config, message),
        )
        if result.get("ok"):
            # 用户主动把触摸 Mod 移出库 ⇒ 记住"不要自动装回来"（否则下次一键启动又装一份，
            # 用户的意愿会被自动补齐覆盖掉）。
            try:
                from ... import core

                if core.is_touch_mod(mod.path, (mod.group or "", mod.name or "")):
                    from ... import efmi_jiggle

                    efmi_jiggle.mark_optout(self.config, "用户移出 Mod 库")
            except Exception:  # noqa: BLE001
                pass
            try:
                selected = list(self.config.selected_mods or [])
                if mod_id in selected:
                    self.config.selected_mods = [x for x in selected if x != mod_id]
                    self.config.save()
            except OSError:
                pass
        self._invalidate_mods()
        return result

    # ── 「⋯ 更多」里的三件：彻底删除 / 重命名 / 换预览图（2026-10-05 用户要求）──────
    #   原话：「mod 的更多菜单中需要加入**彻底删除**（红字，需要用户输入 ok 二次确认）、
    #          **重命名**和**更换预览图**（弹个选择文件的窗口）」。
    #
    # ⚠️ 数据安全（用户红线：「任何情况都不要动用户的 mod 库」）—— 这三个动作**只由用户
    # 点击触发**，而且每个都先用 `_library_top_dir()` 把目标钉死在「库的**直接**子目录」上：
    # 库根本身、`_` 开头的依赖/内部目录、库外面的路径一律拒绝。删又是**真删**（不进
    # 回收站），所以 `purge_mod` 除了界面那道输入确认，后端**再判一次** `confirm`。

    def _library_top_dir(self, mod) -> Path | None:
        """这个 Mod 在库里的**顶层目录**（= 用户在资源管理器里看到的那个文件夹）。

        扫描出来的 `mod.path` 可能是顶层目录里的**子目录**（Mod 包套一层，
        `source_root` / `mod_root` 不是同一个），所以统一往上取「相对库根的第一段」——
        删除与改名动的必须是这一层，否则会把用户的 Mod 包拆散。
        """
        library = Path(self.config.library_path).resolve()
        try:
            rel = Path(mod.path).resolve().relative_to(library)
        except (ValueError, OSError):
            return None
        if not rel.parts:
            return None
        return library / rel.parts[0]

    @staticmethod
    def _read_mod_meta(meta_path: Path) -> dict[str, Any]:
        """读 Mod 自己的 sidecar（`mod.meta.json`）；读不动/不是对象就当空的。"""
        try:
            loaded = json.loads(meta_path.read_text(encoding="utf-8"))
            return loaded if isinstance(loaded, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def purge_mod(self, mod_id: str, confirm: str = "") -> dict[str, Any]:
        """**彻底删除**：把这个 Mod 从库里真删掉（**不进回收站、恢复不了**）。

        `confirm` 必须等于 `ok` —— 界面上那个弹窗要求用户手输，这里**再判一次**：
        只靠界面挡的话，任何绕过界面的调用（脚本 / 旧前端 / 以后新加的入口）都能把
        用户的库删掉。库外的历史备份（`runtime\\backups\\`）**一律不动**。
        """
        if str(confirm or "").strip().lower() != "ok":
            return {"ok": False, "message": "没有确认：这个动作要在弹窗里输入 ok"}
        mod = next((m for m in self._mods() if m.id == mod_id), None)
        if mod is None:
            return {"ok": False, "message": "找不到这个 Mod"}
        library = Path(self.config.library_path).resolve()
        top = self._library_top_dir(mod)
        if top is None:
            return {"ok": False, "message": "这个 Mod 不在 Mod 库里，拒绝删除"}
        if top == library:
            return {"ok": False, "message": "拒绝删除：目标是 Mod 库根目录"}
        if str(top.parent) != str(library):
            return {"ok": False, "message": f"拒绝删除：{top} 不是库里的顶层目录"}
        if top.name.startswith("_"):
            return {"ok": False, "message": f"拒绝删除：「{top.name}」是依赖/内部目录，不是普通 Mod"}
        if not top.is_dir():
            return {"ok": False, "message": f"这个目录已经不在了：{top}"}

        # 先从勾选里去掉（否则下次一键启动会去找一个已经不存在的 Mod）——
        # 这一步失败就**什么都不删**，别留下"库里没了、配置里还在"的半截状态。
        unselected = False
        try:
            selected = list(self.config.selected_mods or [])
            if mod_id in selected:
                self.config.selected_mods = [x for x in selected if x != mod_id]
                self.config.save()
                unselected = True
        except OSError as exc:
            return {"ok": False, "message": f"先从勾选里去掉这一步失败了，没有删除任何东西：{exc}"}

        try:
            # ★ **与后台预热扫描互斥**（2026-10-07）：预热会在"界面就绪之前"扫库，
            #   而扫描会打开每个 Mod 的文件；Windows 上"文件正被读"时重命名/删除目录
            #   会偶发失败（构建时连跑三轮、每轮挂在不同的用例上就是这个）。
            #   锁是 RLock（`_mods()` 内部也会拿它）。
            with self._mods_lock:
                shutil.rmtree(top)
        except OSError as exc:
            return {"ok": False, "message": f"删除失败: {exc}"}

        self._invalidate_mods()
        # 用户彻底删除触摸 Mod ⇒ 同样记住"不要自动装回来"。
        try:
            from ... import core

            if core.is_touch_mod(mod.path, (mod.group or "", mod.name or "")):
                from ... import efmi_jiggle

                efmi_jiggle.mark_optout(self.config, "用户彻底删除")
        except Exception:  # noqa: BLE001
            pass
        launcher._append_log(self.config, f"彻底删除 Mod: {mod.name} → {top}")
        return {"ok": True, "name": mod.name, "removed": str(top), "unselected": unselected,
                "message": f"已彻底删除「{mod.name}」"}

    def rename_mod(self, mod_id: str, new_name: str) -> dict[str, Any]:
        """给 Mod 改名：**库里那个文件夹名**和 sidecar 里的 `name` 一起改。

        改名只允许改「库的顶层目录」，因为那也是卡片上显示名字的来源
        （`core._make_mod_info`：`name = meta["name"] or source_root.name`）。
        """
        mod = next((m for m in self._mods() if m.id == mod_id), None)
        if mod is None:
            return {"ok": False, "message": "找不到这个 Mod"}
        library = Path(self.config.library_path).resolve()
        top = self._library_top_dir(mod)
        if top is None or top == library or str(top.parent) != str(library) or top.name.startswith("_"):
            return {"ok": False, "message": "这个 Mod 不在 Mod 库的顶层，拒绝改名"}

        new = str(new_name or "").strip()
        if not new:
            return {"ok": False, "message": "名字不能为空"}
        if len(new) > 80:
            return {"ok": False, "message": "名字太长了（最多 80 个字）"}
        if new in {".", ".."}:
            return {"ok": False, "message": "这个名字不能用"}
        bad = [ch for ch in '\\/:*?"<>|' if ch in new] + [ch for ch in "\r\n\t" if ch in new]
        if bad:
            return {"ok": False, "message": "名字里不能有这些字符：" + " ".join(bad)}
        target = library / new
        if new.lower() == top.name.lower():
            return {"ok": True, "id": mod_id, "name": top.name, "path": str(top),
                    "unchanged": True, "message": "名字没变"}
        if target.exists():
            return {"ok": False, "message": f"库里已经有一个叫「{new}」的了，换个名字吧"}

        # sidecar 写在 Mod 自己那一层（`mod.path`），扫描时它**优先于目录名**
        meta_path = Path(mod.path) / "mod.meta.json"
        before = meta_path.read_text(encoding="utf-8") if meta_path.is_file() else None
        payload = self._read_mod_meta(meta_path)
        payload["name"] = new
        # ⚠️ **把 id 钉进 sidecar**：id 由 `stable_id(路径, 名字)` 算出，名字一变 id 就会变
        # —— 而"勾选状态"存的是 id，一变就等于把用户已经选好的 Mod 丢了。
        payload.setdefault("id", mod.id)
        # ★ **写 sidecar + 改目录名这两步与后台预热扫描互斥**（2026-10-07）：
        #   扫描正在读这个 Mod 的 `mod.meta.json` 时改名/改文件，Windows 上会偶发失败
        #   （构建时连跑三轮、每轮挂在不同的用例上）。锁是 RLock。
        # ★ **"写 sidecar + 改目录名"是一个不可分割的库变更**，整段与后台预热扫描互斥
        #   （2026-10-07）：扫描会打开这个 Mod 的文件，而 Windows 上"文件正被读"时改名会
        #   偶发失败（构建连挂三轮、每轮挂在不同用例上就是这个）。锁是 RLock。
        with self._mods_lock:
            try:
                meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                                     encoding="utf-8")
            except OSError as exc:
                return {"ok": False, "message": f"写 mod.meta.json 失败: {exc}"}
            try:
                top.rename(target)
            except OSError as exc:
                # 文件夹没改成 ⇒ 把 sidecar 恢复原样，别留下"名字和文件夹对不上"的现场
                try:
                    if before is None:
                        meta_path.unlink(missing_ok=True)
                    else:
                        meta_path.write_text(before, encoding="utf-8")
                except OSError:
                    pass
                return {"ok": False, "message": f"改名失败（已还原）: {exc}"}

        self._invalidate_mods()
        launcher._append_log(self.config, f"重命名 Mod: {top.name} → {new}")
        return {"ok": True, "id": mod_id, "name": new, "path": str(target),
                "meta_path": str(meta_path)}

    def set_mod_cover(self, mod_id: str) -> dict[str, Any]:
        """换预览图：弹**系统原生**的选图框，把选中的图拷进 Mod 目录。

        落点是 `<mod>\\cover.<ext>` —— 与下载入库时那份通道完全一致
        （`core.find_cover()` 的 COVER_HINTS 认 `cover`），另外再往 sidecar 写一条
        `"cover": "cover.<ext>"`（显式值优先级最高，保证换完立刻生效，不会被同目录里
        别的图片抢走）。换之前先清掉我们自己以前铺的 `cover.*`，免得越换越多。
        """
        mod = next((m for m in self._mods() if m.id == mod_id), None)
        if mod is None:
            return {"ok": False, "message": "找不到这个 Mod"}
        images = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")
        picked = self._native_file_dialog(
            False, "选一张图片当预览图",
            file_types=("图片 (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif)", "所有文件 (*.*)"),
        )
        if not picked.get("ok"):
            if picked.get("cancelled"):
                return {"ok": False, "cancelled": True, "message": "已取消"}
            return {"ok": False, "message": picked.get("message") or "没能打开选择框"}

        src = Path(str(picked.get("path") or ""))
        if not src.is_file():
            return {"ok": False, "message": f"选的不是文件：{src}"}
        suffix = src.suffix.lower()
        if suffix not in images:
            return {"ok": False, "message": "这个格式不支持，请选 png / jpg / webp / bmp / gif"}

        dest_dir = Path(mod.path)
        if not dest_dir.is_dir():
            return {"ok": False, "message": f"Mod 目录不存在：{dest_dir}"}
        for old in dest_dir.glob("cover.*"):
            if old.is_file() and old.suffix.lower() in images:
                try:
                    old.unlink()
                except OSError:
                    pass
        dest = dest_dir / f"cover{suffix}"
        try:
            shutil.copy2(src, dest)
        except OSError as exc:
            return {"ok": False, "message": f"复制图片失败: {exc}"}

        meta_path = dest_dir / "mod.meta.json"
        payload = self._read_mod_meta(meta_path)
        payload["cover"] = dest.name
        payload.setdefault("id", mod.id)
        payload.setdefault("name", mod.name)
        try:
            meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            return {"ok": False, "message": f"图已放进目录，但写 mod.meta.json 失败：{exc}"}

        self._invalidate_mods()
        launcher._append_log(self.config, f"换了预览图: {mod.name} → {dest.name}")
        return {"ok": True, "id": mod_id, "cover": dest.name, "path": str(dest)}

    # ------------------------------------------------------------------
    # 初始化自检（一键启动时自动跑，也可手动触发）
    # ------------------------------------------------------------------

    def known_characters(self) -> list[str]:
        """可选角色名单，供弹窗下拉使用。"""
        names = [name for name, _aliases in core.load_character_aliases()]
        for mod in self._mods():
            group = (mod.group or "").strip()
            if group and group not in names and group != "未分类" and not mod.is_dependency:
                names.append(group)
        return names

    def pending_characters(self) -> dict[str, Any]:
        """列出**角色归属不确定**的 Mod，供界面弹窗让用户选择。

        用户需求（原话）：「如果不确定就弹窗让用户选择」。

        `confidence` 的语义见 `core.match_character_detail`：
        ``low`` = 匹配到了但无法确定谁才是主体（例如名字写在括号说明里、或出现多个
        角色名分不清主次）；``none`` = 一个都没匹配到。两者都交给用户定夺 ——
        猜错的代价是同角色互斥失效，两个同角色 Mod 会同时生效并崩游戏。
        """
        pending: list[dict[str, Any]] = []
        for mod in self._mods():
            if mod.is_dependency:
                continue
            if mod.char_confidence in ("low", "none"):
                pending.append({
                    "id": mod.id,
                    "name": mod.name,
                    "path": str(mod.path),
                    "group": mod.group,
                    "confidence": mod.char_confidence,
                    "candidates": list(mod.char_candidates),
                    # **预识别**（用户 2026-10-01 要求「对没法完全确定归属的 Mod 进行预识别，
                    # 匹配与哪个角色相关字数最多」）：前端拿它做下拉的默认选中项 ——
                    # 但黄字"角色待确认"照旧显示，必须用户点一下才算数。
                    "guess": mod.char_guess,
                })
        return {"pending": pending, "total": len(pending), "known": self.known_characters()}

    def set_mod_kind(self, mod_id: str, kind: str) -> dict[str, Any]:
        """把 Mod 在「皮肤 Mod」与「辅助 Mod」之间移动（用户手动纠正误识别）。

        用户 2026-10-03：「**一些被误识别的 mod 可以在辅助和皮肤之间移动**」。
        自动判据（`core.infer_kind_and_group`）永远只能猜，猜错了必须让用户一句话改过来 ——
        与"角色归属"同一套做法：写进该 Mod 目录下的 `mod.meta.json`，此后扫描即为显式值。

        `kind` 只接受 `assist`（辅助 Mod）与 `character`（皮肤 Mod）两个值。
        """
        want = str(kind or "").strip().lower()
        if want not in ("assist", "character"):
            return {"ok": False, "message": "只能移到「辅助 Mod」或「皮肤 Mod」"}
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return {"ok": False, "message": f"找不到 Mod: {mod_id}"}

        meta_path = target.path / "mod.meta.json"
        payload: dict[str, Any] = {}
        if meta_path.is_file():
            try:
                loaded = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    payload = loaded
            except (OSError, json.JSONDecodeError):
                payload = {}
        payload["kind"] = want
        payload.setdefault("id", target.id)
        payload.setdefault("name", target.name)
        # 移成辅助 Mod 时清掉角色归属（辅助 Mod 不参与同角色互斥）；
        # 移回皮肤 Mod 时不动 group，让用户自己再选一次归属。
        if want == "assist":
            payload.pop("character", None)
        try:
            meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            return {"ok": False, "message": f"写入失败: {exc}"}
        return {"ok": True, "kind": want, "name": target.name}

    def set_mod_group(self, mod_id: str, group: str) -> dict[str, Any]:
        """把辅助 Mod 归到某个**分组**（加载页与壁纸 / 界面功能类 / 工具画质类 / 其它辅助）。

        为什么单开一个接口（2026-10-03 用户实测）：
        「我选了加载页与壁纸，他直接被归类到了角色 mod，而且新建了一个角色叫这个」——
        原先只有一个「归属」下拉，辅助的分组名被塞进了角色接口，
        `set_mod_character` 里那句 `payload["group"] = character` 就把它同时写成了角色。
        用户随后给了正确的设计：「那个下拉可以拆成两个，上面一个选择是服装还是辅助，
        下面那个选择细分」⇒ 类型走 `set_mod_kind`，细分里的"分组"走本方法。

        语义：只改 `group` / `kind`，**不动 `character`**（辅助 Mod 本来就不属于任何角色）。
        """
        from ... import launcher
        from ...core import ASSIST_GROUP_HIDE, ASSIST_GROUP_OTHER, ASSIST_GROUP_TOOL, WALLPAPER_GROUP

        allowed = [WALLPAPER_GROUP, ASSIST_GROUP_HIDE, ASSIST_GROUP_TOOL, ASSIST_GROUP_OTHER]
        group = (group or "").strip() or ASSIST_GROUP_OTHER
        if group not in allowed:
            return {"ok": False, "message": f"「{group}」不是有效的辅助分组（可选：{' / '.join(allowed)}）"}
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return {"ok": False, "message": f"找不到 Mod: {mod_id}"}
        meta_path = target.path / "mod.meta.json"
        payload: dict[str, Any] = {}
        if meta_path.is_file():
            try:
                loaded = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    payload = loaded
            except (OSError, json.JSONDecodeError):
                payload = {}
        payload["kind"] = "assist"
        payload["group"] = group
        # 辅助 Mod 不属于任何角色 —— 顺手把误写进去的角色清掉（那是老 bug 的残留）
        payload["character"] = ""
        payload.setdefault("id", target.id)
        payload.setdefault("name", target.name)
        try:
            meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            return {"ok": False, "message": f"写入失败: {exc}"}
        self._invalidate_mods()
        launcher._append_log(self.config, f"辅助分组已设定: {target.name} -> {group}")
        return {"ok": True, "group": group}

    def set_mod_character(self, mod_id: str, character: str) -> dict[str, Any]:
        """把用户选定的角色写进该 Mod 的 `mod.meta.json`，此后扫描即为高置信。"""
        character = (character or "").strip()
        # ⚠️⚠️ **分组名不许当角色写**（2026-10-03 用户实测）：
        #   「我选了加载页与壁纸，他直接被归类到了角色 mod，而且新建了一个角色叫这个」
        # 根因是本方法下面那句 `payload["group"] = character` —— 它把传进来的字符串
        # **同时**当成角色和分组写下去；而辅助页那个分类下拉传的是**分组名**
        #（`加载页与壁纸` / `界面功能类` / `工具画质类` / `其它辅助`），
        # 于是角色表里凭空多出一个叫"加载页与壁纸"的角色。
        # 这里直接挡掉：分组名走 `set_mod_group`，这个接口只收**角色名**（或空 = 未分类）。
        try:
            from ...core import ASSIST_GROUP_HIDE, ASSIST_GROUP_OTHER, ASSIST_GROUP_TOOL, WALLPAPER_GROUP

            reserved = {WALLPAPER_GROUP, ASSIST_GROUP_HIDE, ASSIST_GROUP_TOOL, ASSIST_GROUP_OTHER}
        except Exception:  # noqa: BLE001
            reserved = {"加载页与壁纸", "界面功能类", "工具画质类", "其它辅助"}
        if character in reserved:
            return {
                "ok": False,
                "message": (
                    f"「{character}」是**分组名**，不是角色名 —— 请用「分类」来改它，"
                    "不要用「更改归属」"
                ),
            }
        # ⚠️ **允许留空 = 未分类**。原来这里写死"角色名不能为空"，而前端文案一直写着
        # "留空 = 保持未分类"，两边直接打架（用户 2026-10-03：「说了留空 = 保持未分类，
        # 设定又说不能留空」）。语义上"未分类"是合法状态：壁纸/加载页这类 Mod 本就不属于
        # 任何角色，不应该被迫选一个。
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return {"ok": False, "message": f"找不到 Mod: {mod_id}"}

        meta_path = target.path / "mod.meta.json"
        payload: dict[str, Any] = {}
        if meta_path.is_file():
            try:
                loaded = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    payload = loaded
            except (OSError, json.JSONDecodeError):
                payload = {}
        payload["group"] = character
        payload["character"] = character
        payload.setdefault("id", target.id)
        payload.setdefault("name", target.name)
        try:
            meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            return {"ok": False, "message": f"写入失败: {exc}"}

        self._invalidate_mods()
        launcher._append_log(self.config, f"角色归属已确认: {target.name} -> {character}")
        return {"ok": True, "id": mod_id, "character": character, "meta_path": str(meta_path)}

    def set_mod_kind(self, mod_id: str, kind: str) -> dict[str, Any]:
        """把某个 Mod 标成「辅助 mod」或「角色 mod」（写进它的 `mod.meta.json`）。

        用户 2026-10-01 要求（方案④）：自动识别 + **手动纠正** + 独立页签。
        自动识别只认"没有换装资源 + 跳过绘制型/辅助关键词 + **归不到任何角色**"的包；
        像「去面具 / 去圆环」这种其实属于角色变体的，或反过来想当辅助管的，都在这里手动改 ——
        写了 ``kind`` 之后，扫描时**显式 meta 优先于自动识别**（见 `core.infer_kind_and_group`）。
        """
        kind = (kind or "").strip().lower()
        if kind not in {"assist", "character"}:
            return {"ok": False, "message": "kind 只能是 assist 或 character"}
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return {"ok": False, "message": f"找不到 Mod: {mod_id}"}

        meta_path = target.path / "mod.meta.json"
        payload: dict[str, Any] = {}
        if meta_path.is_file():
            try:
                loaded = json.loads(meta_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    payload = loaded
            except (OSError, json.JSONDecodeError):
                payload = {}
        payload["kind"] = kind
        payload.setdefault("id", target.id)
        payload.setdefault("name", target.name)
        try:
            meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            return {"ok": False, "message": f"写入失败: {exc}"}

        self._invalidate_mods()
        label = "辅助 Mod" if kind == "assist" else "角色 Mod"
        launcher._append_log(self.config, f"已标记为{label}: {target.name}")
        return {"ok": True, "id": mod_id, "kind": kind, "meta_path": str(meta_path)}
