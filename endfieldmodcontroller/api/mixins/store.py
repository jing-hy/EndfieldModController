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
from ...config import AppConfig, auto_detect_migoto_loader, auto_detect_official_launcher, auto_detect_xxmi, cached_detect


class StoreMixin:
    """商城与下载中心数据层入口。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def _store_index(self, *, allow_build: bool = False, force: bool = False,
                     cancel: Any = None, progress: Any = None) -> dict[str, Any]:
        """取全量索引：**GUI 线程上只读缓存，绝不发网络请求**。

        `allow_build=True` 才真去拉（只该由后台线程用）。理由与 `get_state()` 里那几处
        "读缓存不扫盘"完全一致：这个方法会被界面按需调用，而拉一次索引是 15 个请求。
        """
        cached = modstore.load_index(self.config)
        if cached.get("items") and not force:
            return cached
        if not allow_build:
            return {"items": [], "total": 0, "stale": True}
        return modstore.ensure_index(
            self.config, force=force, cancel=cancel, progress=progress,
            log=lambda line: launcher._append_log(self.config, line))

    def _store_task_snapshot(self) -> dict[str, Any]:
        with self._store_lock:
            return dict(self._store_task or {})

    def _store_start_task(self, kind: str, worker: Any) -> dict[str, Any]:
        """起一个商城后台任务（补全索引 / 批量扫描）——**同一时刻只允许一个**。

        两个任务并发跑会重复拉同一份索引（十几页请求 ×2），既慢又给站点添压力。
        """
        with self._store_lock:
            if self._store_task and self._store_task.get("running"):
                return {"ok": False,
                        "message": f"上一个商城任务还在跑（{self._store_task.get('message') or ''}）"}
            self._store_task = {
                "kind": kind, "running": True,
                # 索引刷新与"批量扫描"用同一套状态行 ⇒ 两边的开场白也统一（用户
                # 2026-11-07 要求自动刷新与手动刷新"显示一样"）。
                "message": "正在刷新索引…" if kind == "index" else "准备中…",
                "result": {}, "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
        threading.Thread(target=worker, daemon=True).start()
        return {"ok": True, "started": True}

    def mod_store_task_status(self) -> dict[str, Any]:
        """前端轮询：商城后台任务的进度 + 上次扫描结果（两件事共用一个入口）。"""
        task = self._store_task_snapshot()
        return {
            "ok": True,
            "running": bool(task.get("running")),
            "kind": str(task.get("kind") or ""),
            "message": str(task.get("message") or ""),
            "result": task.get("result") or {},
            "scan": fsutil.read_json(modstore.scan_path(self.config)),
        }

    def _warm_up_store_index(self) -> None:
        """开机就在后台刷一次商城索引（**只发起、不等待**）。

        做什么：调 `mod_store_prefetch()` —— 是否真的拉取由 `modstore.ensure_index`
        的 TTL 判（完整索引一天、残缺索引十分钟），这里不重复实现判据。
        为什么放在预热里：用户要的是"点开管理器就开始刷新"，而不是"进了商城页才刷新"；
        真正拉取仍在 `_store_start_task` 起的线程里，进度写进 `_store_task`，
        商城页轮询的就是它（所以自动刷新与手动刷新**显示完全一致**）。
        """
        result = self.mod_store_prefetch()
        if result.get("ok") and result.get("started"):
            launcher._append_log(
                self.config, "商城索引：程序启动后自动刷新已开始（进度见商城页状态行）")
        elif result.get("cached"):
            launcher._append_log(
                self.config,
                f"商城索引：{self._format_age(result.get('age'))}更新过"
                f"（{result.get('total') or 0} 个 Mod），本次不刷新")
        else:
            launcher._append_log(
                self.config,
                f"商城索引：自动刷新未开始（{result.get('message') or '未知原因'}）")

    @classmethod
    def _store_index_message(cls, index: dict[str, Any], state: dict[str, Any]) -> str:
        """索引任务结束后给用户看的一句话 —— **必须如实**（刷新失败/残缺不许说"就绪"）。

        旧实现无论刷新成功、失败还是残缺都写"索引就绪（N 个 Mod）"，
        于是"少了一批 Mod"和"用的是几天前的数据"都看不出来（2026-11-07 用户实测）。
        """
        items = int(state.get("items") or 0)
        total = int(state.get("total") or items)
        if index.get("reused_cache"):
            age_text = cls._format_age(state.get("age"))
            which = "上次缓存的索引" if age_text == "刚刚" else f"{age_text}的索引"
            return (f"索引刷新失败，暂用{which}（{items} 个 Mod）—— 下次进商城会自动重试")
        if not state.get("complete"):
            parts = [f"索引不完整（{items}/{total} 个 Mod"]
            failed = len(state.get("failed_pages") or [])
            if failed:
                parts.append(f"，{failed} 页没取到")
            reused = int(state.get("reused") or 0)
            if reused:
                parts.append(f"，已补回 {reused} 条旧条目")
            return "".join(parts) + "）—— 稍后会自动重试，也可点「刷新索引」立即重来"
        return f"索引就绪（{items} 个 Mod）"

    def mod_store_prefetch(self) -> dict[str, Any]:
        """后台补全全量索引（进商城页时调一次；缓存新鲜就立刻返回，什么都不做）。

        "新鲜"分两档：**完整**索引按一天算；**残缺**索引 10 分钟后就能再试
        （残缺不该等一整天，那段时间里被漏掉的 Mod 用户根本看不到）。
        """
        cached = modstore.load_index(self.config)
        state = modstore.index_state(cached)
        fresh_enough = (modstore.INDEX_TTL_SECONDS if state["complete"]
                        else min(modstore.INDEX_TTL_SECONDS, modstore.INDEX_INCOMPLETE_RETRY_SECONDS))
        if cached.get("items") and state["age"] < fresh_enough:
            return {"ok": True, "cached": True, "total": state["items"],
                    "age": int(state["age"]), "complete": state["complete"]}

        def worker() -> None:
            try:
                def progress(message: str) -> None:
                    with self._store_lock:
                        if self._store_task:
                            self._store_task["message"] = message

                fresh = self._store_index(allow_build=True, progress=progress)
                state_now = modstore.index_state(fresh)
                message = self._store_index_message(fresh, state_now)
                launcher._append_log(self.config, f"商城: {message}")
                with self._store_lock:
                    if self._store_task:
                        self._store_task["running"] = False
                        self._store_task["message"] = message
                        self._store_task["result"] = {"index": state_now}
            except Exception as exc:  # noqa: BLE001
                launcher._append_log(self.config, f"商城: 索引构建失败（{exc}）")
                with self._store_lock:
                    if self._store_task:
                        self._store_task["running"] = False
                        self._store_task["message"] = f"索引失败：{exc}"
        return self._store_start_task("index", worker)

    def mod_store_refresh_index(self) -> dict[str, Any]:
        """**强制重建**全量索引（后台任务）。

        为什么需要这个入口：自动刷新有 TTL，而"我要找的那个 Mod 不见了"是用户**当场**
        就发现的事 —— 他不能等一天，也不该去猜"是不是缓存"。点一下立刻重来；
        索引残缺时前端也会把这条入口摆出来。
        """
        def worker() -> None:
            try:
                def progress(message: str) -> None:
                    with self._store_lock:
                        if self._store_task:
                            self._store_task["message"] = message

                fresh = self._store_index(allow_build=True, force=True, progress=progress)
                state_now = modstore.index_state(fresh)
                message = self._store_index_message(fresh, state_now)
                launcher._append_log(self.config, f"商城: {message}")
                with self._store_lock:
                    if self._store_task:
                        self._store_task["running"] = False
                        self._store_task["message"] = message
                        self._store_task["result"] = {"index": state_now}
            except Exception as exc:  # noqa: BLE001
                launcher._append_log(self.config, f"商城: 重建索引失败（{exc}）")
                with self._store_lock:
                    if self._store_task:
                        self._store_task["running"] = False
                        self._store_task["message"] = f"索引刷新失败：{exc}"
        return self._store_start_task("index", worker)

    def mod_store_head_refresh(self, nsfw: str = "blur") -> dict[str, Any]:
        """**顶部增量刷新**：只拉最上面几页，把新 Mod 并进本地索引（打开/停留在商城页时调）。

        用户 2026-11-07：「刷新应该增量刷新，改成点开 mod 商城页就刷新最上面，
        停留 mod 商城页就继续刷新」。所以这里**不是**全量重建：
        * 打开商城页 → 拉第 1~2 页（100 条）约 1 秒，新 Mod 立刻能看见；
        * 停留期间前端每 60 秒再调一次 → 继续补"最上面"；
        * 全量重建仍由 `mod_store_prefetch` 按 TTL 在启动时做（十几页、十几秒）。

        `busy=True`：正有一次全量刷新在跑（索引锁被占），这次跳过即可 —— 前端不该报错。
        """
        mode = str(nsfw or "blur").lower()
        if mode not in ("show", "blur", "hide"):
            mode = "blur"
        try:
            result = modstore.head_refresh(
                self.config,
                log=lambda line: launcher._append_log(self.config, line))
        except modstore.StoreBadRequest as exc:
            launcher._append_log(self.config, f"商城: 顶部增量刷新失败（香蕉网拒绝）：{exc}")
            return {"ok": False, "added": 0, "message": f"香蕉网拒绝了这次请求：{exc}"}
        except modstore.StoreUnreachable as exc:
            launcher._append_log(self.config, f"商城: 顶部增量刷新失败（连不上香蕉网）：{exc}")
            return {"ok": False, "added": 0, "unreachable": True,
                    "message": "访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— "
                               "建议检查 VPN 或加速器后重试。"
                               + (f"（{exc}）" if str(exc) else "")}
        if not result.get("ok"):
            payload: dict[str, Any] = {"ok": False, "added": 0,
                                       "busy": bool(result.get("busy")),
                                       "need_full": bool(result.get("need_full"))}
            if payload["busy"]:
                payload["message"] = "索引正在全量刷新，稍后自动继续"
                launcher._append_log(self.config, "商城: 顶部增量刷新跳过（正在全量刷新）")
            elif payload["need_full"]:
                payload["message"] = "还没有本地索引，先做一次全量索引"
                launcher._append_log(self.config, "商城: 顶部增量刷新跳过（还没有本地索引）")
            return payload
        items = result.get("items") or []
        state_now = modstore.index_state(result)
        # ⚠️ 2026-11-07：**成功也要留一行日志**。前端以前把失败/跳动静默吞掉，用户在界面上
        # 只看到"索引 N 小时前"（那是全量索引的 fetched_at），根本判断不出"顶部到底刷过没有"。
        launcher._append_log(
            self.config,
            f"商城: 顶部增量刷新 +{int(result.get('added') or 0)} 条"
            f"（索引 {state_now['items']} 个）")
        return {
            "ok": True,
            "added": int(result.get("added") or 0),
            "counts": modstore.category_counts(items, nsfw=mode),
            "index": state_now,
        }

    def mod_store_installed_list(self) -> list[dict[str, Any]]:
        """库里**从香蕉网下载来的** Mod 清单（含"本地这份是什么时候下的"）。

        判据只认 `mod.meta.json` 里的 `source == "gamebanana"` + 数字 `source_id`
        （下载入库时写进去的，见 `_write_source_sidecar`）。**手工放进库的、或没有来源记录的
        一律不参与** —— 宁可漏标"已安装"，也不要把用户自己整理的 Mod 说成"网上那个"。
        """
        rows: list[dict[str, Any]] = []
        for mod in self._mods():
            source = str(getattr(mod, "source", "") or "").strip().lower()
            folder = Path(str(getattr(mod, "path", "") or ""))
            info = fsutil.read_json(folder / moddl.DOWNLOAD_INFO_NAME)
            sid = str(getattr(mod, "source_id", "") or "").strip()
            if not sid.isdigit():
                # ⚠️ **老版本下载进来的 Mod 没有 `source_id`**（那个字段 2026-10-04 才写进
                # `mod.meta.json`）—— 但给人看的 `download-info.json` 里一直留着"页面"地址。
                # 从那儿解析出来（**纯读，绝不改用户文件**）。
                # 不这么做的话，商城卡片上的「已安装」对老库永远不会亮（2026-10-07 实测：
                # 工作区那份库 36 个 Mod，光看 meta 一个都匹配不上）。
                sid = str(moddl.gamebanana_id(str(info.get("页面") or "")) or "")
            if not sid.isdigit():
                continue          # 真没有来源信息的（手工放进库的）**不猜**
            if source and source != "gamebanana":
                continue          # 明确标了别的来源，就别改口说它是香蕉网下的
            installed_at = modstore.parse_download_time(info.get("下载时间"))
            if not installed_at:
                # 没有那份记录（老版下载的 / 用户删过）⇒ 退回目录时间，而不是当成 1970 年
                #（那会把库里每个 Mod 都判成"有更新"）。
                try:
                    installed_at = folder.stat().st_mtime
                except OSError:
                    installed_at = 0.0
            rows.append({
                "source_id": sid,
                "id": mod.id,
                "name": mod.name,
                "folder": str(folder),
                "installed_at": installed_at,
                "installed_version": str(info.get("版本") or ""),
                "source_page": str(getattr(mod, "source_page", "") or ""),
            })
        return rows

    def mod_store_installed_map(self) -> dict[str, Any]:
        """给商城卡片标注用：`{香蕉网 mod id(字符串): {...}}`。"""
        return {row["source_id"]: row for row in self.mod_store_installed_list()}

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
            local = installed.get(str(row.get("id") or ""))
            item = dict(row)
            item["installed"] = bool(local)
            item["installed_version"] = str((local or {}).get("installed_version") or "")
            item["installed_folder"] = str((local or {}).get("folder") or "")
            # "有更新"与批量扫描同一判据（远端更新时间晚于本地下载时间），
            # 只是这里逐条比、不发额外请求、也不写盘。
            item["update_available"] = bool(
                local and float(row.get("updated") or 0) > float((local or {}).get("installed_at") or 0))
            out.append(item)
        count = int(total or 0)
        payload = {
            "ok": True, "items": out, "total": count, "page": page, "per_page": per_page,
            "has_more": (page * per_page < count) if has_more is None else bool(has_more),
            "source": source, "indexed": bool(indexed), "installed_count": len(installed),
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

    @staticmethod
    def _format_age(seconds: Any) -> str:
        """把"多少秒以前"说成人话（索引状态的提示用）。"""
        try:
            value = max(0.0, float(seconds or 0))
        except (TypeError, ValueError):
            value = 0.0
        if value < 120:
            return "刚刚"
        if value < 3600:
            return f"{int(value // 60)} 分钟前"
        if value < 86400:
            return f"{int(value // 3600)} 小时前"
        return f"{int(value // 86400)} 天前"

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
        installed = self.mod_store_installed_map()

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
            return {"ok": False, "message": f"香蕉网拒绝了这次请求（参数问题）：{exc}"}
        except modstore.StoreUnreachable as exc:
            return {"ok": False, "unreachable": True,
                    "message": "访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— "
                               "建议检查 VPN 或加速器后重试。"
                               + (f"（{exc}）" if str(exc) else "")}
        rows = self._store_filter(raw["items"], sort=sort, nsfw=nsfw, query=query)
        page_size = raw.get("per_page") or modstore.SUBFEED_PER_PAGE
        return self._store_payload(rows, total=raw["total"], page=page, per_page=page_size,
                                   source=raw["source"], installed=installed, indexed=False)

    def mod_store_categories(self, force: bool = False) -> dict[str, Any]:
        """分类树（根分类 + 角色名单）—— 商城的两个筛选下拉。"""
        try:
            data = modstore.load_categories(
                self.config, force=bool(force),
                log=lambda line: launcher._append_log(self.config, line))
        except modstore.StoreBadRequest as exc:
            return {"ok": False, "message": f"香蕉网拒绝了这次请求：{exc}"}
        except modstore.StoreUnreachable:
            return {"ok": False, "unreachable": True,
                    "message": "访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— "
                               "建议检查 VPN 或加速器后重试。"}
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
            return {"ok": False, "message": f"香蕉网拒绝了这次请求：{exc}"}
        except (modstore.StoreUnreachable, ValueError):
            return {"ok": False, "unreachable": True,
                    "message": "访问不上香蕉网（超时 / DNS / 证书 / 地区限制）—— "
                               "建议检查 VPN 或加速器后重试。"}
        local = self.mod_store_installed_map().get(str(int(mod_id)))
        data["installed"] = bool(local)
        data["installed_version"] = str((local or {}).get("installed_version") or "")
        data["installed_folder"] = str((local or {}).get("folder") or "")
        data["update_available"] = bool(
            local and float(data.get("updated") or 0) > float((local or {}).get("installed_at") or 0))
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
        """「角色墙」布局的数据（用户 2026-10-07：「第一页展示所有角色（包括头像），点进去是他自己的 mod」）。

        返回**全部角色**（不只是有 Mod 的那些 —— 他要的就是"所有角色"），每个角色带中文名、
        代号、头像、Mod 数与该角色的 Mod 简要清单；认不出角色的 Mod 单独归到 `other`。

        ⚠️ **认不出就不硬塞**（照 JASM 的做法：它认不出时进 `Others`，而不是猜测）——
        以前我们只要"匹配上就算"，很容易把别人的皮肤算到某个角色头上、
        于是同角色互斥逻辑跟着误判。归 `other` 是诚实的做法，界面上也能看见。

        头像：官网直链（由 `character_sync` 抓，**不随包分发**）。这里只负责
        "把缺的丢后台下 + 返回本地文件名"，前端按 `pending` 轮询 ⇒ 头像逐张出现。
        """
        from ... import character_avatars, character_sync

        table = character_sync.load_local(self.config)
        avatars = character_sync.avatar_map(self.config)

        by_character: dict[str, list[dict[str, Any]]] = {}
        other: list[dict[str, Any]] = []
        for mod in self._mods():
            payload = mod.to_dict(include_actions=False)
            # ⚠️ **只统计"会出现在 Mod 列表里"的那些**（2026-10-07 用户实测：
            #    「其他显示有 6 个，但是我点进去一个都没有」）—— 因为 Mod 列表会跳过
            #    依赖 / 工具 / 辅助与 `_deps` 分组，而"其他"里当时恰好全是这些
            #    （RabbitFX、HideUID、湿润效果修复…）⇒ 数字与内容对不上。
            #    **两边必须用同一套可见性规则**（这里与 `ModLibraryPage.groups` 的跳过条件一致）。
            kind = str(payload.get("kind") or "")
            group = str(payload.get("conflict_group") or payload.get("group") or "")
            if group == "_deps" or kind in ("dependency", "tool", "assist"):
                continue
            item = {"id": mod.id, "name": mod.name}
            # ⚠️ 角色字段叫 **`char_guess`**（不是 `character`）—— 实测打出来才确认的；
            #    另外它带 `char_confidence`：置信度低的**不该硬算给某个角色**（照 JASM 的
            #    "认不出就进 Others"），否则同角色互斥会被误判成冲突。
            owner = str(payload.get("char_guess") or "").strip()
            confidence = payload.get("char_confidence")
            try:
                weak = confidence is not None and float(confidence) < 0.5
            except (TypeError, ValueError):
                weak = False
            if owner and not weak:
                by_character.setdefault(owner, []).append(item)
            else:
                other.append(item)

        rows: list[dict[str, Any]] = []
        urls: list[str] = []
        for entry in table.get("characters") or []:
            if not isinstance(entry, dict):
                continue
            name = str(entry.get("name") or "").strip()
            if not name:
                continue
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

        # 头像**不随包、也不在进页面时自动下载**（2026-11-28 用户：「不应该每次启动都连接」）：
        # 这里只回"本地已经有哪几张"与"还缺几张"，缺的由角色墙顶部那个按钮触发一次
        # **显式下载任务**（下载中心里可见、带进度、可看着它逐张下完）。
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
            "pending": [],          # 保留字段：前端据此轮询；现在下载是显式任务，不再自动补
        }

    def character_avatar_status(self) -> dict[str, Any]:
        """角色立绘下没下全（角色墙顶部那句提示用）。**只读本机，不联网。**"""
        from ... import character_avatars

        try:
            missing = len(character_avatars.missing_avatars(self.config))
        except Exception as exc:  # noqa: BLE001 —— 角色表坏了不该让角色墙打不开
            return {"ok": False, "message": f"读角色表失败：{exc}", "missing": 0, "running": False}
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
                return {"ok": True, "started": False, "message": "角色立绘正在下载中"}
            missing = character_avatars.missing_avatars(self.config)
            if not missing:
                return {"ok": True, "started": False, "message": "角色立绘已经全了"}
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
            try:
                result = character_avatars.download_avatars(
                    self.config, missing, progress=progress,
                    log=lambda line: launcher._append_log(self.config, line))
                failed = len(result.get("failed") or [])
                done = int(result.get("done") or 0)
                message = f"完成 {done} 张" + (f"，{failed} 张失败（可再点一次重试）" if failed else "")
            except Exception as exc:  # noqa: BLE001 —— 失败要如实回写，不让进度条永远转
                message = f"下载失败：{exc}"
            finally:
                launcher._append_log(self.config, f"角色立绘: {message}")
                with self._avatar_lock:
                    if self._avatar_task is not None:
                        self._avatar_task["running"] = False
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
            return {"ok": False, "message": f"官网角色表刷新失败：{exc}"}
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
            return {"ok": False, "message": "没有图片地址"}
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
                return {"ok": False, "message": f"图片下载失败：{exc}"}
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
            return {"ok": False, "message": "图片过大"}
        return {"ok": True,
                "data_uri": "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")}

    def mod_store_check_updates(self) -> dict[str, Any]:
        """**批量扫描**：库里从香蕉网来的 Mod，哪些有新版（后台跑 + 进度）。

        用户 2026-10-07：「mod 批量扫描、一键更新」。

        ⚠️ 刻意**不逐个查详情**：`Mod/Index` 的记录自带 `_tsDateUpdated`，707 条一次索引就够；
        逐个查详情 = 707 个请求（按 0.2s 节流约 2.5 分钟），那既慢又最容易招来限流。
        """
        def worker() -> None:
            try:
                def progress(message: str) -> None:
                    with self._store_lock:
                        if self._store_task:
                            self._store_task["message"] = message

                index = modstore.ensure_index(
                    self.config, progress=progress,
                    log=lambda line: launcher._append_log(self.config, line))
                installed = self.mod_store_installed_list()
                verdict = modstore.compare_updates(installed, index.get("items") or [])
                payload = {**verdict,
                           "checked_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                           "index_size": len(index.get("items") or [])}
                try:
                    fsutil.write_json(modstore.scan_path(self.config), payload)
                except OSError as exc:
                    launcher._append_log(self.config, f"商城: 扫描结果写入失败（{exc}）")
                launcher._append_log(
                    self.config,
                    f"商城: 批量扫描完成 —— 检查 {verdict['scanned']} 个，"
                    f"有更新 {len(verdict['updates'])} 个，远端已找不到 {len(verdict['missing'])} 个")
                with self._store_lock:
                    if self._store_task:
                        self._store_task["running"] = False
                        self._store_task["result"] = payload
                        self._store_task["message"] = (
                            f"扫描完成：{len(verdict['updates'])} 个有更新，"
                            f"{len(verdict['missing'])} 个远端已找不到")
            except Exception as exc:  # noqa: BLE001
                launcher._append_log(self.config, f"商城: 批量扫描失败（{exc}）")
                with self._store_lock:
                    if self._store_task:
                        self._store_task["running"] = False
                        self._store_task["message"] = f"扫描失败：{exc}"
        return self._store_start_task("scan", worker)

    def mod_store_update_all(self, ids: Any = None) -> dict[str, Any]:
        """**一键更新**：把有更新的（或指定的一批）排进下载队列。

        故意不自己写下载：只是构造香蕉网页面地址交给 `start_mod_download` ——
        于是"按最新更新记录决定下哪些文件""同源旧版移出""解压入库""角色识别"
        全部复用既有链路（那条链路的每一步都有测试钉着）。
        """
        wanted: list[int] = []
        for value in (ids or []):
            try:
                wanted.append(int(value))
            except (TypeError, ValueError):
                continue
        if not wanted:
            saved = fsutil.read_json(modstore.scan_path(self.config))
            wanted = []
            for row in (saved.get("updates") or []):
                try:
                    wanted.append(int(row.get("source_id") or 0))
                except (TypeError, ValueError):
                    continue
            if not wanted:
                return {"ok": False, "message": "还没有可用的扫描结果 —— 先点「扫描更新」"}
        wanted = [mod_id for mod_id in wanted if mod_id > 0]
        if not wanted:
            return {"ok": False, "message": "没有要更新的东西"}
        urls = [f"https://gamebanana.com/mods/{mod_id}" for mod_id in wanted]
        result = self.start_mod_download(urls)
        if not result.get("ok"):
            return result
        launcher._append_log(self.config, f"商城: 一键更新排入 {result.get('added', 0)} 个任务")
        return {**result, "requested": len(urls)}
