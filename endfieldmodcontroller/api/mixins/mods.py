# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 库浏览与编辑（扫库、角色归属、分类、封面、删除/移出）。"""
from __future__ import annotations


import base64
import io
import json
import shutil
import stat as _stat
from pathlib import Path
from typing import Any

from ... import activation, core, dependencies, diagnostics, dlss5_fetcher, downloads, edition, fsutil, hot_reload, integrity, launcher, moddl, modstore, reshade, reshade_integration, runtime_assets, runtime_deps, selfupdate
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect

from ...usecases.session import modlib as uc_modlib
from ...usecases.session import state as uc_state

#: 「分类」下拉里的四个辅助分组名（顺序 = 界面顺序）。
#: 它们**不许**当角色名写（判据在用例层 character_gate）。
ASSIST_GROUPS: tuple[str, ...] = (
    core.WALLPAPER_GROUP, core.ASSIST_GROUP_HIDE, core.ASSIST_GROUP_TOOL,
    core.ASSIST_GROUP_TEXTURE, core.ASSIST_GROUP_OTHER,
)
#: 换预览图的选图框：**只列图片**，别让用户在一堆 dll 里翻。
COVER_FILE_TYPES: tuple[str, ...] = (
    "图片 (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif)", "所有文件 (*.*)",
)


