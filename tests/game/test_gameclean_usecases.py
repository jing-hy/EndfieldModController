# SPDX-License-Identifier: AGPL-3.0-only
"""#33 游戏目录净化的**用例层行为**（2026-12-08 拆包后新增）。

钉的是"拆分没有改语义"与"判据/顺序各就各位"：

* **判据的三级优先级**（官方快照 → 可信本地基线 → 内容标记）单独摆事实验，不碰磁盘；
* **用户配置绝不被搬走**（Poser 的快捷键事故）、同路径不重复入清单；
* **先备份后移走**：清单先写 `in_progress`、搬完改 `complete`，任何时刻都能被列出；
* **`.bak` 最后搬**（它们是"补回原版"的来源，先搬就只能退而从 System32 取）；
* **缺系统模块如实上报**（启动链据此中止），而"原版本来就没有"的模块不许报缺；
* **还原的越界校验与"确认能还原再删系统模块"**；
* **启动前净化的三种跳过/强制**（开关关、游戏在跑、总闸/Lite 强制）。

⚠️ 全离线、全 `tmp_path`：不碰真实游戏目录、不碰用户目录、不联网 —— 端口全是 fake，
文件原语用真的那份（只指向 tmp_path）。
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from endfieldmodcontroller.gameclean import files as iface_files
from endfieldmodcontroller.usecases.gameclean import backups as uc_backups
from endfieldmodcontroller.usecases.gameclean import clean as uc_clean
from endfieldmodcontroller.usecases.gameclean import models as uc_models
from endfieldmodcontroller.usecases.gameclean import paths as uc_paths
from endfieldmodcontroller.usecases.gameclean import prelaunch as uc_prelaunch
from endfieldmodcontroller.usecases.gameclean import restore as uc_restore
from endfieldmodcontroller.usecases.gameclean import rules as uc_rules
from endfieldmodcontroller.usecases.gameclean import scan as uc_scan


# ────────────────────────────── 假端口 ──────────────────────────────


class RecordingFiles:
    """真文件原语（只指向 tmp_path）+ 记下调用顺序（顺序本身就是被测语义）。"""

    def __init__(self, calls: list[str] | None = None) -> None:
        self.calls = calls if calls is not None else []

    def __getattr__(self, name: str):
        target = getattr(iface_files, name)

        def wrapper(path, *args, **kwargs):
            self.calls.append(name)
            return target(path, *args, **kwargs)

        return wrapper


class FakeLayout:
    """游戏目录与注入物判定：全部由用例摆出来，不读真实环境。"""

    def __init__(self, game: Path, *, origins=None, payloads=None,
                 optiscaler=None, roots=None) -> None:
        self.game = game
        self.origins = dict(origins or {})
        self.payloads = set(payloads or ())
        self.optiscaler = optiscaler or {"present": False}
        self._roots = roots

    def game_dir(self, config, *, prefer_actual=False):
        return self.game

    def scan_roots(self, game_dir):
        return list(self._roots or [Path(game_dir)])

    def loader_proxy_modules(self):
        return ("d3dcompiler_47.dll", "vulkan-1.dll", "winhttp.dll", "dxgi.dll", "d3d12.dll")

    def injector_data_names(self):
        return ("OptiScaler.ini", "OptiScaler.log", "OptiScaler.dll")

    def injection_artifacts(self):
        return ("d3dx.ini", "ShaderFixes")

    def plugin_dir_name(self):
        return "plugin"

    def plugin_disabled_suffix(self):
        return "_disabled"

    def proxy_origin(self, path):
        return self.origins.get(Path(path).name, "")

    def looks_like_loader_proxy(self, path):
        return Path(path).name in self.payloads

    def looks_like_reshade_dll(self, path):
        return Path(path).name in self.payloads

    def optiscaler_present(self, game_dir):
        return self.optiscaler


class FakeBaseline:
    """官方快照 / 本地基线 / 按基线补回 —— 三条都可用断言直接摆。"""

    def __init__(self, *, snapshot=None, manifest=None, restore_ok=True,
                 on_restore=None) -> None:
        self.snapshot = {str(key).lower(): value for key, value in (snapshot or {}).items()}
        self._manifest = manifest
        self.restore_ok = restore_ok
        self.on_restore = on_restore
        self.restore_calls: list[str] = []

    def candidate_snapshot_entry(self, relative):
        return self.snapshot.get(str(relative).lower())

    def manifest(self, config):
        return self._manifest

    def restore_module(self, config, relative, *, log=None):
        self.restore_calls.append(relative)
        if self.on_restore is not None:
            self.on_restore(relative)
        if not self.restore_ok:
            return {"ok": False, "message": "没有可信基线"}
        return {"ok": True, "sha256": "0" * 64}


class FakeProcesses:
    def __init__(self, running: bool = False) -> None:
        self.running = running

    def game_running(self):
        return self.running


class FakeEnvironment:
    def __init__(self, *, stamp: str = "20261208-000000", forced: bool = False) -> None:
        self.stamp = stamp
        self.forced = forced

    def now_stamp(self):
        return self.stamp

    def reshade_disabled(self, config):
        return self.forced


class FakePorts:
    def __init__(self, game: Path, *, layout=None, baseline=None, processes=None,
                 environment=None) -> None:
        self.calls: list[str] = []
        self.files = RecordingFiles(self.calls)
        self.layout = layout or FakeLayout(game)
        self.baseline = baseline or FakeBaseline()
        self.processes = processes or FakeProcesses()
        self.environment = environment or FakeEnvironment()


CONFIG = SimpleNamespace(runtime_path="", clear_game_injections_on_launch=True)


def make_ports(tmp_path: Path, game: Path, *, layout=None, baseline=None, processes=None,
               environment=None, config=CONFIG) -> FakePorts:
    """造一组端口并把 `config.runtime_path` 指到 tmp_path（备份区落在临时目录里）。"""
    config.runtime_path = str(tmp_path / "runtime")
    return FakePorts(game, layout=layout, baseline=baseline,
                     processes=processes, environment=environment)


# ───────────────────────── ① 判据：三级优先级 ─────────────────────────


def test_snapshot_decides_first_even_without_baseline():
    """官方快照说了算：官方明确没有 ⇒ 移走；与官方大小一致 ⇒ 官方原版，留下。"""
    common = dict(origin="third-party", baseline_recorded=False, baseline_matches=False)
    absent = uc_rules.loader_proxy_verdict(
        relative="vulkan-1.dll", snapshot={"exists": False}, local_size=1000, **common)
    assert absent == uc_rules.MOVE, "官方清单明确没有这个位置 ⇒ 本地有就是第三方"

    same_size = uc_rules.loader_proxy_verdict(
        relative="d3dcompiler_47.dll", snapshot={"exists": True, "size": 4524496},
        local_size=4524496, **common)
    assert same_size == uc_rules.KEEP, "与官方大小一致 ⇒ 官方原版（不必再比基线）"

    other_size = uc_rules.loader_proxy_verdict(
        relative="d3dcompiler_47.dll", snapshot={"exists": True, "size": 4524496},
        local_size=1024, **common)
    assert other_size == uc_rules.MOVE, "官方有、本地大小不符 ⇒ 被顶替了"


def test_trusted_baseline_is_the_second_source_of_truth():
    """基线记过这个位置：sha256 一致 = 原版；对不上 = 真被顶替。"""
    keeps = uc_rules.loader_proxy_verdict(
        relative="d3dcompiler_47.dll", origin="third-party", snapshot=None,
        local_size=1024, baseline_recorded=True, baseline_matches=True)
    assert keeps == uc_rules.KEEP
    moves = uc_rules.loader_proxy_verdict(
        relative="d3dcompiler_47.dll", origin="third-party", snapshot=None,
        local_size=1024, baseline_recorded=True, baseline_matches=False)
    assert moves == uc_rules.MOVE


def test_bundled_position_without_evidence_is_kept_but_flagged():
    """基线里没这个位置 ⇒ 无从证明被顶替：游戏自带的位置**不动**（漏移好过误移）。"""
    kept = uc_rules.loader_proxy_verdict(
        relative="d3dcompiler_47.dll", origin="third-party", snapshot=None,
        local_size=1024, baseline_recorded=False, baseline_matches=False)
    assert kept == uc_rules.KEEP_UNPROVEN
    # 根目录 vulkan-1.dll 游戏本来就不带 ⇒ 照旧移走（保守只针对"游戏自带的位置"）
    moved = uc_rules.loader_proxy_verdict(
        relative="vulkan-1.dll", origin="third-party", snapshot=None,
        local_size=1024, baseline_recorded=False, baseline_matches=False)
    assert moved == uc_rules.MOVE
    # 带 loader 标记（origin 不是 third-party）⇒ 内容自证第三方，即使在自带位置也移走
    marked = uc_rules.loader_proxy_verdict(
        relative="d3dcompiler_47.dll", origin="sbm", snapshot=None,
        local_size=1024, baseline_recorded=False, baseline_matches=False)
    assert marked == uc_rules.MOVE


def test_user_config_is_never_classified_and_plugin_items_are():
    """Poser 的设置/快捷键是**用户数据**：既不算日志也不算载荷，净化不许碰。"""
    assert uc_rules.is_user_config("plugin/poser_config.txt") is True
    assert uc_rules.is_user_config("plugin/poser_layout.ini") is True
    assert uc_rules.is_user_config("plugin/other.txt") is False

    cfg = uc_rules.plugin_item_category(relative="plugin/poser_layout.ini",
                                        name="poser_layout.ini", suffix=".ini",
                                        disabled_suffix="_disabled")
    assert cfg is None, "用户配置不许进净化清单"

    payload = uc_rules.plugin_item_category(relative="plugin/sbm.dll", name="sbm.dll",
                                            suffix=".dll", disabled_suffix="_disabled")
    assert payload == "plugin_payload"
    disabled = uc_rules.plugin_item_category(relative="plugin/old.disabled", name="old.disabled",
                                             suffix=".disabled", disabled_suffix="_disabled")
    assert disabled == "plugin_payload", "被停用的副本同样是残留"
    log = uc_rules.plugin_item_category(relative="plugin/probe.txt", name="probe.txt",
                                        suffix=".txt", disabled_suffix="_disabled")
    assert log == "plugin_log"
    other = uc_rules.plugin_item_category(relative="plugin/data.json", name="data.json",
                                          suffix=".json", disabled_suffix="_disabled")
    assert other is None


def test_relative_label_keeps_the_subdirectory():
    """子目录里的条目必须带目录名：它是备份落点、也是还原落点的唯一依据。"""
    game = Path("G:/game")
    assert uc_paths.relative_label(game, game / "AntiCheatExpert" / "dxgi.dll") == \
        "AntiCheatExpert/dxgi.dll"
    assert uc_paths.relative_label(game, Path("H:/elsewhere/x.dll")) == "x.dll"
    assert uc_paths.normalize_relative("CefView\\D3DCompiler_47.DLL") == \
        "cefview/d3dcompiler_47.dll"


def test_finding_round_trip_ignores_display_fields():
    """审计结果带 `label`/`path` 这些展示字段，还原成模型时不许炸。"""
    payload = uc_models.Finding(category="loader_proxy", relative="dxgi.dll",
                                absolute="G:/game/dxgi.dll", size=7).to_dict()
    assert payload["label"] == "第三方加载器 DLL（proxy，会注入 plugin/*.dll）"
    back = uc_models.Finding.from_dict(payload)
    assert back.category == payload["category"] and back.relative == payload["relative"]


# ───────────────────────── ② 审计：分类、去重、用户配置 ─────────────────────────


def test_audit_reports_payload_and_log_but_never_user_config(tmp_path):
    game = tmp_path / "game"
    (game / "plugin").mkdir(parents=True)
    (game / "plugin" / "poser_config.txt").write_text("keys", encoding="utf-8")
    (game / "plugin" / "poser_layout.ini").write_text("layout", encoding="utf-8")
    (game / "plugin" / "sbm.dll").write_bytes(b"MZ")
    (game / "plugin" / "probe.log").write_text("x", encoding="utf-8")

    ports = make_ports(tmp_path, game)
    report = uc_scan.audit(ports, CONFIG)
    by_relative = {item["relative"]: item for item in report["findings"]}

    assert by_relative["plugin/sbm.dll"]["category"] == "plugin_payload"
    assert by_relative["plugin/probe.log"]["category"] == "plugin_log"
    assert "plugin/poser_config.txt" not in by_relative, "用户快捷键配置被搬走了"
    assert "plugin/poser_layout.ini" not in by_relative, "用户窗口布局被搬走了"
    assert report["ok"] is False and report["counts"]["plugin_payload"] == 1


def test_audit_dedupes_same_path_and_skips_non_payload_dll(tmp_path, caplog):
    """同一个文件既"顶替了系统模块"又"像 ReShade 痕迹" ⇒ 只报一条。"""
    game = tmp_path / "game"
    game.mkdir()
    (game / "dxgi.dll").write_bytes(b"MZ")
    (game / "d3d12.dll").write_bytes(b"MZ")

    layout = FakeLayout(game, origins={"dxgi.dll": "third-party"})
    ports = make_ports(tmp_path, game, layout=layout)
    logs: list[str] = []
    report = uc_scan.audit(ports, CONFIG, log=logs.append)

    relatives = [item["relative"] for item in report["findings"]]
    assert relatives.count("dxgi.dll") == 1, relatives
    assert "d3d12.dll" not in relatives, "内容不像 ReShade 载荷的 d3d12.dll 不许被移走"
    assert any("跳过 d3d12.dll" in line for line in logs), logs


# ───────────────────────── ③ 净化：先备份、后移走、.bak 最后 ─────────────────────────


def test_dry_run_moves_nothing(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    (game / "d3dx.ini").write_text("[Loader]", encoding="utf-8")

    ports = make_ports(tmp_path, game)
    result = uc_clean.backup_and_clean(ports, CONFIG, dry_run=True)

    assert result["ok"] is True and result["dry_run"] is True
    assert result["message"].startswith("预演：将备份并移走 1 项")
    assert (game / "d3dx.ini").is_file(), "预演绝不许动文件"
    assert not (tmp_path / "runtime" / "game_backup").exists()


def test_manifest_is_listed_from_the_first_moment(tmp_path):
    """动第一个文件之前就得有可被 `list_backups` 看见的清单（断电也能找回）。"""
    game = tmp_path / "game"
    game.mkdir()
    (game / "d3dx.ini").write_text("[Loader]", encoding="utf-8")
    (game / "ShaderFixes").mkdir()
    (game / "ShaderFixes" / "cache.txt").write_text("x", encoding="utf-8")

    ports = make_ports(tmp_path, game)
    result = uc_clean.backup_and_clean(ports, CONFIG)
    manifest = json.loads((Path(result["backup_dir"]) / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["status"] == "complete"
    assert manifest["kind"] == "clean"
    assert [entry["relative"] for entry in manifest["entries"]] == ["d3dx.ini", "ShaderFixes"]
    assert (Path(result["backup_dir"]) / "files" / "ShaderFixes" / "cache.txt").is_file()
    assert not (game / "d3dx.ini").exists() and not (game / "ShaderFixes").exists()
    # 清单先写 in_progress：第一批搬移之前就落盘（顺序断言）
    assert ports.calls.index("write_json") < ports.calls.index("copy_tree"), ports.calls


def test_injector_backups_are_moved_after_the_original_is_put_back(tmp_path):
    """`<名字>.bak` 是"补回原版"的来源：必须在补回之后才搬走。"""
    game = tmp_path / "game"
    game.mkdir()
    proxy = game / "d3dcompiler_47.dll"
    proxy.write_bytes(b"[LOADER] started")
    bak = game / "d3dcompiler_47.dll.bak"
    bak.write_bytes(b"vanilla")

    seen: list[bool] = []
    baseline = FakeBaseline(
        manifest={"files": [{"relative": "d3dcompiler_47.dll", "sha256": "deadbeef"}]},
        on_restore=lambda relative: seen.append((game / (relative + ".bak")).is_file()),
    )
    layout = FakeLayout(game, origins={"d3dcompiler_47.dll": "third-party"})
    ports = make_ports(tmp_path, game, layout=layout, baseline=baseline)
    result = uc_clean.backup_and_clean(ports, CONFIG)

    assert seen == [True], "补回原版时 .bak 已经不在了 ⇒ 顺序反了"
    assert [item["relative"] for item in result["moved"]] == [
        "d3dcompiler_47.dll", "d3dcompiler_47.dll.bak"]
    categories = [entry["category"] for entry in json.loads(
        (Path(result["backup_dir"]) / "manifest.json").read_text(encoding="utf-8"))["entries"]]
    assert categories[-1] == "injector_backup"


def test_missing_system_module_is_reported_but_not_a_failure(tmp_path):
    """代理移走、基线里记过它、却补不回来 ⇒ 缺件必须往上传（但 ok 仍为 True）。"""
    game = tmp_path / "game"
    game.mkdir()
    (game / "d3dcompiler_47.dll").write_bytes(b"[LOADER] started")

    baseline = FakeBaseline(
        manifest={"files": [{"relative": "d3dcompiler_47.dll", "sha256": "deadbeef"}]},
        restore_ok=False,
    )
    layout = FakeLayout(game, origins={"d3dcompiler_47.dll": "third-party"})
    ports = make_ports(tmp_path, game, layout=layout, baseline=baseline)
    result = uc_clean.backup_and_clean(ports, CONFIG)

    assert result["ok"] is True, "搬移本身成功了，不许把缺件记成净化失败"
    assert result["system_module_missing"] == ["d3dcompiler_47.dll"]
    assert "获取官方基线" in result["message"], result["message"]


def test_vanilla_never_had_this_module_is_not_reported_as_missing(tmp_path):
    """根目录 vulkan-1.dll：原版本来就没有 ⇒ 移走不算缺件（否则启动链会被卡死）。"""
    game = tmp_path / "game"
    game.mkdir()
    (game / "vulkan-1.dll").write_bytes(b"third-party")

    layout = FakeLayout(game, origins={"vulkan-1.dll": "third-party"})
    # 没有可信基线 ⇒ 补不回任何文件（真实基线缺失时的行为）
    ports = make_ports(tmp_path, game, layout=layout, baseline=FakeBaseline(restore_ok=False))
    result = uc_clean.backup_and_clean(ports, CONFIG)

    assert result["ok"] is True
    assert result["system_module_missing"] == []
    assert any("原版本来就没有这个文件" in note for note in result["system_module_notes"])


def test_quarantine_injector_backs_up_and_puts_the_module_back(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    (game / "OptiScaler.ini").write_text("nr=0", encoding="utf-8")
    (game / "winhttp.dll").write_bytes(b"[OptiScaler]")

    layout = FakeLayout(game, optiscaler={"present": True,
                                          "files": ["OptiScaler.ini", "winhttp.dll"]})
    baseline = FakeBaseline()
    ports = make_ports(tmp_path, game, layout=layout, baseline=baseline)
    result = uc_clean.quarantine_injector(ports, CONFIG)

    assert result["changed"] is True and result["ok"] is True
    assert [item["relative"] for item in result["moved"]] == ["OptiScaler.ini", "winhttp.dll"]
    assert [item["name"] for item in result["restored"]] == ["winhttp.dll"]
    root = Path(result["backup_dir"])
    assert (root / "files" / "OptiScaler.ini").is_file()
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["kind"] == "ngx_conflict"


# ───────────────────────── ④ 备份清单与还原 ─────────────────────────


def _backup_dir(tmp_path: Path, stamp: str, *, manifest: dict | None,
                payload: str | None = None) -> Path:
    root = tmp_path / "runtime" / "game_backup" / stamp
    if payload is not None:
        target = root / "files" / payload
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"payload")
    else:
        root.mkdir(parents=True, exist_ok=True)
    if manifest is not None:
        (root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


def test_list_backups_puts_restorable_first_and_keeps_incomplete_rows(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    _backup_dir(tmp_path, "20261201-000000",
                manifest={"stamp": "20261201-000000", "kind": "clean",
                          "status": "complete", "entries": [{"relative": "a.dll"}]},
                payload="a.dll")
    # 名字降序会把 ngx-conflict 排在最前 —— 但它**不是**还原源
    _backup_dir(tmp_path, "ngx-conflict-20261202-000000",
                manifest={"stamp": "ngx-conflict-20261202-000000",
                          "kind": "ngx_conflict", "entries": [{"relative": "x"}]},
                payload="x")
    # 没有清单但确实存了东西 ⇒ 必须列出来（否则"清空"会把它一起删掉）
    _backup_dir(tmp_path, "20261203-000000", manifest=None, payload="orphan.dll")

    ports = make_ports(tmp_path, game)
    rows = uc_backups.list_backups(ports, CONFIG)

    assert rows[0]["stamp"] == "20261203-000000" and rows[0]["incomplete"] is True
    assert rows[-1]["kind"] == "ngx_conflict", [row["kind"] for row in rows]
    assert {row["kind"] for row in rows} == {"clean", "ngx_conflict"}


def test_restore_refuses_paths_outside_the_game_dir(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    (game / "keep.txt").write_text("k", encoding="utf-8")
    root = _backup_dir(tmp_path, "20261201-000000", manifest=None, payload="keep.txt")
    (root / "manifest.json").write_text(json.dumps({
        "stamp": "20261201-000000", "kind": "clean", "status": "complete",
        "game_dir": str(game),
        "entries": [{"relative": "../evil/x.dll"}, {"relative": "keep.txt"}],
    }), encoding="utf-8")
    (root / "files" / ".." / "evil").mkdir(parents=True, exist_ok=True)
    (root / "files" / ".." / "evil" / "x.dll").write_bytes(b"evil")

    ports = make_ports(tmp_path, game)
    result = uc_restore.restore(ports, CONFIG)

    assert result["ok"] is False, "清单里的越界路径必须被拒"
    assert any("目标不在游戏目录内" in item for item in result["errors"]), result["errors"]
    assert not (tmp_path / "evil").exists(), "越界目标一个都不许动"
    assert result["restored"] == ["keep.txt"], "合法条目照样要还原"


def test_restore_keeps_system_module_when_the_proxy_is_not_restorable(tmp_path):
    """还原不回来 ⇒ 留着系统原版（游戏至少能起），并如实报错。"""
    game = tmp_path / "game"
    game.mkdir()
    system_copy = game / "d3dcompiler_47.dll"
    system_copy.write_bytes(b"system")
    _backup_dir(tmp_path, "20261201-000000", manifest=None, payload="a.dll")
    (tmp_path / "runtime" / "game_backup" / "20261201-000000" / "manifest.json").write_text(
        json.dumps({
            "stamp": "20261201-000000", "kind": "clean", "status": "complete",
            "game_dir": str(game), "entries": [{"relative": "a.dll"}],
            "restored_modules": [{"name": "d3dcompiler_47.dll", "source": "baseline"}],
        }), encoding="utf-8")

    ports = make_ports(tmp_path, game)
    result = uc_restore.restore(ports, CONFIG)

    assert system_copy.is_file(), "proxy 还原不回来时不许删系统模块"
    assert any("备份里没有可还原的 proxy" in item for item in result["errors"])
    assert result["restored"] == ["a.dll"]


# ───────────────────────── ⑤ 启动前净化：三档跳过/强制 ─────────────────────────


def test_prelaunch_skips_when_the_switch_is_off(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    ports = make_ports(tmp_path, game)
    config = SimpleNamespace(runtime_path=str(tmp_path / "runtime"),
                             clear_game_injections_on_launch=False)
    calls: list[str] = []

    result = uc_prelaunch.auto_clean_before_launch(
        ports, config, clean=lambda *a, **k: calls.append("clean") or {"ok": True})

    assert result["skipped"] == "switch_off" and not calls


def test_prelaunch_is_forced_by_the_master_switch_and_lite(tmp_path):
    """「禁用所有 ReShade 注入」是保险：开着就无视"启动前清除"那个设置。"""
    game = tmp_path / "game"
    game.mkdir()
    ports = make_ports(tmp_path, game, environment=FakeEnvironment(forced=True))
    config = SimpleNamespace(runtime_path=str(tmp_path / "runtime"),
                             clear_game_injections_on_launch=False)
    calls: list[str] = []

    result = uc_prelaunch.auto_clean_before_launch(
        ports, config, clean=lambda *a, **k: calls.append("clean") or {"ok": True, "moved": []})

    assert calls == ["clean"], "总闸开着时不许被另一个开关关掉"
    assert result["ok"] is True


def test_prelaunch_skips_while_the_game_is_running(tmp_path):
    game = tmp_path / "game"
    game.mkdir()
    ports = make_ports(tmp_path, game, processes=FakeProcesses(running=True))
    calls: list[str] = []
    logs: list[str] = []

    result = uc_prelaunch.auto_clean_before_launch(
        ports, CONFIG, log=logs.append,
        clean=lambda *a, **k: calls.append("clean") or {})

    assert result["skipped"] == "game_running" and not calls
    assert any("游戏正在运行" in line for line in logs)
