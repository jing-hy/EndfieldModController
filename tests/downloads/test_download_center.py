# SPDX-License-Identifier: AGPL-3.0-only
"""下载中心：任务归一化、追加队列、旧接口兼容。

用户 2026-10-07 原话：「把下载从依赖里面抽出来，之前是所有下载跳转依赖的现在都跳转下载，
依赖也跳转下载，**下载可以后台进行，可以追加任务**，看商城不用下一个就跳转一次，
但是要有动态」。

这一组钉三件事：
① `downloads` 的归一化（Mod 队列 / 依赖任务读成同一形状，汇总口径一致）；
② **旧接口不破** —— `mod_download_progress` / `pause_mod_downloads` 那套前端与既有测试都在用，
   改造下载中心时它们必须一字不改地继续工作；
③ 控制接口对"不支持的任务类型"**如实拒绝**（不给点了没反应的假按钮）。
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

import pytest

from endfieldmodcontroller import downloads


@pytest.fixture
def api(tmp_path):
    from endfieldmodcontroller import core
    from endfieldmodcontroller.api import EndfieldModControllerApi
    from endfieldmodcontroller.config import AppConfig

    library = tmp_path / "library"
    runtime = tmp_path / "runtime"
    staging = tmp_path / "staging"
    for path in (library, runtime, staging):
        path.mkdir(parents=True, exist_ok=True)
    config_path = tmp_path / "config.json"
    AppConfig(
        library_dir=str(library),
        runtime_dir=str(runtime),
        staging_mods_dir=str(staging),
        dependency_manifest=str(Path(core.__file__).parents[1] / "dependencies.json"),
    ).save(config_path)
    patcher = mock.patch.object(EndfieldModControllerApi, "game_running",
                                return_value={"running": False})
    patcher.start()
    instance = EndfieldModControllerApi(config_path)
    yield instance
    patcher.stop()


# ── 归一化 ───────────────────────────────────────────────────────────────────
def test_active_statuses_are_the_only_definition():
    """「还在跑」的状态集合**只有这一份**（以前 api 里硬编码了两遍，漏一处就出 bug）。"""
    assert downloads.ACTIVE_STATUSES == ("等待中", "读取香蕉网信息", "下载中", "解压中")
    for status in downloads.ACTIVE_STATUSES:
        assert downloads.is_active({"status": status}) is True
    for status in ("已入库", "需手动解压", "失败", "已暂停", "已终止", ""):
        assert downloads.is_active({"status": status}) is False


def test_mod_task_normalises_items_and_totals():
    mod_dl = {
        "items": [
            {"url": "u1", "name": "a.zip", "status": "已入库", "size": 100, "received": 100,
             "percent": 100, "speed_bps": 0, "cover_data": "data:image/jpeg;base64,AAA"},
            {"url": "u2", "name": "b.zip", "status": "下载中", "size": 300, "received": 150,
             "percent": 50, "speed_bps": 2048, "last_tick": 1.0},
        ],
        "done": False, "started_at": "2026-10-07 13:00:00", "dir": "D:\\x\\downloads",
        "pause": False, "cancel": False,
    }
    task = downloads.normalize_mod_task(mod_dl, downloads_dir="D:\\fallback")
    assert task["kind"] == downloads.KIND_MODS and task["running"] is True
    assert task["done_bytes"] == 250 and task["total_bytes"] == 400
    assert task["percent"] == 62.5
    assert task["speed_bps"] == 2048
    assert task["controls"] == ["pause", "resume", "cancel", "clear"]
    # `cover_data` 必须透出来：封面文件在收尾时会被删，不带它卡片就是空白
    assert task["items"][0]["cover_data"].startswith("data:image/jpeg")
    # 内部字段不该漏给前端
    assert "last_tick" not in task["items"][1]


def test_finished_mod_task_reads_as_complete():
    task = downloads.normalize_mod_task({"items": [{"url": "u", "status": "已入库", "size": 10,
                                          "received": 10}], "done": True})
    assert task["running"] is False and task["done"] is True
    assert task["percent"] == 100.0 and task["status"] == "已完成"


def test_empty_queue_is_idle_not_broken():
    task = downloads.normalize_mod_task({"items": [], "done": True})
    assert task["status"] == "空闲" and task["percent"] == 0.0


def test_dep_task_is_none_when_there_is_no_such_task():
    assert downloads.normalize_dep_task(None) is None
    assert downloads.normalize_dep_task({}) is None


def test_dep_task_shape_and_controls():
    task = downloads.normalize_dep_task({
        "running": True, "percent": 40.0, "byte_percent": 37.5, "computed_bytes": 1024,
        "expected_bytes": 4096, "speed_bps": 512.0, "message": "XXMI: 下载中",
        "log": ["a", "b"], "results": [{"ok": True}],
    })
    assert task["kind"] == downloads.KIND_DEPS and task["running"] is True
    assert task["byte_percent"] == 37.5 and task["done_bytes"] == 1024
    assert task["message"] == "XXMI: 下载中" and task["log"] == ["a", "b"]
    # 依赖任务目前**没有**暂停/终止 —— 如实不提供，而不是给个点了没反应的按钮
    assert task["controls"] == []


def test_snapshot_summarises_active_and_speed():
    payload = downloads.snapshot(
        mod_dl={"items": [{"url": "u", "status": "下载中", "size": 10, "received": 5,
                           "speed_bps": 100.0}], "done": False},
        dep_task={"running": True, "percent": 10.0, "speed_bps": 20.0, "log": ["x"]},
    )
    assert payload["active"] == 2
    assert payload["speed_bps"] == 120.0
    assert [task["kind"] for task in payload["tasks"]] == [downloads.KIND_MODS, downloads.KIND_DEPS]


def test_total_speed_only_counts_items_that_are_downloading():
    """★ 总速度只算「下载中」的项（2026-12-12 用户：「总速度与单个 mod 速度和不一致」）。

    进度回调只在下载时来；离开「下载中」之后任务项上的 speed_bps 会停在最后一次的值上
    （解压中 / 已入库 / 已暂停 / 已终止 / 失败都是），整队列求和就会比单项之和大。
    """
    payload = downloads.normalize_mod_task({"done": False, "items": [
        {"status": "下载中", "speed_bps": 100.0, "size": 10, "received": 1},
        {"status": "已入库", "speed_bps": 900.0, "size": 10, "received": 10},
        {"status": "解压中", "speed_bps": 888.0, "size": 10, "received": 10},
        {"status": "已暂停", "speed_bps": 777.0, "size": 10, "received": 5},
        {"status": "失败", "speed_bps": 666.0, "size": 10, "received": 2},
    ]})
    assert payload["speed_bps"] == 100.0


def test_progress_totals_uses_the_same_speed_rule():
    """同一口径也管 `mod_download_progress` 那条老契约（依赖页 / 简版进度读它）。"""
    from endfieldmodcontroller.usecases.session import tasks as uc_tasks

    totals = uc_tasks.progress_totals([
        {"status": "下载中", "speed_bps": 100.0, "received": 1, "size": 10},
        {"status": "已入库", "speed_bps": 900.0, "received": 10, "size": 10},
    ])
    assert totals["speed_bps"] == 100.0


def test_snapshot_hides_an_idle_dep_task():
    payload = downloads.snapshot(mod_dl={"items": [], "done": True}, dep_task=None)
    assert [task["kind"] for task in payload["tasks"]] == [downloads.KIND_MODS]


# ── api 层：旧接口必须原样活着 ───────────────────────────────────────────────
def test_legacy_mod_download_progress_shape_is_unchanged(api):
    """★ `mod_download_progress` 的返回结构是老契约（依赖页 / UpdateBadge / 既有测试都读它）。

    改下载中心时最容易"顺手把它换成新形状" —— 那会让依赖页的进度条与速度卡片直接空掉。
    """
    state = api.mod_download_progress()
    for key in ("ok", "items", "done", "counts", "dir", "started_at", "done_bytes",
                "total_bytes", "speed_bps", "policy", "threads", "accelerating", "last_report"):
        assert key in state, key
    assert state["counts"]["total"] == 0


def test_downloads_snapshot_and_active_count_agree(api):
    with api._mod_dl_lock:
        api._mod_dl = {
            "done": False, "cancel": False, "pause": False, "started_at": "t", "dir": "d",
            "items": [
                {"url": "u1", "status": "下载中", "size": 100, "received": 10, "speed_bps": 5.0},
                {"url": "u2", "status": "已入库", "size": 100, "received": 100},
            ],
        }
    payload = api.downloads_snapshot()
    assert payload["active"] == 1
    assert len(payload["tasks"][0]["items"]) == 2
    assert api.downloads_active_count()["active"] == 1
    assert api.downloads_active_count()["speed_bps"] == 5.0


def test_downloads_controls_route_to_the_mod_queue(api):
    assert api.downloads_pause(downloads.KIND_MODS)["ok"] is True
    with api._mod_dl_lock:
        assert api._mod_dl.get("pause") is True and api._mod_dl.get("cancel") is False
    assert api.downloads_resume(downloads.KIND_MODS)["ok"] is True
    with api._mod_dl_lock:
        assert api._mod_dl.get("pause") is False
    assert api.downloads_cancel(downloads.KIND_MODS)["ok"] is True
    with api._mod_dl_lock:
        assert api._mod_dl.get("cancel") is True


def test_downloads_controls_refuse_unsupported_kinds(api):
    """依赖任务不支持暂停/终止 ⇒ **如实拒绝**（前端据此不显示按钮）。"""
    for method in (api.downloads_pause, api.downloads_resume, api.downloads_cancel,
                   api.downloads_clear):
        result = method(downloads.KIND_DEPS)
        assert result["ok"] is False
        assert "不支持" in result["message"] or "只能" in result["message"]


def test_clear_refuses_while_items_are_active(api):
    with api._mod_dl_lock:
        api._mod_dl = {"done": False, "items": [{"url": "u", "status": "下载中"}],
                       "cancel": False, "pause": False}
    result = api.downloads_clear(downloads.KIND_MODS)
    assert result["ok"] is False and "在跑" in result["message"]


# ── 商城卡片上的「已安装」判据（谁能标、谁绝不能标）─────────────────────────
def _make_mod(library, name: str, *, download_info: dict | None = None) -> None:
    folder = library / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "skin.ini").write_text("[TextureOverride]\nhash = 1234\n", encoding="utf-8")
    if download_info is not None:
        (folder / "download-info.json").write_text(
            json.dumps(download_info, ensure_ascii=False), encoding="utf-8")


def test_installed_mod_is_detected_from_the_old_download_info(api):
    """★ 老版本下载进来的 Mod **没有 `source_id`**（那个字段 2026-10-04 才写进
    `mod.meta.json`），但给人看的 `download-info.json` 里一直留着"页面"地址。

    商城卡片上的「已安装」靠它兜底 —— 否则老库永远标不出来（2026-10-07 实测踩到：
    先只认 meta，工作区那份库一个都匹配不上）。
    """
    _make_mod(api.config.library_path, "downloaded-mod", download_info={
        "下载时间": "2026-10-07 12:00:00",
        "页面": "https://gamebanana.com/mods/721442",
        "标题": "某个皮肤",
    })
    api._invalidate_mods()
    rows = api.mod_store_installed_list()
    assert [row["source_id"] for row in rows] == ["721442"]
    assert rows[0]["installed_at"] > 0            # 时间从「下载时间」解析出来
    assert api.mod_store_installed_map()["721442"]["id"]


def test_installed_flag_follows_the_library_not_the_download_history(api):
    """★ 2026-12-12 改口径（用户：「商城中显示已下载似乎不是依靠现有库中 mod 搜索而是
    依靠曾经下载搜索，这个要改成依靠库中现有搜索」）。

    旧口径只收带下载来源记录的（source_id / download-info 的页面）—— 等于按"我曾经下载过"
    打标，用户手动整理过、改过名、早期版本下进来的那批永远标不出来。现在库里每一份都进名单：
    有来源 id 就按 id（最准），没有就按名字兜底。
    """
    _make_mod(api.config.library_path, "manual-mod")
    _make_mod(api.config.library_path, "manual-mod-2", download_info={
        "下载时间": "2026-10-07 12:00:00",
        "来源网址": "https://example.com/somewhere.zip",     # 不是香蕉网 ⇒ 没有 id 可认
    })
    api._invalidate_mods()
    rows = api.mod_store_installed_list()
    assert {row["name"] for row in rows} == {"manual-mod", "manual-mod-2"}
    # 没有香蕉网编号的那份不许凭空编一个 id 出来（update_available 全靠它）
    assert all(row["source_id"] == "" for row in rows)
    payload = api._store_payload(
        [{"id": 1, "name": "Manual-Mod"}, {"id": 2, "name": "totally-different"}],
        total=2, page=1, per_page=24, source="index",
        installed=api._installed_maps(), indexed=True)
    assert payload["items"][0]["installed"] is True      # 名字对上（大小写/连字符不算）
    assert payload["items"][0]["installed_folder"].endswith("manual-mod")
    assert payload["items"][1]["installed"] is False     # 库里没有它


def test_installed_flag_ignores_unscanned_bem_only_folder(api):
    """没有 .ini / ShaderFixes 的目录（如纯 .bem 包）不会进库列表，商城也不应标为已下载。"""
    import json

    bem_dir = api.config.library_path / "-__0130c"
    bem_dir.mkdir(parents=True, exist_ok=True)
    (bem_dir / "女管-基石.bem").write_bytes(b"BEM\x00")
    (bem_dir / "mod.meta.json").write_text(json.dumps({
        "name": "基石配色-管理员",
        "source": "gamebanana",
        "source_id": "745087",
    }, ensure_ascii=False), encoding="utf-8")
    (bem_dir / "download-info.json").write_text(json.dumps({
        "标题": "基石配色-管理员",
        "页面": "https://gamebanana.com/mods/745087",
    }, ensure_ascii=False), encoding="utf-8")
    api._invalidate_mods()
    assert api.mod_store_installed_list() == []


def test_mod_task_terminal_statuses_and_flags():
    """暂停 / 终止 / 失败不得虚报 100%，且必须透传 warning / resumable，active_mod_items 只数活跃项。"""
    paused = downloads.normalize_mod_task({
        "items": [{"url": "u1", "status": "已暂停", "size": 100, "received": 40, "resumable": True, "warning": True}],
        "done": True, "pause": True,
    })
    assert paused["status"] == "已暂停" and paused["percent"] == 40.0
    assert paused["items"][0]["resumable"] is True and paused["items"][0]["warning"] is True

    failed = downloads.normalize_mod_task({
        "items": [{"url": "u1", "status": "失败", "size": 100, "received": 25}],
        "done": True,
    })
    assert failed["status"] == "失败" and failed["percent"] == 25.0

    snap = downloads.snapshot(mod_dl={
        "items": [
            {"url": "u1", "status": "已入库", "size": 100, "received": 100},
            {"url": "u2", "status": "下载中", "size": 100, "received": 10, "speed_bps": 50.0},
        ],
        "done": False,
    })
    assert snap["active_mod_items"] == 1

    avatar_partial = downloads.normalize_avatar_task({"running": False, "total": 4, "done": 3, "failed": 1})
    assert avatar_partial["status"] == "部分失败" and avatar_partial["percent"] == 75.0

    official_partial = downloads.normalize_official_task({
        "running": False,
        "items": [{"relative": "a.dll", "status": "已完成"}, {"relative": "b.dll", "status": "失败"}],
    })
    assert official_partial["status"] == "部分完成" and official_partial["percent"] == 50.0


def test_offline_downgrade_guard_keeps_newer_installed():
    """离线包版本低于已装版本时不得静默降级。"""
    from types import SimpleNamespace
    from endfieldmodcontroller.usecases.builtin import plan as uc_plan

    fake_ports = SimpleNamespace(
        offline=SimpleNamespace(resolve_offline=lambda cfg, key: ("local.zip", "2.4.6", "x.zip", "")),
    )
    assert uc_plan.is_offline_downgrade(fake_ports, None, "XXMI", "2.4.8", "2.4.6") is True
    assert uc_plan.is_offline_downgrade(fake_ports, None, "XXMI", "2.4.6", "2.4.8") is False
    assert uc_plan.is_offline_downgrade(fake_ports, None, "XXMI", "", "2.4.6") is False
