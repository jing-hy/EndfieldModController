# SPDX-License-Identifier: AGPL-3.0-only
"""商城的**用例层**行为：翻页重试、残缺合并、TTL 两档、分类缓存回退、详情回退、图片后台。

这些判据共同说明一件事：**顺序与判断现在住在用例层**（`usecases/store/`），
注入一组假端口就能测，不必真联网、不必真落盘、也不必 monkeypatch 门面
（`CONTRIBUTING.md` §二「测试规范」第 5 条）。

对应的真实报障（都有据可查，别把判据改回去）：
* 2026-11-07「前一小时还在的 mod 现在消失了」⇒ 单页失败要重试、残缺要与旧缓存按 id 合并；
* 2026-11-07「分类数字和右上角不符」⇒ 数字与列表同源（那条在 tests/store/test_modstore_counts.py）；
* 2026-11-08「详情页下载键都是灰的」⇒ 详情按 `_aFiles` 重判 `has_files`（同上）；
* 2026-10-07「拉到下面也慢」⇒ 图片后台下、下好一张显一张，同一张不重复起任务。
"""
from __future__ import annotations

import time
from types import SimpleNamespace

import pytest

from endfieldmodcontroller import modstore
from endfieldmodcontroller.usecases.store import catalog as uc_catalog
from endfieldmodcontroller.usecases.store import categories as uc_categories
from endfieldmodcontroller.usecases.store import detail as uc_detail
from endfieldmodcontroller.usecases.store import images as uc_images
from endfieldmodcontroller.usecases.store import index as uc_index
from support.fakes import fake_store_ports


def _config(tmp_path):
    return SimpleNamespace(runtime_path=tmp_path)


def _files(state: dict):
    """一组"落到内存里"的假文件端口（读不到当空、写进去下次读得到）。"""
    return {
        "read_json": lambda path: state.get(str(path), {}),
        "write_json": lambda path, payload: state.__setitem__(str(path), payload),
    }


def _row(mod_id: int) -> dict:
    return {"_idRow": mod_id, "_sName": "m%d" % mod_id, "_tsDateUpdated": 1,
            "_aRootCategory": {"_sName": "Skins"}, "_aSubCategory": {"_sName": "Last Rite"}}


# ── 索引：重试 / 残缺 / TTL ─────────────────────────────────────────────────
def test_build_index_retries_a_broken_page_and_reports_it(monkeypatch):
    """单页失败先重试；一直失败就记下来继续下一页，并如实标 complete=False。"""
    seen: list[int] = []

    def get(path, params, *, timeout=modstore.REQUEST_TIMEOUT, cancel=None):
        page = int(params["_nPage"])
        seen.append(page)
        if page == 2:
            raise modstore.StoreUnreachable("这一页超时")
        rows = [_row(page)] if page in (1, 3) else []
        return {"_aMetadata": {"_nRecordCount": 3}, "_aRecords": rows}

    ports = fake_store_ports(http={"get": get})
    monkeypatch.setattr(time, "sleep", lambda *_: None)      # 重试退避别真等
    result = uc_index.build_index(ports)

    assert result["failed_pages"] == [2]
    assert [item["id"] for item in result["items"]] == [1, 3], "一页坏了不该丢掉别的页"
    assert result["complete"] is False, "残缺必须如实标记，界面据此说'不完整'"
    assert seen.count(2) == modstore.INDEX_PAGE_ATTEMPTS


def test_incomplete_refresh_merges_the_cached_items(tmp_path, monkeypatch):
    """这次只拿到一部分时，用旧缓存把缺的条目补回来（不许让 Mod 凭空消失）。"""
    config = _config(tmp_path)
    path = str(uc_index.index_path(config))
    state = {path: {"schema": modstore.STORE_SCHEMA, "items": [{"id": 1}, {"id": 2}],
                    "total": 5, "complete": True, "fetched_at": 0.0}}
    ports = fake_store_ports(files=_files(state))
    monkeypatch.setattr(uc_index, "build_index", lambda ports, **kwargs: {
        "items": [{"id": 3}], "total": 5, "failed_pages": [2], "complete": False,
        "fetched_at": 10.0})

    data = uc_index.ensure_index(ports, config, force=True)

    assert [item["id"] for item in data["items"]] == [3, 1, 2]
    assert data["reused"] == 2 and data["complete"] is False
    assert [item["id"] for item in state[path]["items"]] == [3, 1, 2], "残缺结果必须落盘"


