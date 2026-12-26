# SPDX-License-Identifier: AGPL-3.0-only
"""官方基线与「官方文件修复」的钉住测试（2026-12-04）。

覆盖四条实测踩出来的规则：
1. fetch_official 必须用 appcode 参数名（写成 app_code 会 404 app not patchExist），
   并把 file_path / game_files_md5 落进 official.json；
2. 本地大小与官方不符 ⇒ 计划里是"需要下载"；
3. **官方 CDN 上没有、本地却有** ⇒ 计划里是"需要移走"（实测：根目录 vulkan-1.dll）；
4. game_clean.audit 会把 CefView 下与官方大小一致的原版 dll 误判成 proxy ⇒
   计划必须按「官方路径 + 官方大小」交叉过滤掉（这正是 2026-12-04 那次误移原版的同类问题）。
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from endfieldmodcontroller import game_original
from endfieldmodcontroller.baseline import upstream as iface_upstream
from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.usecases.baseline import anchors as uc_anchors
from endfieldmodcontroller.usecases.baseline import paths as uc_paths


class _FakeResponse:
    def __init__(self, payload: bytes = b"", headers: dict | None = None, status: int = 200):
        self._payload = payload
        self.headers = headers or {}
        self.status = status

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            data, self._payload = self._payload, b""
            return data
        data, self._payload = self._payload[:size], self._payload[size:]
        return data

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        return False


class _FakeOpener:
    def __init__(self, handler):
        self._handler = handler
        self.seen: list[str] = []

    def open(self, url, timeout=None):
        self.seen.append(str(url))
        payload, headers = self._handler(str(url))
        return _FakeResponse(payload, headers)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    base = tmp_path / "data"
    game = tmp_path / "game"
    game.mkdir()
    (base / "game_original").mkdir(parents=True)

    # 2026-12-12（卡 #35 拆包）：路径与锚点的判据住进了用例层，**打桩要打在运行时
    # 真正取用的符号上**（门面只是 re-export 的同一个对象，打在门面上不会生效）。
    monkeypatch.setattr(uc_paths, "base_dir", lambda config: base)
    monkeypatch.setattr(uc_paths, "official_path",
                        lambda config: base / "game_original" / "official.json")
    monkeypatch.setattr(uc_paths, "files_dir",
                        lambda config: base / "game_original" / "files")
    monkeypatch.setattr(uc_paths, "game_dir", lambda *_a, **_k: game)
    monkeypatch.setattr(uc_anchors, "anchors",
                        lambda *_a, **_k: {"game_files": {"present": True, "md5": "local-md5"}})
    # 统一把净化扫描换成空结果：这些用例只测「官方核对」，不测 audit 本身
    monkeypatch.setattr("endfieldmodcontroller.game_clean.audit",
                        lambda config, log=None: {"ok": True, "findings": []})
    return AppConfig(), base, game


def test_fetch_official_writes_record(env, monkeypatch):
    config, base, _game = env
    payload = json.dumps({
        "version": "1.7.2",
        "client_version": "1.7.2",
        "pkg": {
            "game_files_md5": "accfe4e3b6af7344fc43b799fe2640bf",
            "file_path": "https://beyond.hycdn.cn/X/1.7/update/1/1/Windows/1.7.2/files",
            "total_size": "123",
        },
    }).encode()
    opener = _FakeOpener(lambda url: (payload, {}))
    # 打桩打在接口层原语上（门面的 _official_opener 只是同一个对象的 re-export）
    monkeypatch.setattr(iface_upstream, "_official_opener", lambda: opener)

    result = game_original.fetch_official(config)

    assert result["ok"] is True
    assert result["version"] == "1.7.2"
    record = json.loads((base / "game_original" / "official.json").read_text(encoding="utf-8"))
    assert record["game_files_md5"] == "accfe4e3b6af7344fc43b799fe2640bf"
    assert record["file_path"].endswith("/files")
    # 参数名必须是 appcode（写成 app_code 会被服务端当成缺参 → 404 app not patchExist）
    assert "appcode=6LL0KJuqHBVz33WK" in opener.seen[0]
    assert "app_code=" not in opener.seen[0]


def _write_official(base: Path, file_md5: str = "local-md5") -> None:
    (base / "game_original" / "official.json").write_text(json.dumps({
        "schema": 1,
        "source": "official_api",
        "version": "1.7.2",
        "game_files_md5": file_md5,
        "file_path": "https://cdn.example/base/files",
        "anchors": {"game_files_md5": file_md5, "version": "1.7.2"},
        "files": [],
    }), encoding="utf-8")


def test_plan_repair_size_mismatch_is_download(env, monkeypatch):
    config, base, game = env
    _write_official(base)
    (game / "d3dcompiler_47.dll").write_bytes(b"x" * 10)
    monkeypatch.setattr(game_original, "official_probe", lambda url, timeout=20: {
        "exists": True, "size": 99, "state": "ok", "message": ""})
    monkeypatch.setattr(game_original, "candidate_files", lambda config: ["d3dcompiler_47.dll"])

    plan = game_original.plan_repair(config)

    assert plan["anchor_state"] == "match"
    assert plan["ok"] is False
    assert [item["relative"] for item in plan["need_download"]] == ["d3dcompiler_47.dll"]
    assert plan["files"][0]["state"] == "size_mismatch"


def test_plan_repair_official_absent_local_present_means_remove(env, monkeypatch):
    config, base, game = env
    _write_official(base)
    (game / "vulkan-1.dll").write_bytes(b"y" * 5)
    monkeypatch.setattr(game_original, "official_probe", lambda url, timeout=20: {
        "exists": False, "size": 0, "state": "not_found", "message": "404"})
    monkeypatch.setattr(game_original, "candidate_files", lambda config: ["vulkan-1.dll"])

    plan = game_original.plan_repair(config)

    assert plan["need_download"] == []
    assert plan["files"][0]["state"] == "extra_local"
    assert [item["relative"] for item in plan["need_remove"]] == ["vulkan-1.dll"]
    assert plan["ok"] is False


def test_plan_repair_filters_audit_false_positive(env, monkeypatch):
    """audit 把「与官方大小一致」的原版 dll 误判成 proxy 时，计划必须不信它。"""
    config, base, game = env
    _write_official(base)
    target = game / "CefView" / "d3dcompiler_47.dll"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"z" * 7)
    monkeypatch.setattr(game_original, "official_probe", lambda url, timeout=20: {
        "exists": True, "size": 7, "state": "ok", "message": ""})
    monkeypatch.setattr(game_original, "candidate_files",
                        lambda config: ["CefView/d3dcompiler_47.dll"])
    monkeypatch.setattr("endfieldmodcontroller.game_clean.audit", lambda config, log=None: {
        "ok": True,
        "findings": [{"relative": "CefView/d3dcompiler_47.dll",
                      "category": "loader_proxy", "label": "乳摇 loader", "size": 7,
                      "is_dir": False}],
    })

    plan = game_original.plan_repair(config)

    assert plan["files"][0]["state"] == "ok"
    assert plan["need_remove"] == []
    assert plan["ok"] is True


def test_download_official_file_rejects_short_payload(env, monkeypatch):
    config, base, game = env
    _write_official(base)

    class _Opener:
        def open(self, url, timeout=None):
            return _FakeResponse(b"short")

    monkeypatch.setattr(iface_upstream, "_official_opener", lambda: _Opener())
    result = game_original.download_official_file(
        config, "d3dcompiler_47.dll", expected_size=100)

    assert result["ok"] is False
    assert "下载不完整" in result["message"]
    assert not (game / "d3dcompiler_47.dll").exists()
    assert not (game / "d3dcompiler_47.dll.emc-download").exists()


def test_download_official_file_aborts_on_cancel_check(env, monkeypatch):
    config, base, game = env
    _write_official(base)

    class _Opener:
        def open(self, url, timeout=None):
            return _FakeResponse(b"chunk" * 10)

    monkeypatch.setattr(iface_upstream, "_official_opener", lambda: _Opener())
    calls = {"n": 0}

    def _cancel_after_first() -> bool:
        calls["n"] += 1
        return calls["n"] > 1

    result = game_original.download_official_file(
        config, "d3dcompiler_47.dll", expected_size=50, cancel_check=_cancel_after_first)

    assert result["ok"] is False
    assert result.get("cancelled") is True
    assert not (game / "d3dcompiler_47.dll").exists()
    assert not (game / "d3dcompiler_47.dll.emc-download").exists()


def test_official_repair_worker_retries_cancels_and_always_clears_running(env, monkeypatch):
    import threading
    from types import SimpleNamespace
    from endfieldmodcontroller.api.mixins.inject_guard import InjectGuardMixin

    config, _base, _game = env

    class _FakeGuard(InjectGuardMixin):
        def __init__(self) -> None:
            self.config = config
            self.session_ports = SimpleNamespace(observe=SimpleNamespace(log=lambda *a, **k: None))
            self._official_lock = threading.Lock()
            self._official_cancel = threading.Event()
            self._official_task = None

    guard = _FakeGuard()
    attempts = {"n": 0}

    def _flaky_download(cfg, rel, *, timeout=30, expected_size=0, log=None, cancel_check=None, on_progress=None):
        attempts["n"] += 1
        if attempts["n"] < 3:
            return {"ok": False, "message": f"transient-{attempts['n']}"}
        return {"ok": True, "size": 100, "message": "ok"}

    monkeypatch.setattr(game_original, "download_official_file", _flaky_download)
    monkeypatch.setattr(game_original, "plan_repair", lambda cfg, log=None: {
        "ok": True, "state": "planned", "anchor_state": "match",
        "need_download": [], "need_remove": [], "message": "与官方一致",
    })
    monkeypatch.setattr(guard._official_cancel, "wait", lambda _t=None: False)

    guard._official_task = {
        "running": True, "cancelled": False, "done_bytes": 0, "total_bytes": 100, "speed_bps": 0.0,
        "items": [{"relative": "d3dcompiler_47.dll", "status": "等待中", "size": 100, "message": ""}],
        "message": "", "log": [],
    }
    guard._official_repair_worker()
    assert attempts["n"] == 3
    assert guard._official_task["running"] is False
    assert guard._official_task["items"][0]["status"] == "已完成"

    # 取消会把等待项标为已取消，且 running 必须归 False
    guard2 = _FakeGuard()
    guard2._official_task = {
        "running": True, "cancelled": False, "done_bytes": 0, "total_bytes": 100, "speed_bps": 0.0,
        "items": [{"relative": "a.dll", "status": "等待中", "size": 50, "message": ""},
                  {"relative": "b.dll", "status": "等待中", "size": 50, "message": ""}],
        "message": "", "log": [],
    }
    res = guard2.game_original_cancel_repair()
    assert res["cancelled"] is True
    assert guard2._official_task["items"][0]["status"] == "已取消"
    guard2._official_repair_worker()
    assert guard2._official_task["running"] is False
    assert guard2._official_task["cancelled"] is True

    # 未预期异常也绝不能把 running 卡在 True
    guard3 = _FakeGuard()
    guard3._official_task = {
        "running": True, "cancelled": False, "done_bytes": 0, "total_bytes": 100, "speed_bps": 0.0,
        "items": [{"relative": "a.dll", "status": "等待中", "size": 50, "message": ""}],
        "message": "", "log": [],
    }
    monkeypatch.setattr(game_original, "download_official_file", lambda *a, **k: {"ok": True, "size": 50})
    monkeypatch.setattr(game_original, "plan_repair", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    guard3._official_repair_worker()
    assert guard3._official_task["running"] is False
    assert "boom" in guard3._official_task["message"]


def test_plan_repair_probe_failed_is_not_ok_and_blocks_apply_repair(env, monkeypatch):
    """探测官方文件失败时不能报 ok/nothing_to_do，也不能提前执行净化。"""
    import threading
    from types import SimpleNamespace
    from endfieldmodcontroller import game_clean
    from endfieldmodcontroller.api.mixins.inject_guard import InjectGuardMixin

    config, base, game = env
    _write_official(base)
    (game / "d3dcompiler_47.dll").write_bytes(b"x" * 10)
    monkeypatch.setattr(game_original, "official_probe", lambda url, timeout=20: {
        "exists": False, "size": 0, "state": "error", "message": "network timeout"})
    monkeypatch.setattr(game_original, "candidate_files", lambda cfg: ["d3dcompiler_47.dll"])

    plan = game_original.plan_repair(config)
    assert plan["ok"] is False
    assert plan["need_download"] == []
    assert [item["relative"] for item in plan["probe_failed"]] == ["d3dcompiler_47.dll"]
    assert "无法确认" in plan["message"]

    cleaned = []

    class _FakeGuard(InjectGuardMixin):
        def __init__(self):
            self.config = config
            self._official_lock = threading.Lock()
            self._official_cancel = threading.Event()
            self._official_task = None
            self.session_ports = SimpleNamespace(observe=SimpleNamespace(log=lambda _m: None))

        def _stop_restore_blockers(self):
            return []

    monkeypatch.setattr(game_clean, "_game_running", lambda: False)
    monkeypatch.setattr(game_clean, "backup_and_clean", lambda *a, **k: cleaned.append(True))
    monkeypatch.setattr(game_original, "plan_repair", lambda cfg, log=None: {
        **plan,
        "need_remove": [{"relative": "d3dcompiler_47.dll", "action": "remove"}],
    })

    result = _FakeGuard().game_original_apply_repair()
    assert result["ok"] is False
    assert result["state"] == "probe_failed"
    assert not result.get("nothing_to_do")
    assert cleaned == []