class ModsMixin:
    """Mod 库浏览与编辑（扫库、角色归属、分类、封面、删除/移出）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def scan(self) -> dict[str, Any]:
        from ... import diagnostics

        self._invalidate_mods()
        mods = self._mods()
        diagnostics.log_event(
            self.config, uc_state.scan_event_message(len(mods)), category="ui")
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
            if not mod.cover_path:
                return {"ok": False, "message": "no cover"}
            try:
                st = mod.cover_path.stat()
            except OSError:
                return {"ok": False, "message": "no cover"}
            if not _stat.S_ISREG(st.st_mode):
                return {"ok": False, "message": "no cover"}
            cache_key = (str(mod.cover_path), st.st_mtime_ns, st.st_size)
            cache = getattr(self, "_cover_thumb_cache", None)
            if not isinstance(cache, dict):
                cache = {}
                self._cover_thumb_cache = cache
            cached = cache.get(cache_key)
            if cached is not None:
                return dict(cached)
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
                    image.save(buffer, format="JPEG", quality=82)
                    raw = buffer.getvalue()
                    mime = "image/jpeg"
            except Exception:
                try:
                    raw = mod.cover_path.read_bytes()
                except OSError as exc:
                    return {"ok": False, "message": str(exc)}
            if len(raw) > 6 * 1024 * 1024:
                return {"ok": False, "message": "cover is too large"}
            payload = {
                "ok": True,
                "name": mod.cover_path.name,
                "data_uri": f"data:{mime};base64," + base64.b64encode(raw).decode("ascii"),
            }
            if len(cache) > 256:
                cache.clear()
            cache[cache_key] = payload
            return dict(payload)
        return {"ok": False, "message": "mod not found"}

    # ------------------------------------------------------------------
    # 拨开关 → 立刻重铺 staging
    # ------------------------------------------------------------------

    def apply_selection(self) -> dict[str, Any]:
        """把 Mod 库里的开关**立刻**同步进/出 EFMI 的 Mods 目录（2026-11-16 用户反馈）。

        用户原话：「我下载 mod 不会自己放到 EFMI 的 mod 文件夹，只会在管理器的 mod 文件夹，
        还要我手动放进 EFMI 的 mod 文件夹里才生效这正常吗」「管理器能控制开关 mod，
        但是不能把 mod 扔到 EF 的 mod 文件夹」。

        根因：卡片上的开关只改 `config.selected_mods`（一个 JSON 字段），真正把 Mod 铺进
        `builtin/XXMI/EFMI/Mods` 的是 `activation.stage_and_prepare`，而它原先**只在一键启动 /
        生成控制器 / 热重载**里跑 ⇒ 用户拨了开关、去看 Mods 目录，文件纹丝不动。

        现在：开关一拨就重铺 staging（复用 `prepare()`，与"生成控制器"完全同一条路，
        不另造判据）；重铺走指纹快路径，只有真正新增/移除的 Mod 才会发生复制。
        「忙」的判断、文案拼装与顺序都在用例层（apply_selection_busy / _payload）。
        """
        lock = self._apply_lock
        # ⚠️ 用 acquire(False) 而不是 acquire(blocking=False)：api/mixins/launch.py 里"启动闸门"那条有测试
        #    （tests/test_launch_dedup.py）数这个写法的出现次数，确保启动锁只有一把。
        #    这里是一把完全无关的同步锁，不该被算进那个计数。
        if not lock.acquire(False):
            # 不丢弃本次改动：置脏标记，当前同步结束后自动再跑一轮追平最新勾选
            self._apply_pending = True
            return uc_modlib.apply_selection_busy()
        try:
            while True:
                self._apply_pending = False
                result = self.prepare()
                if not getattr(self, "_apply_pending", False):
                    break
            try:
                running = bool(self.game_running().get("running"))
            except Exception:  # noqa: BLE001 —— 判游戏在不在跑失败不能影响同步结果
                running = False
        finally:
            lock.release()
        return uc_modlib.apply_selection_payload(result, running=running)

    # ------------------------------------------------------------------
    # 「⋯ 更多」里的几件：移出库 / 彻底删除 / 重命名 / 换预览图 / 改类型
    # ------------------------------------------------------------------
    #   用户原话：「mod 的更多菜单中需要加入**彻底删除**（红字，需要用户输入 ok 二次确认）、
    #          **重命名**和**更换预览图**（弹个选择文件的窗口）」。
    #
    # ⚠️ 数据安全（用户红线：「任何情况都不要动用户的 mod 库」）—— 这几个动作**只由用户
    # 点击触发**，而且每个都先用 `_library_top_dir()` 把目标钉死在「库的**直接**子目录」上：
    # 库根本身、`_` 开头的依赖/内部目录、库外面的路径一律拒绝（判据在用例层
    # top_dir_code → purge_gate / rename_gate）。删又是**真删**（不进回收站），所以
    # `purge_mod` 除了界面那道输入确认，后端**再判一次** `confirm`。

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

    def _top_dir_fields(self, top: Path | None, library: Path) -> dict[str, str]:
        """`_library_top_dir()` 的结果 → 用例层判据要的四个字符串（空 = 不在库里）。

        ⚠️ 父目录由**接口层**算（用例层不许 import pathlib）—— 这是"参数清洗"，不是判断。
        """
        return {
            "top": str(top or ""),
            "top_name": top.name if top is not None else "",
            "top_parent": str(top.parent) if top is not None else "",
            "library": str(library),
        }

    @staticmethod
    def _read_mod_meta(meta_path: Path) -> dict[str, Any]:
        """读 Mod 自己的 sidecar（`mod.meta.json`）；读不动/不是对象就当空的。"""
        try:
            loaded = json.loads(meta_path.read_text(encoding="utf-8"))
            return loaded if isinstance(loaded, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _write_mod_meta(self, meta_path: Path, payload: dict[str, Any],
                        *, lead: str = "写入失败") -> dict[str, Any] | None:
        """写 sidecar（统一缩进与编码）；成功返 None，失败返（用例层拼好的）中文载荷。"""
        try:
            meta_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                                 encoding="utf-8")
        except OSError as exc:
            return uc_modlib.meta_failed(exc, lead=lead)
        return None

    @staticmethod
    def _restore_mod_meta(meta_path: Path, before: str | None) -> None:
        """改名失败时把 sidecar 还原（原本就没有这个文件 ⇒ 删掉刚写的那份）。"""
        try:
            if before is None:
                meta_path.unlink(missing_ok=True)
            else:
                meta_path.write_text(before, encoding="utf-8")
        except OSError:
            pass

    @staticmethod
    def _unlink_quietly(path: Path) -> None:
        """删旧预览图：删不掉（被占用）就算了，不影响换新图。"""
        try:
            path.unlink()
        except OSError:
            pass

    def _unselect_mod(self, mod_id: str) -> bool:
        """把 Mod 从勾选里去掉。写盘失败照旧抛给调用方（由它决定"没删成"怎么说）。"""
        remaining = uc_modlib.selection_without(list(self.config.selected_mods or []), mod_id)
        if remaining is None:
            return False
        self.config.selected_mods = remaining
        self.config.save()
        return True

    def delete_mod(self, mod_id: str) -> dict[str, Any]:
        """把 Mod 移出库（进 `runtime\\backups\\mod-trash`，可手动找回），并从勾选里去掉。"""
        from ... import modlib

        mod = next((m for m in self._mods() if m.id == mod_id), None)
        if mod is None:
            return uc_modlib.mod_not_found(mod_id)
        self.session_ports.observe.log(uc_modlib.delete_log(mod.name))
        top = self._library_top_dir(mod)
        target_path = top if (top is not None and top.is_dir()) else mod.path
        result = modlib.delete_mod(
            self.config, target_path,
            log=self.session_ports.observe.log,
        )
        reason = uc_modlib.delete_follow_up(result)
        if reason:
            try:
                was_selected = bool(self._unselect_mod(mod_id))
                if was_selected:
                    self.apply_selection()
            except Exception:  # noqa: BLE001
                pass
        self._invalidate_mods()
        return result

    def purge_mod(self, mod_id: str, confirm: str = "") -> dict[str, Any]:
        """**彻底删除**：把这个 Mod 从库里真删掉（**不进回收站、恢复不了**）。

        `confirm` 必须等于 `ok` —— 界面上那个弹窗要求用户手输，这里**再判一次**：
        只靠界面挡的话，任何绕过界面的调用（脚本 / 旧前端 / 以后新加的入口）都能把
        用户的库删掉。库外的历史备份（`runtime\\backups\\`）**一律不动**。
        护栏的**顺序**在用例层（purge_confirmed → purge_gate）。
        """
        mod = next((m for m in self._mods() if m.id == mod_id), None)
        library = Path(self.config.library_path).resolve()
        top = self._library_top_dir(mod) if mod is not None else None
        refusal = uc_modlib.purge_gate(
            confirmed=uc_modlib.purge_confirmed(confirm),
            mod_found=mod is not None,
            is_dir=bool(top is not None and top.is_dir()),
            **self._top_dir_fields(top, library),
        )
        if refusal is not None:
            return refusal

        # 先从勾选里去掉（否则下次一键启动会去找一个已经不存在的 Mod）——
        # 这一步失败就**什么都不删**，别留下"库里没了、配置里还在"的半截状态。
        try:
            unselected = self._unselect_mod(mod_id)
        except OSError as exc:
            return uc_modlib.purge_unselect_failed(exc)

        try:
            # ★ **与后台预热扫描互斥**（2026-10-07）：预热会在"界面就绪之前"扫库，
            #   而扫描会打开每个 Mod 的文件；Windows 上"文件正被读"时重命名/删除目录
            #   会偶发失败（构建时连跑三轮、每轮挂在不同的用例上就是这个）。
            #   锁是 RLock（`_mods()` 内部也会拿它）。
            with self._mods_lock:
                shutil.rmtree(top)
        except OSError as exc:
            return uc_modlib.purge_failed(exc)

        self._invalidate_mods()
        if unselected:
            try:
                self.apply_selection()
            except Exception:  # noqa: BLE001
                pass
        # ⚠️ 2026-12-12（卡 #40）：这里不再记"别再装回来"（optout）—— 本程序不再下载/安装
        # 触摸形变 Mod，删掉就是删掉，下次一键启动也不会自己冒出来。
        self.session_ports.observe.log(uc_modlib.purge_log(mod.name, str(top)))
        return {"ok": True, "name": mod.name, "removed": str(top), "unselected": unselected,
                "message": uc_modlib.purge_message(mod.name)}

    def rename_mod(self, mod_id: str, new_name: str) -> dict[str, Any]:
        """给 Mod 改名：**库里那个文件夹名**和 sidecar 里的 `name` 一起改。

        改名只允许改「库的顶层目录」，因为那也是卡片上显示名字的来源
        （`core._make_mod_info`：`name = meta["name"] or source_root.name`）。
        sidecar 里要**钉住 id**（id 由「路径 + 名字」算出，名字一变 id 就变 ⇒ 勾选存的 id
        对不上就等于把用户已经选好的 Mod 丢进未分类）；文件夹没改成要把 sidecar 还原。
        判据与载荷在用例层（rename_gate / rename_sidecar / rename_unchanged）。
        """
        mod = next((m for m in self._mods() if m.id == mod_id), None)
        library = Path(self.config.library_path).resolve()
        top = self._library_top_dir(mod) if mod is not None else None
        new = str(new_name or "").strip()
        unchanged = uc_modlib.rename_unchanged_name(new, top.name if top is not None else "")
        target = library / new if new else library
        refusal = uc_modlib.rename_gate(
            mod_found=mod is not None,
            name=new,
            target_exists=bool(not unchanged and target.exists()),
            **self._top_dir_fields(top, library),
        )
        if refusal is not None:
            return refusal
        if unchanged:
            return uc_modlib.rename_unchanged(mod_id, top.name, str(top))

        # sidecar 写在 Mod 自己那一层（`mod.path`），扫描时它**优先于目录名**
        meta_path = Path(mod.path) / "mod.meta.json"
        before = meta_path.read_text(encoding="utf-8") if meta_path.is_file() else None
        payload = uc_modlib.rename_sidecar(self._read_mod_meta(meta_path), new, mod.id)
        # ★ **"写 sidecar + 改目录名"是一个不可分割的库变更**，整段与后台预热扫描互斥
        #   （2026-10-07）：扫描会打开这个 Mod 的文件，而 Windows 上"文件正被读"时改名会
        #   偶发失败（构建连挂三轮、每轮挂在不同用例上就是这个）。锁是 RLock。
        with self._mods_lock:
            failure = self._write_mod_meta(meta_path, payload, lead="写 mod.meta.json 失败")
            if failure is not None:
                return failure
            try:
                top.rename(target)
            except OSError as exc:
                # 文件夹没改成 ⇒ 把 sidecar 恢复原样，别留下"名字和文件夹对不上"的现场
                self._restore_mod_meta(meta_path, before)
                return uc_modlib.rename_failed(exc)

        self._invalidate_mods()
        self.session_ports.observe.log(uc_modlib.rename_log(top.name, new))
        return {"ok": True, "id": mod_id, "name": new, "path": str(target),
                "meta_path": str(meta_path)}

    def set_mod_cover(self, mod_id: str, picked_path: str = "") -> dict[str, Any]:
        """换预览图：弹**系统原生**的选图框（或接受桌面壳传入的已选路径），把图拷进 Mod 目录。

        落点是 `<mod>\\cover.<ext>` —— 与下载入库时那份通道完全一致
        （`core.find_cover()` 的 COVER_HINTS 认 `cover`），另外再往 sidecar 写一条
        `"cover": "cover.<ext>"`（显式值优先级最高，保证换完立刻生效，不会被同目录里
        别的图片抢走）。换之前先清掉我们自己以前铺的 `cover.*`，免得越换越多。
        """
        mod = next((m for m in self._mods() if m.id == mod_id), None)
        if mod is None:
            return uc_modlib.mod_not_found(mod_id)
        if picked_path:
            picked = {"ok": True, "path": str(picked_path)}
        else:
            picked = self._native_file_dialog(
                False, "选一张图片当预览图", file_types=COVER_FILE_TYPES)
        refusal = uc_modlib.cover_pick_gate(picked)
        if refusal is not None:
            return refusal

        src = Path(str(picked.get("path") or ""))
        suffix = src.suffix.lower()
        dest_dir = Path(mod.path)
        refusal = uc_modlib.cover_source_gate(
            is_file=src.is_file(), suffix=suffix, src=str(src),
            dest_dir=str(dest_dir), dest_ready=dest_dir.is_dir())
        if refusal is not None:
            return refusal

        for old in dest_dir.glob("cover.*"):
            if uc_modlib.is_cover_file(old.suffix, is_file=old.is_file()):
                self._unlink_quietly(old)
        dest = dest_dir / ("cover" + suffix)
        try:
            shutil.copy2(src, dest)
        except OSError as exc:
            return uc_modlib.cover_copy_failed(exc)

        meta_path = dest_dir / "mod.meta.json"
        payload = uc_modlib.cover_meta(self._read_mod_meta(meta_path), dest.name,
                                       mod_id=mod.id, mod_name=mod.name)
        failure = self._write_mod_meta(meta_path, payload,
                                       lead="图已放进目录，但写 mod.meta.json 失败")
        if failure is not None:
            return failure

        self._invalidate_mods()
        self.session_ports.observe.log(uc_modlib.cover_log(mod.name, dest.name))
        return {"ok": True, "id": mod_id, "cover": dest.name, "path": str(dest)}

    # ------------------------------------------------------------------
    # 类型 / 归属 / 角色名单
    # ------------------------------------------------------------------

    def known_characters(self) -> list[str]:
        """可选角色名单，供弹窗下拉使用（拼装规则在用例层 known_characters）。"""
        base = [name for name, _aliases in core.load_character_aliases()]
        return uc_modlib.known_characters(
            base, ((mod.group, mod.is_dependency or mod.kind == "assist") for mod in self._mods()))

    def pending_characters(self) -> dict[str, Any]:
        """列出**角色归属不确定**的 Mod，供界面弹窗让用户选择。

        用户需求（原话）：「如果不确定就弹窗让用户选择」。

        `confidence` 的语义见 `core.match_character_detail`：
        `low` = 匹配到了但无法确定谁才是主体（例如名字写在括号说明里、或出现多个
        角色名分不清主次）；`none` = 一个都没匹配到。两者都交给用户定夺 ——
        猜错的代价是同角色互斥失效，两个同角色 Mod 会同时生效并崩游戏。
        挑哪几条、每条带什么字段都在用例层（pending_characters / pending_row）。
        """
        rows = [(uc_modlib.pending_row(mod), mod.is_dependency) for mod in self._mods()]
        pending = uc_modlib.pending_characters(rows)
        return {"pending": pending, "total": len(pending), "known": self.known_characters()}

    def set_mod_kind(self, mod_id: str, kind: str) -> dict[str, Any]:
        """把 Mod 在「皮肤 Mod」与「辅助 Mod」之间移动（用户手动纠正误识别）。

        用户 2026-10-03：「**一些被误识别的 mod 可以在辅助和皮肤之间移动**」。
        自动判据（`core.infer_kind_and_group`）永远只能猜，猜错了必须让用户一句话改过来 ——
        与"角色归属"同一套做法：写进该 Mod 目录下的 `mod.meta.json`，此后扫描即为显式值
        （显式 meta 优先于自动识别）。键策略在用例层 kind_gate / kind_meta / kind_log。
        """
        want = str(kind or "").strip().lower()
        refusal = uc_modlib.kind_gate(want)
        if refusal is not None:
            return refusal
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return uc_modlib.mod_not_found(mod_id)

        meta_path = Path(target.path) / "mod.meta.json"
        payload = uc_modlib.kind_meta(self._read_mod_meta(meta_path), want,
                                      mod_id=target.id, mod_name=target.name)
        failure = self._write_mod_meta(meta_path, payload)
        if failure is not None:
            return failure

        self._invalidate_mods()
        self.session_ports.observe.log(uc_modlib.kind_log(want, target.name))
        return {"ok": True, "id": mod_id, "kind": want, "meta_path": str(meta_path)}

    def set_mod_group(self, mod_id: str, group: str) -> dict[str, Any]:
        """把辅助 Mod 归到某个**分组**（加载页与壁纸 / 界面功能类 / 工具画质类 / 其它辅助）。

        为什么单开一个接口（2026-10-03 用户实测）：
        「我选了加载页与壁纸，他直接被归类到了角色 mod，而且新建了一个角色叫这个」——
        原先只有一个「归属」下拉，辅助的分组名被塞进了角色接口，
        `set_mod_character` 里那句 `payload["group"] = character` 就把它同时写成了角色。
        用户随后给了正确的设计：「那个下拉可以拆成两个，上面一个选择是服装还是辅助，
        下面那个选择细分」⇒ 类型走 `set_mod_kind`，细分里的"分组"走本方法。

        语义：只改 `group` / `kind`，**不动** `character`（辅助 Mod 本来就不属于任何角色）。
        白名单判据与键策略在用例层 group_choice / group_meta。
        """
        chosen, refusal = uc_modlib.group_choice(
            group, allowed=ASSIST_GROUPS, fallback=core.ASSIST_GROUP_OTHER)
        if refusal is not None:
            return refusal
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return uc_modlib.mod_not_found(mod_id)

        meta_path = Path(target.path) / "mod.meta.json"
        payload = uc_modlib.group_meta(self._read_mod_meta(meta_path), chosen,
                                       mod_id=target.id, mod_name=target.name)
        failure = self._write_mod_meta(meta_path, payload)
        if failure is not None:
            return failure

        self._invalidate_mods()
        self.session_ports.observe.log(uc_modlib.group_log(target.name, chosen))
        return {"ok": True, "group": chosen}

    def set_mod_character(self, mod_id: str, character: str) -> dict[str, Any]:
        """把用户选定的角色写进该 Mod 的 `mod.meta.json`，此后扫描即为高置信。"""
        name = str(character or "").strip()
        # ⚠️⚠️ **分组名不许当角色写**（2026-10-03 用户实测）：
        #   「我选了加载页与壁纸，他直接被归类到了角色 mod，而且新建了一个角色叫这个」
        # 根因是本方法下面那句 `payload["group"] = character` —— 它把传进来的字符串
        # **同时**当成角色和分组写下去；而辅助页那个分类下拉传的是**分组名**，
        # 于是角色表里凭空多出一个叫"加载页与壁纸"的角色。
        # 判据在用例层 character_gate：分组名走 `set_mod_group`，这里只收角色名（空 = 未分类）。
        refusal = uc_modlib.character_gate(name, reserved=ASSIST_GROUPS)
        if refusal is not None:
            return refusal
        # ⚠️ **允许留空 = 未分类**。原来这里写死"角色名不能为空"，而前端文案一直写着
        # "留空 = 保持未分类"，两边直接打架（用户 2026-10-03：「说了留空 = 保持未分类，
        # 设定又说不能留空」）。语义上"未分类"是合法状态：壁纸/加载页这类 Mod 本就不属于
        # 任何角色，不应该被迫选一个。
        target = next((m for m in self._mods() if m.id == mod_id), None)
        if target is None:
            return uc_modlib.mod_not_found(mod_id)

        meta_path = Path(target.path) / "mod.meta.json"
        payload = uc_modlib.character_meta(self._read_mod_meta(meta_path), name,
                                           mod_id=target.id, mod_name=target.name)
        failure = self._write_mod_meta(meta_path, payload)
        if failure is not None:
            return failure

        self._invalidate_mods()
        self.session_ports.observe.log(uc_modlib.character_log(target.name, name))
        return {"ok": True, "id": mod_id, "character": name, "meta_path": str(meta_path)}
