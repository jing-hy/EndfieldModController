# SPDX-License-Identifier: AGPL-3.0-only
"""依赖清单与下载的**用例层行为**（2026-12-12，卡 #43）。

为什么写这几条：拆包前这些判断埋在 768 行的 `dependencies.py` 里，只能靠"跑一遍真下载"
看结果；分层之后判断是纯函数、顺序只经端口，所以能直接钉住**"点了这个按钮会发生什么"**：

* 清单里写绝对路径 / `..` / 库里的普通 Mod 目录 ⇒ **拒**（下游马上 rmtree，写错就是删用户的 Mod）；
* 禁用 / 来源不支持 ⇒ 跳过，不碰网络；
* 已经是最新且上次那份还在位 ⇒ **不重下**（判据等价于"没白下"）；
* 批量：一项失败不中断其它项，失败项首轮 + 重试 3 次后如实报失败；
* 报告：清单外还有哪些 Mod 要的依赖没声明（unknown）；
* 挑缺失项：名字命中但目录已在位的不再选。

全部离线：端口是假的（tests/support/fakes.py），不联网、不碰真实 Mod 库与 runtime。
"""
from __future__ import annotations

from pathlib import Path

import pytest

from endfieldmodcontroller.usecases.deps import batch as uc_batch
from endfieldmodcontroller.usecases.deps import missing as uc_missing
from endfieldmodcontroller.usecases.deps import models as uc_models
from endfieldmodcontroller.usecases.deps import paths as uc_paths
from endfieldmodcontroller.usecases.deps import plan as uc_plan
from endfieldmodcontroller.usecases.deps import report as uc_report
from endfieldmodcontroller.usecases.deps import update as uc_update
from support.fakes import fake_deps_ports


def _probe_ports():
    """只看盘、不做别的：把「在不在」的真实实现注入成桩（领域层不再自己摸盘）。"""
    return fake_deps_ports(files={
        "is_dir": lambda path: Path(path).is_dir(),
        "is_file": lambda path: Path(path).is_file(),
    })


def _spec(**kwargs) -> uc_models.DependencySpec:
    payload = dict(key="MyDep", display="MyDep", source="url", install_dir="_deps/MyDep",
                   url="file:///x.zip")
    payload.update(kwargs)
    return uc_models.DependencySpec(**payload)


# ─────────────── ① 安全落点判据（纯判断） ───────────────


def test_safe_install_dir_rejects_absolute_dotdot_and_plain_mod_dir(tmp_path):
    """三条拒绝必须原样保留：绝对路径 / 含 .. / 库内但不在 _deps 下。"""
    library = tmp_path / "library"
    library.mkdir()
    assert uc_paths.safe_install_dir(library, "_deps/RabbitFX") == (library / "_deps" / "RabbitFX").resolve()
    for bad in ("C:/Users/x", "_deps/../../escape", "陈/夏日", "_depsx/a", ""):
        with pytest.raises(ValueError):
            uc_paths.safe_install_dir(library, bad)


def test_install_dir_looks_valid_uses_required_file(tmp_path):
    target = tmp_path / "_deps" / "X"
    ports = _probe_ports()
    assert uc_paths.install_dir_looks_valid(ports, target) is False
    target.mkdir(parents=True)
    assert uc_paths.install_dir_looks_valid(ports, target) is True
    assert uc_paths.install_dir_looks_valid(ports, target, "need.dll") is False
    (target / "need.dll").write_bytes(b"MZ")
    assert uc_paths.install_dir_looks_valid(ports, target, "need.dll") is True


# ─────────────── ② 单条更新：跳过 / 已最新 / 装好 ───────────────


def test_disabled_or_unsupported_is_skipped_without_network(tmp_path):
    ports = fake_deps_ports()
    disabled = uc_update.update_dependency(ports, _spec(enabled=False), tmp_path)
    assert disabled.status == "skipped" and "disabled" in disabled.message
    weird = uc_update.update_dependency(ports, _spec(source="ftp"), tmp_path)
    assert weird.status == "skipped" and "unsupported" in weird.message
    assert not ports.recorder.called("packages", "download_for_spec")


def test_safe_install_dir_error_becomes_error_result(tmp_path):
    ports = fake_deps_ports()
    result = uc_update.update_dependency(ports, _spec(install_dir="陈/夏日"), tmp_path)
    assert result.status == "error" and "_deps" in result.message


def test_up_to_date_does_not_download_again(tmp_path):
    """远端版本没变**且**上次那份还在位 ⇒ 不重下、不重装（用户流量就是这么省的）。"""
    installed = tmp_path / "_deps" / "MyDep"
    installed.mkdir(parents=True)
    (installed / ".endfieldmodcontroller_source.json").write_text(
        '{"key": "MyDep", "remote_version": "v1"}', encoding="utf-8")
    downloads: list[str] = []
    ports = fake_deps_ports(
        files={
            "read_marker": lambda d: {"key": "MyDep", "remote_version": "v1"},
            "temporary": lambda prefix: __import__("contextlib").nullcontext(tmp_path),
            "is_dir": lambda path: Path(path).is_dir(),
            "is_file": lambda path: Path(path).is_file(),
        },
        packages={"download_for_spec": lambda spec, work, chunk_callback=None: (
            downloads.append("hit") or (tmp_path / "x.zip", "v1"))},
    )
    result = uc_update.update_dependency(ports, _spec(), tmp_path)
    assert result.status == "up_to_date"
    assert not ports.recorder.called("packages", "install_from_archive")