def test_complete_refresh_drops_items_removed_from_the_site(tmp_path, monkeypatch):
    """完整刷新时不合并 —— 站点上真下架的条目该跟着消失。"""
    config = _config(tmp_path)
    path = str(uc_index.index_path(config))
    state = {path: {"schema": modstore.STORE_SCHEMA, "items": [{"id": 1}, {"id": 2}],
                    "total": 2, "complete": True, "fetched_at": 0.0}}
    ports = fake_store_ports(files=_files(state))
    monkeypatch.setattr(uc_index, "build_index", lambda ports, **kwargs: {
        "items": [{"id": 2}, {"id": 3}], "total": 2, "failed_pages": [], "complete": True,
        "fetched_at": 10.0})

    data = uc_index.ensure_index(ports, config, force=True)

    assert [item["id"] for item in data["items"]] == [2, 3]
    assert data["reused"] == 0


def test_incomplete_index_is_retried_before_the_normal_ttl(tmp_path, monkeypatch):
    """完整索引按一天算；残缺索引十分钟后就该再试（别让用户整天看着缺的那批）。"""
    config = _config(tmp_path)
    path = str(uc_index.index_path(config))
    stale = time.time() - (modstore.INDEX_INCOMPLETE_RETRY_SECONDS + 60)
    state: dict = {}
    ports = fake_store_ports(files=_files(state))
    calls: list[int] = []

    def fake_build(ports, **kwargs):
        calls.append(1)
        return {"items": [{"id": 1}], "total": 1, "failed_pages": [], "complete": True,
                "fetched_at": time.time()}

    monkeypatch.setattr(uc_index, "build_index", fake_build)

    state[path] = {"schema": modstore.STORE_SCHEMA, "items": [{"id": 1}], "total": 1,
                   "complete": False, "fetched_at": stale}
    uc_index.ensure_index(ports, config)
    assert len(calls) == 1, "残缺 + 11 分钟前 ⇒ 应当重建"

    state[path] = {"schema": modstore.STORE_SCHEMA, "items": [{"id": 1}], "total": 1,
                   "complete": True, "fetched_at": stale}
    uc_index.ensure_index(ports, config)
    assert len(calls) == 1, "完整 + 11 分钟前 ⇒ 仍在 TTL 内，不该重拉十几页"


# ── 分类树：缓存与回退 ───────────────────────────────────────────────────────
def test_categories_are_served_from_cache_without_network(tmp_path):
    config = _config(tmp_path)
    cached = {"schema": modstore.STORE_SCHEMA, "roots": [{"id": 1, "name": "Skins"}],
              "characters": [], "fetched_at": time.time()}
    ports = fake_store_ports(files=_files({str(uc_categories.categories_path(config)): cached}))

    data = uc_categories.load_categories(ports, config)

    assert data["roots"][0]["name"] == "Skins"
    assert ("http", "get") not in ports.calls, "缓存新鲜时不该发请求"


def test_categories_fall_back_to_the_last_cache_when_unreachable(tmp_path):
    """断网/被墙不该让商城的筛选器整个消失（与 `alerts.load_document` 同一惯例）。"""
    config = _config(tmp_path)
    cached = {"schema": modstore.STORE_SCHEMA, "roots": [{"id": 1, "name": "Skins"}],
              "characters": [], "fetched_at": 0.0}
    ports = fake_store_ports(
        files=_files({str(uc_categories.categories_path(config)): cached}),
        http={"get": lambda path, params, **kw: (_ for _ in ()).throw(
            modstore.StoreUnreachable("断网"))})
    lines: list[str] = []

    data = uc_categories.load_categories(ports, config, force=True, log=lines.append)

    assert data["roots"][0]["name"] == "Skins"
    assert lines and "先用上次缓存" in lines[0]


