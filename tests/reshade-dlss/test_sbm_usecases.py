# SPDX-License-Identifier: AGPL-3.0-only
"""乳摇（sbm）用例层的行为测试（2026-12-12 卡 #37）。

**只用真实现 + 临时目录**，只把"碰进程 / 碰网络 / 碰游戏目录定位"的那几个端口换成桩：
用例层要钉的是"只补缺失 / 内容相同不写 / 先等 IL2CPP 再注入 / 失败只记不抛 / 三级文案如实"，
这些都跟真磁盘动作有关（写文件、比内容、算备份名），假端口反而测不到。全部落在 `tmp_path`，
不联网、不碰真实游戏目录与 runtime。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from endfieldmodcontroller.adapters.sbm_ports import SbmPorts
from endfieldmodcontroller.usecases.sbm import data as uc_data
from endfieldmodcontroller.usecases.sbm import deploy as uc_deploy
from endfieldmodcontroller.usecases.sbm import inject as uc_inject
from endfieldmodcontroller.usecases.sbm import models as uc_models
from endfieldmodcontroller.usecases.sbm import remove as uc_remove

CONFIG = object()          # 用例层只把它当不透明对象传下去


@pytest.fixture()
def game(tmp_path: Path) -> Path:
    target = tmp_path / "game"
    (target / "plugin").mkdir(parents=True)
    return target


class _Layout:
    """布局桩：把游戏目录/数据根/状态文件钉到 tmp（其余仍走接口层的真实推导）。"""

    def __init__(self, tmp: Path, game: Path) -> None:
        from endfieldmodcontroller.sbm import layout as real

        self._real = real
        self._tmp = tmp
        self._game = game

    def game_dir(self, config: Any) -> Any:
        return self._game

    def tool_dir(self, config: Any) -> Any:
        return None

    def manager_exe(self, config: Any) -> Any:
        return None

    def manager_settings_path(self, tool: Any) -> Any:
        return Path(tool) / "settings.json"

    def data_dir(self, game: Any) -> Any:
        return self._real.data_dir(game)

    def plugin_target(self, game: Any) -> Any:
        return self._real.plugin_target(game)

    def plugin_dir(self, game: Any) -> Any:
        return self._real.plugin_dir(game)

    def runtime_status_path(self, game: Any) -> Any:
        return self._real.runtime_status_path(game)

    def plugin_log_path(self, game: Any) -> Any:
        return self._real.plugin_log_path(game)

    def state_path(self, config: Any) -> Any:
        return self._tmp / "_state" / "sbm_injection.json"

    def version_file(self, tool: Any) -> Any:
        return Path(tool) / "version.txt"

    def loader_owner(self, game: Any) -> str:
        return ""


class _Payload:
    """载荷桩：assets 指到 tmp，逐文件挑第一个存在的。"""

    def __init__(self, assets: Path) -> None:
        self._assets = assets / "secondary_motion"

    def assets_root_of(self, data_root: Any) -> Any:
        return self._assets.parent

    def candidates(self, assets: Any, tool_dir: Any) -> list[Any]:
        return [self._assets]

    def pick_first(self, candidates: list[Any], *relative: str) -> Any:
        for base in candidates:
            path = base.joinpath(*relative)
            if path.is_file():
                return path
        return None

    def same_content(self, left: Any, right: Any) -> bool:
        try:
            return (Path(left).stat().st_size == Path(right).stat().st_size
                    and Path(left).read_bytes() == Path(right).read_bytes())
        except OSError:
            return False


class _Inject:
    """注入桩：只记调用顺序，真注入绝不发生。"""

    def __init__(self, *, pid: int = 4321, module_ready: bool = True,
                 already_loaded: bool = False, raise_on_inject: str = "",
                 process_alive: bool = True, modules_readable: bool = True,
                 window_ready: bool = False) -> None:
        self.calls: list[str] = []
        self._pid = pid
        self._module_ready = module_ready
        self._already = already_loaded
        self._raise = raise_on_inject
        self._alive = process_alive
        self._readable = modules_readable
        self._window_ready = window_ready

    def find_process_id(self, process_name: str) -> int:
        return self._pid

    def process_alive(self, pid: int) -> bool:
        return self._alive

    def loaded_modules(self, pid: int) -> list[str]:
        return ["GameAssembly.dll"] if self._module_ready else []

    def modules_readable(self, pid: int) -> bool:
        return self._readable

    def inject_dll(self, pid: int, dll_path: Any) -> None:
        self.calls.append("inject")
        if self._raise:
            raise RuntimeError(self._raise)

    def wait_for_process(self, process_name: str, timeout: float,
                         interval: float = 0.5) -> int:
        self.calls.append("process")
        return self._pid

    def wait_for_module(self, pid: int, module_name: str, timeout: float,
                        interval: float = 0.5) -> bool:
        self.calls.append("module")
        return self._module_ready

    def il2cpp_ready(self, pid: int) -> bool:
        return self._module_ready if self._readable else self._window_ready

    def wait_for_il2cpp(self, pid: int, timeout: float,
                        interval: float = 0.5) -> bool:
        self.calls.append("il2cpp")
        return self._module_ready if self._readable else self._window_ready

    def is_module_loaded(self, pid: int, module_name: str) -> bool:
        return self._already


class _Originals:
    def __init__(self, ok: bool = False) -> None:
        self._ok = ok

    def download_official(self, config: Any, name: str, log: Any = None) -> dict[str, Any]:
        return {"ok": self._ok, "message": "" if self._ok else "no network"}


class _Observe:
    """留痕桩：只记下"记了哪些时间线"，不碰 runtime。"""

    def __init__(self) -> None:
        self.events: list[tuple[str, str]] = []

    def record_timeline(self, config: Any, phase: str, note: str = "") -> None:
        self.events.append((phase, note))


def _ports(tmp_path: Path, game: Path, *, assets: Path | None = None,
           inject: _Inject | None = None, originals: _Originals | None = None) -> SbmPorts:
    ports = SbmPorts()
    ports.layout = _Layout(tmp_path, game)
    ports.payload = _Payload(assets if assets is not None else tmp_path / "assets")
    ports.inject = inject if inject is not None else _Inject()
    ports.originals = originals if originals is not None else _Originals()
    ports.observe = _Observe()
    return ports


def _assets(tmp_path: Path, **files: bytes) -> Path:
    root = tmp_path / "assets" / "secondary_motion"
    for relative, payload in files.items():
        target = root.joinpath(*relative.split("__"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
    return tmp_path / "assets"


# ─────────────────────────── 部署 ───────────────────────────
def test_deploy_writes_plugin_when_missing(tmp_path, game):
    assets = _assets(tmp_path, plugin__sbm_dll=b"")     # 占位，下面覆盖真实文件名
    src = assets / "secondary_motion" / "plugin" / "sbm.dll"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(b"NEW")
    result = uc_deploy.deploy(_ports(tmp_path, game, assets=assets), CONFIG)
    assert result["ok"] and result["changed"]
    assert (game / "plugin" / "sbm.dll").read_bytes() == b"NEW"


def test_deploy_does_not_rewrite_identical_file(tmp_path, game):
    """内容一致 ⇒ 一个字都不写（不要每次启动都重写、都堆备份）。"""
    (game / "plugin" / "sbm.dll").write_bytes(b"SAME")
    assets = tmp_path / "assets"
    src = assets / "secondary_motion" / "plugin" / "sbm.dll"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"SAME")
    result = uc_deploy.deploy(_ports(tmp_path, game, assets=assets), CONFIG)
    assert result["ok"] and not result["changed"]
    assert not list((game / "plugin").glob("sbm.dll.bak*")), "不该产生备份"


def test_deploy_replaces_with_unique_backup(tmp_path, game):
    """内容不同 ⇒ 备份旧的（名字唯一、只增不删）再换新的。"""
    (game / "plugin" / "sbm.dll").write_bytes(b"OLD")
    assets = tmp_path / "assets"
    src = assets / "secondary_motion" / "plugin" / "sbm.dll"
    src.parent.mkdir(parents=True)
    src.write_bytes(b"NEW")
    uc_deploy.deploy(_ports(tmp_path, game, assets=assets), CONFIG)
    uc_deploy.deploy(_ports(tmp_path, game, assets=assets), CONFIG)   # 再来一次不该再堆备份
    backups = sorted(p.read_bytes() for p in (game / "plugin").glob("sbm.dll.bak*"))
    assert backups == [b"OLD"]
    assert (game / "plugin" / "sbm.dll").read_bytes() == b"NEW"


def test_deploy_reports_missing_source(tmp_path, game):
    result = uc_deploy.deploy(_ports(tmp_path, game, assets=tmp_path / "empty"), CONFIG)
    assert result["ok"] is False and "找不到 sbm.dll 注入源" in result["message"]


def test_deploy_copies_the_in_process_bridge_alongside_sbm(tmp_path, game):
    assets = _assets(tmp_path)
    plugin_src = assets / "secondary_motion" / "plugin"
    plugin_src.mkdir(parents=True, exist_ok=True)
    (plugin_src / "sbm.dll").write_bytes(b"SBM")
    (plugin_src / "sbm_bootstrap.dll").write_bytes(b"BRIDGE")
    result = uc_deploy.deploy(_ports(tmp_path, game, assets=assets), CONFIG)
    assert result["ok"] and result["changed"]
    assert (game / "plugin" / "sbm_bootstrap.dll").read_bytes() == b"BRIDGE"


# ─────────────────────────── 插件数据 ───────────────────────────
def test_plugin_data_only_fills_missing_and_keeps_user_tuning(tmp_path, game):
    """只补缺失的关键文件：已有那份（用户调过）**原样保留**。"""
    data_dir = game / "SecondaryMotion"
    (data_dir / "data").mkdir(parents=True)
    tuned = b'{"characters":{"mine":{"amplitude":9}}}'
    (data_dir / "data" / "characters.default.json").write_bytes(tuned)
    assets = tmp_path / "assets"
    src = assets / "secondary_motion" / "data" / "characters.default.json"
    src.parent.mkdir(parents=True)
    src.write_bytes(b'{"characters":{}}')
    uc_data.ensure_plugin_data(_ports(tmp_path, game, assets=assets), CONFIG)
    assert (data_dir / "data" / "characters.default.json").read_bytes() == tuned


def test_plugin_data_enables_runtime_config(tmp_path, game):
    """`runtime/config.json` 里 enabled=false ⇒ 必须纠正成 true（否则管理器与插件都不工作）。"""
    data_dir = game / "SecondaryMotion"
    (data_dir / "runtime").mkdir(parents=True)
    (data_dir / "runtime" / "config.json").write_text('{"enabled": false}', encoding="utf-8")
    ports = _ports(tmp_path, game, assets=tmp_path / "empty")
    uc_data.ensure_plugin_data(ports, CONFIG)
    payload = ports.files.read_json(data_dir / "runtime" / "config.json")
    assert payload["enabled"] is True and payload["active_preset"] == "Default"


# ─────────────────────────── 注入顺序 ───────────────────────────
def test_inject_waits_for_il2cpp_then_injects(tmp_path, game):
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject()
    ports = _ports(tmp_path, game, inject=inject,
                   assets=tmp_path / "empty")
    ports.state = _StateHOOKS()
    outcome = uc_inject.run(ports, CONFIG, process_timeout=1, module_timeout=1, status_timeout=1)
    assert inject.calls == ["process", "il2cpp", "inject"], inject.calls
    assert outcome.ok is True and outcome.result == uc_models.RESULT_OK


def test_inject_with_bridge_waits_for_plugin_status_instead_of_remote_inject(tmp_path, game):
    """有进程内桥时绝不再做外部远程注入（反作弊会拒 VirtualAllocEx），只等插件自报状态。"""
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    (game / "plugin" / "sbm_bootstrap.dll").write_bytes(b"BRIDGE")
    inject = _Inject(module_ready=False, modules_readable=False)
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    ports.state = _StateHOOKS()
    outcome = uc_inject.run(ports, CONFIG, process_timeout=1, module_timeout=1, status_timeout=1)
    assert inject.calls == ["process"], inject.calls
    assert outcome.ok is True and outcome.result == uc_models.RESULT_OK
    assert outcome.plugin_status == "HOOKS_INSTALLED"


class _StateHOOKS:
    """插件自报 HOOKS_INSTALLED 的状态桩（其余转调真接口层）。"""

    def __init__(self) -> None:
        from endfieldmodcontroller.sbm import state as real

        self._real = real

    def plugin_runtime(self, game: Any) -> dict[str, Any]:
        return {"status": "HOOKS_INSTALLED"}

    def log_tail(self, game: Any, lines: int = 6) -> list[str]:
        return []

    def read_version(self, root: Any) -> str:
        return self._real.read_version(root)

    def pack_version(self, tool_dir: Any) -> str:
        return self._real.pack_version(tool_dir)

    def version_from_name(self, name: str) -> str:
        return self._real.version_from_name(name)

    def read_json(self, path: Any) -> dict[str, Any]:
        return self._real.read_json(path)

    def write_json(self, path: Any, payload: Any) -> None:
        return self._real.write_json(path, payload)

    def write_version(self, tool: Any, version: str) -> None:
        return self._real.write_version(tool, version)


def test_inject_skips_when_already_loaded(tmp_path, game):
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject(already_loaded=True)
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    outcome = uc_inject.run(ports, CONFIG, process_timeout=1, module_timeout=1)
    assert "inject" not in inject.calls, inject.calls
    assert outcome.result == uc_models.RESULT_SKIPPED_ALREADY


def test_inject_gives_up_without_il2cpp_without_raising(tmp_path, game):
    """等不到 GameAssembly.dll ⇒ 记失败、**不注入、不抛**（绝不拦启动）。"""
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject(module_ready=False)
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    outcome = uc_inject.run(ports, CONFIG, process_timeout=1, module_timeout=1)
    assert "inject" not in inject.calls, inject.calls
    assert outcome.ok is False and "GameAssembly" in outcome.reason


def test_inject_says_modules_unreadable_instead_of_il2cpp_not_ready(tmp_path, game):
    """读不到进程模块（反作弊）时**不能**写成"IL2CPP 未就绪"（2026-12-13 现场）。

    同一台机器上游戏起来 6 秒后模块枚举就一直返回空：那时游戏早已进主界面，
    真正发生的是"读不到"，写成"插件太早"会把所有人引去查插件。
    """
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject(module_ready=False, modules_readable=False)
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    logs: list[str] = []
    outcome = uc_inject.run(ports, CONFIG, log=logs.append,
                            process_timeout=1, module_timeout=1)
    assert outcome.ok is False
    assert "反作弊" in outcome.reason, outcome.reason
    assert "GameAssembly" not in outcome.reason
    assert any("读不到进程模块" in line for line in logs), logs


def test_inject_falls_back_to_the_window_when_modules_are_unreadable(tmp_path, game):
    """读不到模块、但游戏窗口已经出现 ⇒ 照常注入（2026-12-13 乳摇不生效的真因）。

    反作弊接管后模块枚举一直是空的；这不是"IL2CPP 没就绪"，等下去只会永远不注入 ——
    用户的乳摇就一直是"开了没效果"。
    """
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject(module_ready=False, modules_readable=False, window_ready=True)
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    ports.state = _StateHOOKS()
    outcome = uc_inject.run(ports, CONFIG, process_timeout=1, module_timeout=1, status_timeout=1)
    assert "inject" in inject.calls, inject.calls
    assert outcome.ok is True, outcome


def test_inject_says_process_gone_when_game_died_during_launch(tmp_path, game):
    """游戏在等 GameAssembly.dll 期间被结束（ACE 反作弊）⇒ 要如实写"进程已退出"。

    2026-12-13 现场：等 180 秒后只留一句"IL2CPP 未就绪"，反馈方与维护者都先去查插件，
    而真因是进程在启动阶段就没了。
    """
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject(module_ready=False, process_alive=False)
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    logs: list[str] = []
    outcome = uc_inject.run(ports, CONFIG, log=logs.append,
                            process_timeout=1, module_timeout=1)
    assert outcome.ok is False and "启动阶段" in outcome.reason, outcome.reason
    assert any("已经退出" in line for line in logs), logs


def test_inject_records_failure_instead_of_raising(tmp_path, game):
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    inject = _Inject(raise_on_inject="OpenProcess failed")
    ports = _ports(tmp_path, game, inject=inject, assets=tmp_path / "empty")
    outcome = uc_inject.run(ports, CONFIG, process_timeout=1, module_timeout=1)
    assert outcome.ok is False and outcome.result == uc_models.RESULT_FAILED
    assert "OpenProcess failed" in outcome.reason


# ─────────────────────────── 卸载护栏 ───────────────────────────
def test_remove_keeps_loader_when_other_plugins_exist(tmp_path, game):
    (game / "plugin" / "poser.dll").write_bytes(b"POSER")
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    (game / "d3dcompiler_47.dll").write_bytes(b"[LOADER] started" + b"x" * 100)
    result = uc_remove.remove(_ports(tmp_path, game, assets=tmp_path / "empty"), CONFIG)
    assert (game / "plugin" / "poser.dll").is_file(), "不能动别人的插件"
    assert not (game / "plugin" / "sbm.dll").is_file(), "sbm 自己的 dll 仍要卸掉"
    assert (game / "d3dcompiler_47.dll").is_file(), "plugin 里还有别的插件时必须保留 loader"
    assert any("保留 loader" in a for a in result["actions"]), result["actions"]


def test_remove_keeps_proxy_when_no_original_available(tmp_path, game):
    """缺原版、CDN 也取不回 ⇒ **保留注入不动**（删了游戏可能起不来）。"""
    (game / "d3dcompiler_47.dll").write_bytes(b"[LOADER] started" + b"x" * 100)
    ports = _ports(tmp_path, game, assets=tmp_path / "empty", originals=_Originals(False))
    result = uc_remove.remove(ports, CONFIG)
    assert (game / "d3dcompiler_47.dll").is_file()
    assert result["warnings"]


# ─────────────────────────── 三级文案 ───────────────────────────
def test_describe_status_is_three_level_and_honest():
    failed = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=uc_models.InjectionOutcome(False, uc_models.RESULT_FAILED, "OpenProcess failed"),
        plugin=None)
    assert failed[0] is False and "注入失败" in failed[1]
    disabled = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=uc_models.InjectionOutcome(True, uc_models.RESULT_DISABLED_SAFE),
        plugin=uc_models.PluginState(status=uc_models.STATUS_DISABLED))
    assert disabled[0] is False and "DISABLED_SAFE" in disabled[1]
    hooks = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True,
        outcome=uc_models.InjectionOutcome(True, uc_models.RESULT_OK,
                                           plugin_status=uc_models.STATUS_HOOKS),
        plugin=uc_models.PluginState(status=uc_models.STATUS_HOOKS))
    assert hooks[0] is True and "HOOKS_INSTALLED" in hooks[1]
    off = uc_models.describe_status(switch_on=False, dll_present=True, data_ready=True,
                                    outcome=None, plugin=None)
    assert off[0] is True and "关闭" in off[1]


# ─────────────── 上一局的注入结果不许当成"这一次"（2026-12-13 现场）───────────────


def _ready_game(game: Path) -> None:
    (game / "plugin" / "sbm.dll").write_bytes(b"SBM")
    data = game / "SecondaryMotion" / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "characters.default.json").write_text("{}", encoding="utf-8")


def _write_last_outcome(ports: Any) -> None:
    ports.files.write_json(ports.layout.state_path(CONFIG), {
        "ok": False, "result": "failed",
        "reason": "等不到 GameAssembly.dll（IL2CPP 未就绪）",
        "pid": 4321, "injected_at": "2026-12-13 20:17:38",
    })


def test_describe_ignores_an_outcome_from_a_session_that_is_gone(tmp_path, game):
    """游戏早已退出 ⇒ 上一局的"注入失败"不能当成这次的结果播报。

    现场：启动自检在游戏**还没启动**时打了一行「注入自检: sbm: 注入失败：等不到
    GameAssembly.dll」—— 那是上一局留下的记录，把用户直接引去查插件。
    """
    from endfieldmodcontroller.usecases.sbm import status as uc_status

    _ready_game(game)
    ports = _ports(tmp_path, game, assets=tmp_path / "empty",
                   inject=_Inject(process_alive=False))
    _write_last_outcome(ports)
    verdict = uc_status.describe(ports, CONFIG)
    assert "GameAssembly" not in verdict["message"], verdict["message"]
    assert verdict["actions"] == [], verdict["actions"]


def test_describe_keeps_the_outcome_while_that_process_is_running(tmp_path, game):
    """进程还在跑 ⇒ 那就是这一次的结果，照实说。"""
    from endfieldmodcontroller.usecases.sbm import status as uc_status

    _ready_game(game)
    ports = _ports(tmp_path, game, assets=tmp_path / "empty",
                   inject=_Inject(process_alive=True))
    _write_last_outcome(ports)
    verdict = uc_status.describe(ports, CONFIG)
    assert "GameAssembly" in verdict["message"], verdict["message"]
    assert verdict["actions"], "这一次的失败要能在自检里看到"


# ─────────────────────── 打开管理器前补数据（2026-12-13 反馈）───────────────────────


class _ManagerLayout(_Layout):
    """带"工具目录 + 管理器 exe"的布局桩（管理器自己在工具目录下）。"""

    def __init__(self, tmp: Path, game: Path, tool: Path) -> None:
        super().__init__(tmp, game)
        self._tool = tool

    def tool_dir(self, config: Any) -> Any:
        return self._tool

    def manager_exe(self, config: Any) -> Any:
        return self._tool / "SecondaryMotion" / "SecondaryMotion.Manager.exe"


class _Processes:
    def __init__(self) -> None:
        self.launched: list[str] = []

    def spawn_detached(self, exe: Any) -> None:
        self.launched.append(str(exe))

    def start_background(self, worker: Any) -> None:
        worker()

    def sleep(self, seconds: float) -> None:
        return None


def test_launch_manager_fills_both_data_roots(tmp_path, game):
    """管理器与插件读的是**两处**数据根，打开管理器前两处都要补齐。

    现场（2026-12-13）：点「启动乳摇管理器」后，管理器里被要求"选游戏文件夹" ——
    只补了游戏目录那份，管理器默认指的 <工具>/SecondaryMotion 还是空的。
    """
    from endfieldmodcontroller.usecases.sbm import manager as uc_manager

    tool = tmp_path / "secondary_motion"
    (tool / "SecondaryMotion").mkdir(parents=True)
    (tool / "SecondaryMotion" / "SecondaryMotion.Manager.exe").write_bytes(b"MZ")
    assets = tmp_path / "assets"
    source = assets / "secondary_motion" / "data" / "characters.default.json"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"{}")
    ports = _ports(tmp_path, game, assets=assets)
    ports.layout = _ManagerLayout(tmp_path, game, tool)
    processes = _Processes()
    ports.processes = processes
    result = uc_manager.launch(ports, CONFIG)
    assert result["ok"] is True and processes.launched, result
    assert (game / "SecondaryMotion" / "data" / "characters.default.json").is_file(), "插件读的那份"
    assert (tool / "SecondaryMotion" / "data" / "characters.default.json").is_file(), "管理器指的那份"


# ─────────────── DISABLED_SAFE 的原因要看插件日志（2026-12-13 现场）───────────────


def test_disabled_safe_reason_follows_the_plugin_log():
    """原因要看插件自己写的日志，别一律说"注入太早"。

    现场 `plugin/sbm_log.txt`：`[CFG] runtime/config.json missing/unreadable:
    <游戏目录>/SecondaryMotion/runtime/config.json` —— 数据根不对，重进游戏也不会变。
    """
    tail = [
        "[PLUGIN] === secondary motion v1 startup ===",
        "[OK] IL2CPP API resolved",
        "[CFG] runtime/config.json missing/unreadable: D:/game/SecondaryMotion/runtime/config.json",
        "[PLUGIN] FAIL: initial config invalid -> DISABLED_SAFE",
    ]
    cfg_plugin = uc_models.PluginState(data_ready=True, status="DISABLED_SAFE", log_tail=tail)
    ok, message = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True, outcome=None, plugin=cfg_plugin)
    assert ok is False
    assert "读不到自己的配置" in message and "数据根" in message, message
    assert "还没有 GameAssembly" not in message
    # 日志里没有配置线索 ⇒ 仍然给"IL2CPP 太早"这条老解释（别丢掉真正的那种现场）
    early = uc_models.PluginState(data_ready=True, status="DISABLED_SAFE",
                                  log_tail=["[PLUGIN] FAIL: IL2CPP not ready"])
    ok2, message2 = uc_models.describe_status(
        switch_on=True, dll_present=True, data_ready=True, outcome=None, plugin=early)
    assert ok2 is False and "GameAssembly" in message2, message2