def test_fresh_install_writes_marker_and_reports_downloaded(tmp_path):
    ports = fake_deps_ports(
        files={"temporary": lambda prefix: __import__("contextlib").nullcontext(tmp_path),
               "read_marker": lambda d: {},
               "is_dir": lambda path: Path(path).is_dir(),
               "is_file": lambda path: Path(path).is_file()},
        packages={"download_for_spec": lambda spec, work, chunk_callback=None: (
            tmp_path / "x.zip", "v9")},
    )
    result = uc_update.update_dependency(ports, _spec(), tmp_path)
    assert result.status == "downloaded" and result.version == "v9"
    assert ports.recorder.called("packages", "install_from_archive")
    assert ports.recorder.called("files", "write_marker")


# ─────────────── ③ 批量：先全跑一遍、再对失败项重试 3 次 ───────────────


def test_batch_keeps_going_and_retries_failures(tmp_path, monkeypatch):
    attempts: dict[str, int] = {}

    def fake_update(ports, spec, library_root, *, dry_run=False, chunk_callback=None):
        attempts[spec.key] = attempts.get(spec.key, 0) + 1
        if spec.key == "B":
            return uc_models.UpdateResult(key="B", status="error", message="模拟下载失败")
        return uc_models.UpdateResult(key=spec.key, status="downloaded", message="ok")

    monkeypatch.setattr(uc_update, "update_dependency", fake_update)
    ports = fake_deps_ports()
    manifest = {"A": _spec(key="A"), "B": _spec(key="B"), "C": _spec(key="C")}
    results = uc_batch.update_all(ports, manifest, tmp_path)
    by_key = {item.key: item for item in results}
    assert [item.key for item in results] == ["A", "B", "C"]
    assert by_key["A"].status == "downloaded" and by_key["C"].status == "downloaded"
    assert by_key["B"].status == "error"
    assert attempts["B"] == 4, "失败项应当首轮 + 重试 3 次"


def test_batch_enabled_only_skips_disabled(tmp_path, monkeypatch):
    monkeypatch.setattr(uc_update, "update_dependency",
                        lambda ports, spec, root, **kw: uc_models.UpdateResult(key=spec.key, status="downloaded"))
    ports = fake_deps_ports()
    manifest = {"A": _spec(key="A"), "B": _spec(key="B", enabled=False)}
    results = uc_batch.update_all(ports, manifest, tmp_path)
    assert [item.key for item in results] == ["A"]


# ─────────────── ④ 挑缺失项与依赖报告 ───────────────


def test_select_missing_skips_already_present(tmp_path):
    library = tmp_path / "library"
    manifest = {"MyDep": _spec()}
    ports = _probe_ports()
    selected = uc_missing.select_missing_dependencies(ports, manifest, library, ["MyDep"])
    assert "MyDep" in selected and selected["MyDep"].enabled is True
    (library / "_deps" / "MyDep").mkdir(parents=True)
    assert uc_missing.select_missing_dependencies(ports, manifest, library, ["MyDep"]) == {}


def test_dependency_report_flags_unknown_names(tmp_path):
    """清单外还有哪些 Mod 要的依赖没声明 ⇒ 报进 unknown（用库域查询端口取，不认识 core）。"""
    library = tmp_path / "library"
    (library / "_deps" / "MyDep").mkdir(parents=True)
    ports = fake_deps_ports(
        files={"read_manifest_json": lambda path: {
            "MyDep": {"display": "MyDep", "source": "url", "install_dir": "_deps/MyDep"}},
            "is_dir": lambda path: Path(path).is_dir(),
            "is_file": lambda path: Path(path).is_file()},
        library={"required_dependency_names": lambda mods: ["MyDep", "Ghost"]},
    )
    report = uc_report.dependency_report(ports, library, [object()], tmp_path / "dependencies.json")
    assert report["required"] == ["Ghost", "MyDep"]
    assert report["manifest"]["MyDep"]["present"] is True
    assert report["unknown"] == ["Ghost"]
    assert ports.recorder.called("library", "required_dependency_names")


def test_disabled_unneeded_dependency_is_optional_and_not_missing(tmp_path):
    """清单里停用且没被需要的占位项（Orfix / Slotfix）：不用装、显示「无需」、不标红。"""
    library = tmp_path / "library"
    ports = fake_deps_ports(
        files={"read_manifest_json": lambda path: {
            "Slotfix": {"display": "Slotfix", "source": "url", "url": "",
                        "install_dir": "_deps/Slotfix", "enabled": False}},
            "is_dir": lambda path: Path(path).is_dir(),
            "is_file": lambda path: Path(path).is_file()},
        library={"required_dependency_names": lambda mods: []},
    )
    report = uc_report.dependency_report(ports, library, [object()], tmp_path / "dependencies.json")
    row = report["manifest"]["Slotfix"]
    assert row["present"] is False
    assert row["status"] == "无需"
    assert row["optional"] is True
    assert row["needed"] is False


def test_plan_helpers_are_pure():
    assert uc_plan.is_supported_source("url") is True
    assert uc_plan.is_supported_source("ftp") is False
    assert uc_plan.is_up_to_date("v1", "v1", True) is True
    assert uc_plan.is_up_to_date("v1", "v2", True) is False
    assert uc_plan.is_up_to_date("v1", "v1", False) is False
    assert uc_plan.dry_run_status(False) == "missing"
    assert uc_plan.dry_run_status(True) == "up_to_date"