def test_categories_with_an_old_schema_are_not_trusted(tmp_path):
    """旧 schema 的缓存不许糊弄过去 —— 宁可如实报错（用错字段渲染整页才是大事）。"""
    config = _config(tmp_path)
    cached = {"roots": [{"id": 1, "name": "Skins"}], "characters": [], "fetched_at": 0.0}
    ports = fake_store_ports(
        files=_files({str(uc_categories.categories_path(config)): cached}),
        http={"get": lambda path, params, **kw: (_ for _ in ()).throw(
            modstore.StoreUnreachable("断网"))})

    with pytest.raises(modstore.StoreUnreachable):
        uc_categories.load_categories(ports, config, force=True)


# ── 详情：字段白名单漂移要回退 ───────────────────────────────────────────────
def test_detail_falls_back_to_the_profile_page_on_a_bad_whitelist():
    calls: list[str] = []

    def get(path, params, *, timeout=modstore.REQUEST_TIMEOUT, cancel=None):
        calls.append(path)
        if "ProfilePage" not in path:
            raise modstore.StoreBadRequest("INPUT_ERRORS")
        return {"_idRow": 7, "_sName": "Demo", "_aFiles": [
            {"_sFile": "old.zip", "_sDownloadUrl": "https://gamebanana.com/dl/1",
             "_tsDateAdded": 100},
            {"_sFile": "new.zip", "_sDownloadUrl": "https://gamebanana.com/dl/2",
             "_tsDateAdded": 900}],
            "_aPreviewMedia": {"_aImages": [
                {"_sBaseUrl": "https://i/x", "_sFile": "a.jpg", "_sFile530": "530_a.jpg",
                 "_sFile100": "100_a.jpg"}]}}

    ports = fake_store_ports(http={"get": get})
    item = uc_detail.detail(ports, 7)

    assert [call.split("?")[0].rsplit("/", 1)[-1] for call in calls] == ["7", "ProfilePage"]
    assert item["has_files"] is True, "详情不回 _bHasFiles 时要按 _aFiles 重判（否则下载键永远灰）"
    assert [row["name"] for row in item["files"]] == ["new.zip", "old.zip"]
    assert item["latest_file"]["name"] == "new.zip"
    assert item["images"][0]["preview"].endswith("530_a.jpg"), "详情预览不许用 100px 档"


# ── 图片：后台下、逐张出现、同一张不重复起任务 ──────────────────────────────
def test_prepare_images_returns_cached_and_spawns_one_background_job(tmp_path):
    config = _config(tmp_path)
    spawned: list[str] = []
    fetched: list[list[str]] = []

    def fetch_many(config, urls, *, timeout, workers, log):
        fetched.append(list(urls))
        return [True] * len(urls)

    ports = fake_store_ports(
        images={"base_url": lambda config: "http://127.0.0.1:9",
                "cached": lambda config, url: url.endswith("a.jpg"),
                "cache_name": lambda config, url: "hashed.jpg",
                "fetch_many": fetch_many},
        tasks={"spawn": lambda name, work: spawned.append(name)})
    uc_images._INFLIGHT.clear()
    try:
        first = uc_images.prepare_images(ports, config, ["u/a.jpg", "u/b.jpg"], background=True)
        again = uc_images.prepare_images(ports, config, ["u/b.jpg"], background=True)
    finally:
        uc_images._INFLIGHT.clear()

    assert first["files"] == {"u/a.jpg": "hashed.jpg"}
    assert first["pending"] == ["u/b.jpg"], "缺的丢后台，别等整批下完"
    assert again["pending"] == ["u/b.jpg"]
    assert spawned == ["mc-store-images"], "同一批在飞时不许再起第二个后台任务"
    assert fetched == [], "后台模式不该在调用线程里同步下载"


# ── 搜索：空词就地拒绝 ───────────────────────────────────────────────────────
def test_search_rejects_an_empty_query_without_a_request():
    ports = fake_store_ports()
    with pytest.raises(modstore.StoreBadRequest):
        uc_catalog.search(ports, "   ")
    assert ("http", "get") not in ports.calls, "空 `_sSearchString` 会 400 —— 别把无效请求发出去"
