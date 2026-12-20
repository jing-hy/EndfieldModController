# SPDX-License-Identifier: AGPL-3.0-only
"""商城与下载中心数据层入口。"""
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
from ...messages import msg
from ...usecases.session import index_tasks as uc_index
from ...usecases.session import state as uc_state
from ...usecases.store import installed as uc_installed
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect

class StoreMixin:
    """商城与下载中心数据层入口。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _store_index(self, *, allow_build: bool = False, force: bool = False,
                     cancel: Any = None, progress: Any = None) -> dict[str, Any]:
        """取全量索引：**GUI 线程上只读缓存，绝不发网络请求**（判据见用例层 index_action）。

        allow_build=True 才真去拉（只该由后台线程用）：这个方法会被界面按需调用，
        而拉一次索引是 15 个请求。
        """
        cached = modstore.load_index(self.config)
        action = uc_index.index_action(cached, allow_build=allow_build, force=force)
        if action == uc_index.INDEX_CACHED:
            return cached
        if action == uc_index.INDEX_STALE_ONLY:
            return uc_index.stale_index_payload()
        return modstore.ensure_index(
            self.config, force=force, cancel=cancel, progress=progress,
            log=self.session_ports.observe.log)

    def _store_task_snapshot(self) -> dict[str, Any]:
        with self._store_lock:
            return dict(self._store_task or {})

    def _store_start_task(self, kind: str, worker: Any) -> dict[str, Any]:
        """起一个商城后台任务（补全索引 / 批量扫描）——**同一时刻只允许一个**。

        闸门与状态行的形状都在用例层（store_task_guard / store_task_record）：
        两个任务并发会重复拉同一份索引（十几页请求 ×2），既慢又给站点添压力。
        """
        with self._store_lock:
            refusal = uc_index.store_task_guard(self._store_task)
            if refusal:
                return refusal
            self._store_task = uc_index.store_task_record(
                kind, started_at=self.session_ports.clock.stamp())
        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True}

    def mod_store_task_status(self) -> dict[str, Any]:
        """前端轮询：商城后台任务的进度 + 上次扫描结果（两件事共用一个入口）。"""
        return uc_index.store_status_payload(
            self._store_task_snapshot(), scan=fsutil.read_json(modstore.scan_path(self.config)))

    def _warm_up_store_index(self) -> None:
        """开机就在后台刷一次商城索引（**只发起、不等待**）。

        做什么：调 mod_store_prefetch() —— 是否真拉由用例层的 prefetch_wanted 判
        （完整索引一天、残缺十分钟）。放在预热里是因为用户要"点开管理器就开始刷新"，
        而不是"进了商城页才刷新"；进度写进 _store_task，商城页轮询的就是它。
        """
        self._note_if(uc_index.warm_up_log(self.mod_store_prefetch()))

    def mod_store_prefetch(self) -> dict[str, Any]:
        """后台补全全量索引（进商城页时调一次；缓存新鲜就立刻返回，什么都不做）。

        "新鲜"分两档（完整一天 / 残缺十分钟）由用例层 prefetch_wanted 判：
        残缺不该等一整天，那段时间里被漏掉的 Mod 用户根本看不到。
        """
        cached = modstore.load_index(self.config)
        state = modstore.index_state(cached)
        if cached.get("items") and uc_index.prefetch_wanted(
                state, has_items=True,
                ttl_complete=modstore.INDEX_TTL_SECONDS,
                ttl_incomplete=modstore.INDEX_INCOMPLETE_RETRY_SECONDS):
            return uc_index.prefetch_cached_payload(state)

        def worker() -> None:
            try:
                def progress(message: str) -> None:
                    with self._store_lock:
                        if self._store_task:
                            self._store_task["message"] = message

                fresh = self._store_index(allow_build=True, progress=progress)
                state_now = modstore.index_state(fresh)
                message = uc_index.index_message(fresh, state_now)
                self.session_ports.observe.log(f"商城: {message}")
                with self._store_lock:
                    if self._store_task:
                        self._store_task.update(
                            uc_index.store_done_fields(message, result={"index": state_now}))
            except Exception as exc:  # noqa: BLE001
                self.session_ports.observe.log(uc_index.store_failure_log(what="索引构建", exc=exc))
                with self._store_lock:
                    if self._store_task:
                        self._store_task.update(
                            uc_index.store_failure_fields(what="索引", exc=exc))
        return self._store_start_task("index", worker)

    def mod_store_refresh_index(self) -> dict[str, Any]:
        """**强制重建**全量索引（后台任务）。

        为什么需要这个入口：自动刷新有 TTL，而"我要找的那个 Mod 不见了"是用户**当场**
        就发现的事 —— 他不能等一天，也不该去猜"是不是缓存"。点一下立刻重来。
        """
        def worker() -> None:
            try:
                def progress(message: str) -> None:
                    with self._store_lock:
                        if self._store_task:
                            self._store_task["message"] = message

                fresh = self._store_index(allow_build=True, force=True, progress=progress)
                state_now = modstore.index_state(fresh)
                message = uc_index.index_message(fresh, state_now)
                self.session_ports.observe.log(f"商城: {message}")
                with self._store_lock:
                    if self._store_task:
                        self._store_task.update(
                            uc_index.store_done_fields(message, result={"index": state_now}))
            except Exception as exc:  # noqa: BLE001
                self.session_ports.observe.log(uc_index.store_failure_log(what="重建索引", exc=exc))
                with self._store_lock:
                    if self._store_task:
                        self._store_task.update(
                            uc_index.store_failure_fields(what="索引刷新", exc=exc))
        return self._store_start_task("index", worker)

    def mod_store_head_refresh(self, nsfw: str = "blur") -> dict[str, Any]:
        """**顶部增量刷新**：只拉最上面几页，把新 Mod 并进本地索引。

        用户 2026-11-07：「刷新应该增量刷新，改成点开 mod 商城页就刷新最上面，
        停留 mod 商城页就继续刷新」。所以**不是**全量重建：打开商城页拉第 1~2 页约 1 秒。
        busy / need_full 两种跳过由用例层 head_refresh_skip 决定（前端不该报错）。
        """
        mode = str(nsfw or "blur").lower()
        if mode not in ("show", "blur", "hide"):
            mode = "blur"
        try:
            result = modstore.head_refresh(
                self.config, log=self.session_ports.observe.log)
        except modstore.StoreBadRequest as exc:
            self.session_ports.observe.log(uc_index.store_reject_log(exc))
            return {"ok": False, "added": 0,
                    "message": uc_index.store_bad_request_message(exc)}
        except modstore.StoreUnreachable as exc:
            self.session_ports.observe.log(uc_index.store_unreachable_log(exc))
            return {"ok": False, "added": 0, "unreachable": True,
                    "message": uc_index.store_unreachable_message(exc)}
        if not result.get("ok"):
            payload, line = uc_index.head_refresh_skip(result)
            self._note_if(line)
            return payload
        items = result.get("items") or []
        state_now = modstore.index_state(result)
        # ⚠️ 成功也要留一行日志：否则用户只看到"索引 N 小时前"，判断不出顶部刷过没有。
        self.session_ports.observe.log(uc_index.head_refresh_log(
            result, index_items=state_now["items"]))
        return uc_index.head_refresh_payload(
            result, counts=modstore.category_counts(items, nsfw=mode), index=state_now)

    def mod_store_installed_list(self) -> list[dict[str, Any]]:
        """**库中现有**的 Mod 清单（商城卡片据此标「已安装」）。

        ⚠️ 2026-12-12 改口径（用户：「商城中显示已下载似乎不是依靠现有库中 mod 搜索而是依靠
        曾经下载搜索，这个要改成依靠库中现有搜索」）：旧实现**只收**带下载来源记录的
        （`source == gamebanana` + 数字 `source_id`），等于按"我曾经下载过"打标；
        用户手动整理过、改过名、或早期版本下进来的 Mod 就永远标不出来。现在**库里有什么就是
        什么**：每一份都进名单，来源 id 有就带上（最准），没有就让名字匹配兜底
        （`usecases/store/installed.py` 的两级比对）。

        名单本身走会话态缓存（启动预热建一次、库一变就失效），见 UC_STATE.installed_rows_snapshot。
        """
        facts: list[dict[str, Any]] = []
        seen_folders: set[Path] = set()
        for mod in self._mods():
            folder = Path(str(getattr(mod, "path", "") or ""))
            try:
                seen_folders.add(folder.resolve())
                mtime = folder.stat().st_mtime
            except OSError:
                mtime = 0.0
            facts.append({
                "id": mod.id, "name": mod.name, "folder": str(folder),
                "source": str(getattr(mod, "source", "") or ""),
                "source_id": str(getattr(mod, "source_id", "") or ""),
                "source_page": str(getattr(mod, "source_page", "") or ""),
                "info": fsutil.read_json(folder / moddl.DOWNLOAD_INFO_NAME),
                "mtime": mtime,
            })
        # 补扫库里没进 self._mods() 的目录（如无顶层 .ini 的 .bem 包）：
        # 只要带着 mod.meta.json 或 download-info.json，商城就该认出它「已在库中」。
        lib = self.config.library_path
        if lib.is_dir():
            for entry in (lib.iterdir() if lib.exists() else ()):
                if not entry.is_dir() or entry.name.startswith(("_", ".")) or entry.resolve() in seen_folders:
                    continue
                meta = fsutil.read_json(entry / "mod.meta.json")
                info = fsutil.read_json(entry / moddl.DOWNLOAD_INFO_NAME)
                if not (isinstance(meta, dict) and meta) and not (isinstance(info, dict) and info):
                    continue
                md, id_ = (meta if isinstance(meta, dict) else {}), (info if isinstance(info, dict) else {})
                facts.append({"id": str(md.get("id") or ""), "name": str(md.get("name") or id_.get("标题") or entry.name),
                              "folder": str(entry), "source": str(md.get("source") or ""),
                              "source_id": str(md.get("source_id") or ""), "source_page": str(md.get("source_page") or ""),
                              "info": id_, "mtime": entry.stat().st_mtime if entry.exists() else 0.0})
        return uc_installed.build_rows(facts, banana_id_of=moddl.gamebanana_id)

    def _installed_maps(self) -> dict[str, Any]:
        """库中 Mod 名单 → 两份查表（带会话态缓存：启动预热建、库一变就失效）。

        用户 2026-12-12：「可以在启动和 mod 库变更时刷新一份库中 mod 列表」——
        商城页每次滚动都会问它，绝不能每次把整个库连同每个 download-info.json 重读一遍。
        """
        rows = uc_state.installed_rows_snapshot(
            self.session_ports, self.mod_store_installed_list, self._mods_lock)
        return uc_installed.build_maps(rows)

    def mod_store_installed_map(self) -> dict[str, Any]:
        """给商城卡片标注用：`{香蕉网 mod id(字符串): {...}}`（只含认得出 id 的那些）。"""
        return self._installed_maps()["by_id"]

    @staticmethod
    def _store_filter(items: list[dict[str, Any]], *, category: int = 0, character: str = "",
                      sort: str = "updated", nsfw: str = "blur",
                      query: str = "") -> list[dict[str, Any]]:
        """本地筛选 + 排序 —— 服务端**不给**排序能力，点赞/浏览排行只能在这儿做。

        `category` 是香蕉网的根分类 id（`moddl.GAMEBANANA_ROOT_CATEGORIES` 里有全部三个）；
        `character` 来自分类树里的角色名（如 `Chen Qianyu`）。

        *nsfw* **三档**（用户 2026-10-07：「r18 应该是**显示、模糊、隐藏**三档」，照 JASM 的策略）：
        `show` 原样、`blur` 原样返回但由前端打码、`hide` 直接滤掉。
        """
        rows = list(items)
        if category:
            root = moddl.GAMEBANANA_ROOT_CATEGORIES.get(int(category), "")
            if root:
                rows = [row for row in rows
                        if str(row.get("root_category") or "").strip().lower() == root.lower()]
        if character:
            want = character.strip().lower()
            rows = [row for row in rows
                    if str(row.get("character") or "").strip().lower() == want]
        if str(nsfw) == "hide":
            rows = [row for row in rows if not row.get("nsfw")]
        if query:
            needle = query.lower()
            rows = [row for row in rows
                    if needle in str(row.get("name") or "").lower()
                    or needle in str(row.get("author") or "").lower()]
        return modstore.sort_items(rows, sort)

    def _store_payload(self, rows: list[dict[str, Any]], *, total: int, page: int,
                       per_page: int, source: str, installed: dict[str, Any],
                       indexed: bool, has_more: bool | None = None,
                       counts: dict[str, Any] | None = None,
                       index_meta: dict[str, Any] | None = None) -> dict[str, Any]:
        """统一出口：给每条打上「已安装 / 有更新」标记，再附来源与分页信息。

        `counts` = 分类/角色的条目数，**从列表用的同一份索引里数出来**（见
        `modstore.category_counts`）；`index_meta` = 这份索引的条数/是否完整/多久以前拿的。
        两个都只在该次列表确实来自本地索引时给 —— 界面据此把左边数字和右上角总数
        绑在同一份数据上（2026-11-07「分类数字和右上角不符」的修法）。
        """
        out: list[dict[str, Any]] = []
        for row in rows:
            # 「已安装」以**库里现在有没有**为准（id 优先、名字兜底，口径只在用例层）
            item = dict(row)
            item.update(uc_installed.installed_flags(
                installed, row, remote_updated=row.get("updated")))
            out.append(item)
        count = int(total or 0)
        payload = {
            "ok": True, "items": out, "total": count, "page": page, "per_page": per_page,
            "has_more": (page * per_page < count) if has_more is None else bool(has_more),
            "source": source, "indexed": bool(indexed),
            "installed_count": int((installed or {}).get("count") or 0),
        }
        if counts is not None:
            payload["counts"] = counts
        if index_meta is not None:
            payload["index"] = index_meta
        return payload

    @staticmethod
    def _counts_lookup(counts: Any) -> dict[str, int]:
        """`{名字: 条数}` → `{小写名字: 条数}`（比对时忽略首尾空格与大小写）。

        站点分类接口里的名字（Skins / Chen Qianyu）与索引里 `_aSubCategory` 的名字
        实测完全一致，但**不拿"实测一致"当契约** —— 差一个空格就让某个分类恒为 0。
        """
        lookup: dict[str, int] = {}
        if isinstance(counts, dict):
            for name, value in counts.items():
                key = str(name or "").strip().lower()
                if key:
                    lookup[key] = int(value or 0)
        return lookup

    def mod_store_list(self, options: Any = None) -> dict[str, Any]:
        """商城列表。

        `options`（对象）：`page` / `per_page` / `category`(根分类 id) / `character`(角色名) /
        `sort`(updated|added|likes|views) / `query` / `nsfw`(show|blur|hide)。

        **有全量索引时全部本地做**（筛选、排序、分页都是秒出，且不碰网络）；
        索引还没补好时才退回服务端分页 —— 界面因此**永远不会空等**。
        """
        opts = options if isinstance(options, dict) else {}
        page = max(1, int(opts.get("page") or 1))
        per_page = max(1, min(int(opts.get("per_page") or 24), 60))
        category = int(opts.get("category") or 0)
        character = str(opts.get("character") or "").strip()
        sort = str(opts.get("sort") or "updated")
        query = str(opts.get("query") or "").strip()
        nsfw = str(opts.get("nsfw") or "blur").lower()
        if nsfw not in ("show", "blur", "hide"):
            nsfw = "blur"
        installed = self._installed_maps()

        index = self._store_index(allow_build=False)
        if index.get("items") and not query:
            batch = self._store_filter(index["items"], category=category, character=character,
                                       sort=sort, nsfw=nsfw)
            start = (page - 1) * per_page
            return self._store_payload(
                batch[start:start + per_page], total=len(batch), page=page,
                per_page=per_page, source="index", installed=installed, indexed=True,
                # ⚠️ 分类数字与列表**同源**：同一个索引、同一条 nsfw 口径（R18「隐藏」时
                #    数字也要跟着少，否则又变成"写着 N 个、点进去只有 N 减 R18"）。
                counts=modstore.category_counts(index["items"], nsfw=nsfw),
                index_meta=modstore.index_state(index))

        try:
            if query:
                raw = modstore.search(query, page=page)
            elif category:
                raw = modstore.list_mods(page, modstore.PAGE_MAX, category)
            else:
                raw = modstore.list_recent(page, "new" if sort == "added" else "updated")
        except modstore.StoreBadRequest as exc:
            return {"ok": False, "message": msg("store.bad_request_with_param", error=exc)}
        except modstore.StoreUnreachable as exc:
            return {"ok": False, "unreachable": True,
                    "message": msg("store.unreachable") + (msg("store.detail_suffix", detail=exc) if str(exc) else "")}
        rows = self._store_filter(
            raw["items"], category=("" if query else category),
            character=character, sort=sort, nsfw=nsfw, query=("" if query else query))
        page_size = raw.get("per_page") or modstore.SUBFEED_PER_PAGE
        total = len(rows) if (character or nsfw == "hide") else raw["total"]
        return self._store_payload(rows, total=total, page=page, per_page=page_size,
                                   source=raw["source"], installed=installed, indexed=False)

    def mod_store_categories(self, force: bool = False) -> dict[str, Any]:
        """分类树（根分类 + 角色名单）—— 商城的两个筛选下拉。"""
        try:
            data = modstore.load_categories(
                self.config, force=bool(force),
                log=lambda line: launcher._append_log(self.config, line))
        except modstore.StoreBadRequest as exc:
            return {"ok": False, "message": msg("store.bad_request", error=exc)}
        except modstore.StoreUnreachable:
            return {"ok": False, "unreachable": True,
                    "message": msg("store.unreachable")}
        payload: dict[str, Any] = {"ok": True, **data, "counts_source": "site"}
        # ⚠️ 数字以**本地索引**为准（与列表同源，见 `modstore.category_counts`）。
        #    只有索引还没建好时才退回站点自报的 `_nItemCount`——那份缓存 TTL 一周，
        #    而列表索引 TTL 一天，两个时间点天然会对不上（2026-11-07 用户实测）。
        index = modstore.load_index(self.config)
        if index.get("items"):
            counted = modstore.category_counts(index["items"])
            roots = self._counts_lookup(counted.get("roots"))
            characters = self._counts_lookup(counted.get("characters"))
            payload["counts_source"] = "index"
            payload["index"] = modstore.index_state(index)
            payload["counts"] = counted
            payload["roots"] = [
                {**row, "count": roots.get(str(row.get("name") or "").strip().lower(), 0)}
                for row in (data.get("roots") or [])
            ]
            payload["characters"] = [
                {**row, "count": characters.get(str(row.get("name") or "").strip().lower(), 0)}
                for row in (data.get("characters") or [])
            ]
        return payload

    def mod_store_detail(self, mod_id: Any = 0) -> dict[str, Any]:
        """商城详情（版本 / 更新说明 / 文件大小 / 许可 / 作者）—— 点开卡片才调，属网络请求。"""
        try:
            data = modstore.detail(int(mod_id))
        except modstore.StoreBadRequest as exc:
            return {"ok": False, "message": msg("store.bad_request", error=exc)}
        except (modstore.StoreUnreachable, ValueError):
            return {"ok": False, "unreachable": True,
                    "message": msg("store.unreachable")}
        # 详情同样按「库里现在有没有」标（id 与标题都参与，口径见用例层 installed_flags）
        data.update(uc_installed.installed_flags(
            self._installed_maps(), {"id": mod_id, "name": data.get("name")},
            remote_updated=data.get("updated")))
        # 更新记录（用户 2026-10-07：「详情内容也参考 jasm」—— JASM 详情里有 Updates 页签）。
        # 直接复用现成实现：下载链路早就在用它决定"这一版需要下哪些文件"。
        try:
            data["updates"] = moddl.gamebanana_updates(int(mod_id))[:8]
        except Exception:  # noqa: BLE001 —— 拿不到更新记录不该让详情失败
            data["updates"] = []
        return {"ok": True, "item": data}

    def mod_store_prepare_images(self, urls: Any = None) -> dict[str, Any]:
        """批量把图片准备好，返回**可直接给 `<img src>` 的本地 URL**（正常路径）。  # noqa: D401

        用户 2026-10-07：「缩略图还是模糊而且**速度太慢**」。根因是每张图都得 base64 成
        data URI、经 pywebview 的桥**一张张**传（一页 24 张 ≈ 3 MB 字符串注入 + 24 次跨语言
        往返），为了压体积还只能把图缩小 ⇒ 又慢又糊。现在改成：后端把站点原图**原样**存进
        缓存目录，再由本地只读服务（`127.0.0.1` + 随机端口）直接发给 WebView2 ——
        并发、磁盘缓存、解码都归浏览器，后端零重编码。

        返回 `{ok, base, files: {源URL: 文件名}, failed: [源URL]}`；`base` 为空表示本地服务
        起不来，前端应回退到 `mod_store_thumbnail`（data URI 那条老路）。
        """
        wanted = urls if isinstance(urls, list) else ([urls] if urls else [])
        result = modstore.prepare_images(
            self.config, [str(item) for item in wanted if str(item or "").strip()],
            # ⚠️ **界面走"后台下 + 逐张出现"这条路**（2026-10-07 用户：「拉到下面也慢」）：
            #   同步等整批下完的话，一页 24 张要等**最后一张**到位才一起显示，等待全落在观感上。
            #   这里只返回已经在本地的那几张，缺的丢后台线程；前端按 600ms 轮询 `pending` 里
            #   还没到位的那些 ⇒ 图片变成"下好一张显一张"。
            background=True,
            log=lambda line: launcher._append_log(self.config, line))
        return {"ok": bool(result["base"]), **result}

    def character_gallery(self) -> dict[str, Any]:
        """「角色墙」数据：全部角色（含头像与 Mod 数），认不出的归入 other。"""
        from ... import character_avatars, character_sync

        table = character_sync.load_local(self.config)
        avatars = character_sync.avatar_map(self.config)

        by_character: dict[str, list[dict[str, Any]]] = {}
        other: list[dict[str, Any]] = []
        for mod in self._mods():
            payload = mod.to_dict(include_actions=False)
            # 只统计会出现在 Mod 列表里的条目（与 ModLibraryPage.groups 一致）。
            kind = str(payload.get("kind") or "")
            group = str(payload.get("conflict_group") or payload.get("group") or "")
            if group == "_deps" or kind in ("dependency", "tool", "assist"):
                continue
            item = {"id": mod.id, "name": mod.name}
            # 角色字段叫 char_guess；低置信度不硬塞给某个角色。
            owner = str(payload.get("char_guess") or "").strip()
            confidence = payload.get("char_confidence")
            if isinstance(confidence, str):
                weak = confidence.strip().lower() in ("low", "none", "")
            else:
                try:
                    weak = confidence is not None and float(confidence) < 0.5
                except (TypeError, ValueError):
                    weak = True
            (by_character.setdefault(owner, []) if (owner and not weak) else other).append(item)

        rows: list[dict[str, Any]] = []
        urls: list[str] = []
        seen_names: set[str] = set()
        for entry in table.get("characters") or []:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or "").strip()
            if not name:
                continue
            seen_names.add(name)
            url = avatars.get(name, "")
            if url:
                urls.append(url)
            owned = by_character.get(name, [])
            rows.append({
                "name": name,
                "codename": str(entry.get("codename") or ""),
                "key": str(entry.get("key") or ""),
                "avatar_url": url,
                "avatar": "",          # 下面是本地文件名；还没下好就是空（前端用占位块）
                "count": len(owned),
                "mods": owned,
            })
        # 不在官网表里的自定义/新角色 Mod 归入 other，避免在角色墙彻底消失
        for extra_name, extra_mods in by_character.items():
            if extra_name not in seen_names:
                other.extend(extra_mods)

        # 头像按显式任务下载；这里只回本地已有的和缺失数。
        for row in rows:
            row["avatar"] = character_avatars.local_avatar(self.config, row["avatar_url"])
        missing = sum(1 for row in rows if row["avatar_url"] and not row["avatar"])
        port = modstore._SERVER.ensure(modstore.thumb_root(self.config))
        return {
            "ok": True,
            "base": f"http://127.0.0.1:{port}" if port else "",
            "characters": rows,
            "other": {"count": len(other), "mods": other},
            "avatar_missing": missing,
            "pending": [],
        }

    def character_avatar_status(self) -> dict[str, Any]:
        """角色立绘下没下全（角色墙顶部那句提示用）。**只读本机，不联网。**"""
        from ... import character_avatars

        try:
            missing = len(character_avatars.missing_avatars(self.config))
        except Exception as exc:  # noqa: BLE001 —— 角色表坏了不该让角色墙打不开
            return {"ok": False, "message": msg("avatar.read_character_table_failed", error=exc), "missing": 0, "running": False}
        with self._avatar_lock:
            running = bool((self._avatar_task or {}).get("running"))
        return {"ok": True, "missing": missing, "running": running}

    def download_character_avatars(self) -> dict[str, Any]:
        """把缺的角色头像作为一个**显式下载任务**跑（下载页可见、带进度）。

        用户 2026-11-28：「不应该每次启动都连接，可以如果没下载就在角色 mod 那页上面
        提示一个角色立绘未下载并提供一个下载按钮到下载页去下载」。
        """
        from ... import character_avatars

        with self._avatar_lock:
            if (self._avatar_task or {}).get("running"):
                return {"ok": True, "started": False, "message": msg("avatar.downloading")}
            missing = character_avatars.missing_avatars(self.config)
            if not missing:
                return {"ok": True, "started": False, "message": msg("avatar.all_present")}
            self._avatar_task = {
                "running": True, "total": len(missing), "done": 0, "failed": 0,
                "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "message": "",
            }
        launcher._append_log(self.config, f"角色立绘: 开始下载 {len(missing)} 张")

        def progress(done: int, total: int) -> None:
            with self._avatar_lock:
                if self._avatar_task is not None:
                    self._avatar_task["done"] = int(done)
                    self._avatar_task["total"] = int(total)

        def run() -> None:
            message = ""
            failed = 0
            try:
                result = character_avatars.download_avatars(
                    self.config, missing, progress=progress,
                    log=lambda line: launcher._append_log(self.config, line))
                failed = len(result.get("failed") or [])
                done = int(result.get("done") or 0)
                message = f"完成 {done} 张" + (f"，{failed} 张失败（可再点一次重试）" if failed else "")
            except Exception as exc:  # noqa: BLE001 —— 失败要如实回写，不让进度条永远转
                failed = max(1, len(missing) - int((self._avatar_task or {}).get("done") or 0))
                message = f"下载失败：{exc}"
            finally:
                launcher._append_log(self.config, f"角色立绘: {message}")
                with self._avatar_lock:
                    if self._avatar_task is not None:
                        self._avatar_task["running"] = False
                        self._avatar_task["failed"] = failed
                        self._avatar_task["message"] = message

        threading.Thread(target=run, daemon=True, name="mc-avatar-dl").start()
        return {"ok": True, "started": True, "total": len(missing)}

    def character_sync_now(self) -> dict[str, Any]:
        """强制重抓一次官网角色表（顺带拿到最新的头像直链）—— 角色墙的「刷新」用。

        官网直链里带构建 hash、**会随改版变**，所以头像不是"抓一次就永久有效"；
        表太久没同步时由这里补一次。
        """
        from ... import character_sync

        try:
            payload = character_sync.sync(
                self.config, force=True, write=True,
                log=lambda line: launcher._append_log(self.config, line))
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "message": msg("avatar.official_table_refresh_failed", error=exc)}
        total = payload.get("total") if isinstance(payload, dict) else 0
        return {"ok": True, "total": int(total or 0)}

    def mod_store_thumbnail(self, url: str = "", width: Any = 0) -> dict[str, Any]:
        """**降级路径**：把一张图转成 data URI（本地图片服务起不来时才用）。

        正常路径是 `mod_store_prepare_images`（浏览器直连本地服务，又快又清晰）。这条留着
        是因为"图片全挂"比"慢一点"严重得多 —— 服务起不来时至少还能看图。

        ⚠️ **图片请求必须带超时**：实测请求一个不存在的尺寸会长时间挂起（不是秒回 404）。
        失败一律返回 `ok=False`：卡片退化成占位块，不该因此弹窗（用户没做错任何事）。
        """
        link = str(url or "").strip()
        if not link:
            return {"ok": False, "message": msg("avatar.no_image_url")}
        try:
            target_width = int(width) or modstore.PREVIEW_WIDTH
        except (TypeError, ValueError):
            target_width = modstore.PREVIEW_WIDTH
        target_width = max(64, min(target_width, 1920))
        target = modstore.thumb_path(self.config, link)
        if not target.is_file():
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                dependencies._http_get(link, target, timeout=10)
            except Exception as exc:  # noqa: BLE001
                try:
                    target.unlink(missing_ok=True)      # 别留半张图当缓存
                except OSError:
                    pass
                return {"ok": False, "message": msg("avatar.image_download_failed", error=exc)}
        try:
            from PIL import Image  # type: ignore

            with Image.open(target) as image:
                image = image.convert("RGB")
                image.thumbnail((target_width, target_width))
                buffer = io.BytesIO()
                image.save(buffer, format="JPEG", quality=82, optimize=True)
                raw = buffer.getvalue()
        except Exception:  # noqa: BLE001 —— 没有 PIL / 图坏了：原样回给前端，至少能显示
            try:
                raw = target.read_bytes()
            except OSError as exc:
                return {"ok": False, "message": str(exc)}
        if len(raw) > 1_500_000:
            return {"ok": False, "message": msg("avatar.image_too_large")}
        return {"ok": True,
                "data_uri": "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")}

    def mod_store_check_updates(self) -> dict[str, Any]:
        """**批量扫描**：库里从香蕉网来的 Mod，哪些有新版（后台跑 + 进度）。

        用户 2026-10-07：「mod 批量扫描、一键更新」。
        ⚠️ 刻意**不逐个查详情**：Mod/Index 的记录自带 _tsDateUpdated，707 条一次索引就够；
        逐个查详情 = 707 个请求（按 0.2s 节流约 2.5 分钟），既慢又最容易招来限流。
        """
        def worker() -> None:
            try:
                def progress(message: str) -> None:
                    with self._store_lock:
                        if self._store_task:
                            self._store_task["message"] = message

                index = modstore.ensure_index(
                    self.config, progress=progress, log=self.session_ports.observe.log)
                # 只比**认得出香蕉网编号**的那些：名字兜底匹配出来的没有远端 id，没得比
                # （compare_updates 也会跳过它们，这里先滤掉免得把"检查了几个"算大）。
                known = [row for row in self.mod_store_installed_list() if row.get("source_id")]
                verdict = modstore.compare_updates(known, index.get("items") or [])
                payload = uc_index.scan_payload(
                    verdict, checked_at=self.session_ports.clock.stamp(),
                    index_size=len(index.get("items") or []))
                try:
                    fsutil.write_json(modstore.scan_path(self.config), payload)
                except OSError as exc:
                    self.session_ports.observe.log(f"商城: 扫描结果写入失败（{exc}）")
                self.session_ports.observe.log(uc_index.scan_log(verdict))
                with self._store_lock:
                    if self._store_task:
                        self._store_task.update(
                            uc_index.store_done_fields(uc_index.scan_summary(verdict), result=payload))
            except Exception as exc:  # noqa: BLE001
                self.session_ports.observe.log(uc_index.store_failure_log(what="批量扫描", exc=exc))
                with self._store_lock:
                    if self._store_task:
                        self._store_task.update(
                            uc_index.store_failure_fields(what="扫描", exc=exc))
        return self._store_start_task("scan", worker)

    def mod_store_update_all(self, ids: Any = None) -> dict[str, Any]:
        """**一键更新**：把有更新的（或指定的一批）排进下载队列。

        故意不自己写下载：只是构造香蕉网页面地址交给 start_mod_download ——
        于是"按最新更新记录决定下哪些文件""同源旧版移出""解压入库""角色识别"
        全部复用既有链路（那条链路的每一步都有测试钉着）。
        该更新哪些、空清单怎么解释，由用例层 update_request 决定。
        """
        wanted, refusal = uc_index.update_request(
            ids or [], saved_rows=(fsutil.read_json(modstore.scan_path(self.config)).get("updates") or []))
        if refusal:
            return refusal
        urls = [f"https://gamebanana.com/mods/{mod_id}" for mod_id in wanted]
        result = self.start_mod_download(urls)
        if not result.get("ok"):
            return result
        self.session_ports.observe.log(f"商城: 一键更新排入 {result.get('added', 0)} 个任务")
        return {**result, "requested": len(urls)}
