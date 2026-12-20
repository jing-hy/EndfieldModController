# SPDX-License-Identifier: AGPL-3.0-only
"""香蕉网 Mod 下载元信息预取（入队即查，不等轮到自己下载）。

从 `download.py` 拆出，保持单个 mixin 模块简洁清晰（≤ 700 行）。
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Callable

from ... import launcher, moddl
from ...usecases.session import tasks as uc_tasks


def fetch_gamebanana_item(
    owner: Any,
    item: dict[str, Any],
    banana_id: int,
    dest_dir: Path,
    *,
    cancelled: Callable[[], bool],
    background: bool = False,
) -> tuple[bool, list[dict[str, Any]], bool]:
    """拉取香蕉网元信息与封面并写回 `item`。返回 `(ok, aux_files, was_cancelled)`。"""
    from ... import fastnet as _fastnet

    try:
        if cancelled():
            return False, [], True
        with owner._mod_dl_lock:
            if not background or item.get("status") == "等待中":
                item["status"] = "读取香蕉网信息"
        profile = moddl.gamebanana_profile(banana_id, cancel=cancelled)
        if cancelled():
            return False, [], True
        picked, aux_files = moddl.split_mod_files(
            profile["files"], profile.get("required_ids"))
        if picked is None:
            with owner._mod_dl_lock:
                item["_prefetched"] = True
                item["_prefetch_error"] = "no_files"
                item["status"] = "失败"
                item["message"] = "这个页面里没有可下载的文件"
            return False, [], False
        cover_path = ""
        if profile.get("cover") and not cancelled():
            cover = moddl.download_cover(profile["cover"], dest_dir, cancel=cancelled)
            if cover is not None:
                cover_path = str(cover)
        if cancelled():
            return False, [], True
        with owner._mod_dl_lock:
            item.update(uc_tasks.gamebanana_fields(
                profile, picked=picked, aux_files=aux_files, mod_id=banana_id,
                current_name=str(item.get("name") or "")))
            item["_prefetched"] = True
            item["_prefetched_aux"] = list(aux_files or [])
            if cover_path:
                item["cover"] = cover_path
            if background and item.get("status") == "读取香蕉网信息":
                item["status"] = "等待中"
        return True, list(aux_files or []), False
    except _fastnet.Cancelled:
        return False, [], True
    except moddl.GameBananaUnreachable as exc:
        fields, line = uc_tasks.banana_unreachable(exc)
        with owner._mod_dl_lock:
            item["_prefetched"] = True
            item["_prefetch_error"] = "unreachable"
            item.update(fields)
        launcher._append_log(owner.config, line)
        return False, [], False
    except Exception as exc:  # noqa: BLE001
        if not background:
            raise
        launcher._append_log(owner.config, f"Mod 下载: 预取香蕉网信息失败（{exc}）")
        return False, [], False


def spawn_prefetch_gamebanana(owner: Any, items: list[dict[str, Any]], dest_dir: Path) -> None:
    """对刚加入队列的香蕉网链接立刻启动后台预取（标题/作者/文件直链/封面）。"""
    events = getattr(owner, "_mod_dl_prefetch_events", None)
    if events is None:
        events = {}
        owner._mod_dl_prefetch_events = events
    for item in items:
        banana_id = moddl.gamebanana_id(str(item.get("url") or ""))
        if banana_id is None:
            continue
        key = str(item.get("id") or item.get("url") or "")
        with owner._mod_dl_lock:
            if key in events:
                continue
            ev = threading.Event()
            events[key] = ev

        def _is_stopped() -> bool:
            with owner._mod_dl_lock:
                return uc_tasks.is_stopped(owner._mod_dl)

        def _run(it: dict[str, Any] = item, bid: int = banana_id, done_ev: threading.Event = ev) -> None:
            try:
                fetch_gamebanana_item(
                    owner, it, bid, dest_dir, background=True, cancelled=_is_stopped)
            finally:
                done_ev.set()

        threading.Thread(target=_run, daemon=True).start()


def ensure_saved_cover(owner: Any, item: dict[str, Any], dest: Path) -> bool:
    """把临时封面存进 Mod 目录；续传导致临时封面丢失时按香蕉网 page 补拉一次。"""
    import shutil

    cover_source = Path(item.get("cover") or "")
    if not cover_source.is_file():
        page_id = moddl.gamebanana_id(str(item.get("page") or item.get("origin_url") or ""))
        if page_id is not None:
            try:
                profile = moddl.gamebanana_profile(page_id)
                if profile.get("cover"):
                    fetched = moddl.download_cover(profile["cover"], dest)
                    if fetched is not None:
                        cover_source = Path(fetched)
                        item["cover"] = str(fetched)
            except Exception as exc:  # noqa: BLE001
                launcher._append_log(owner.config, f"Mod 下载: 补拉封面失败（已忽略）：{exc}")
    if not cover_source.is_file():
        return False
    try:
        suffix = cover_source.suffix.lower() or ".jpg"
        target_cover = dest / f"cover{suffix}"
        if cover_source.resolve() != target_cover.resolve():
            shutil.copyfile(cover_source, target_cover)
        item["cover_saved"] = True
        return True
    except OSError as exc:
        launcher._append_log(owner.config, f"Mod 下载: 封面没存进库（{exc}）")
        return False
