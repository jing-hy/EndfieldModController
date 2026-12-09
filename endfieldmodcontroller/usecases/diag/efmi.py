# SPDX-License-Identifier: AGPL-3.0-only
"""EFMI / 3DMigoto 状态采集：staged 的 Mods / controller / probe 到底有没有进游戏。

⚠️ **2026-10-04 重写**（issue #13 缺陷一 + 二；同一天另一位反馈者的包里原地复现）：
  * **路径以 config 解析结果为准**，`loader` 推导只作兜底；调用方传进来的路径算
    **额外候选**，不再覆盖 config 的结论 —— 原来传的是 `loader_dir/Mods`，而那位反馈者的
    `migoto_loader` 指向的是**另一套 3DMigoto**（`D:\\d3dxSkinManage\\…\\work`），
    于是包里报出一串 `exists=False` 误报，真实 staging 在 `…\\XXMI Launcher\\EFMI\\Mods`。
  * **两侧都探**：EFMI 侧与 loader 侧各报一条（谁在、谁不在，一眼看清）。
  * **三路独立兜底**：user ini / staging / loader 日志互不牵连；任何一路抛异常都不会
    吃掉另外两路（原来整个函数体一个 `try`，一处 `iterdir()` 就把后面的采集全吞了）。
  * **目录不存在不是异常，而是一条结论**（"这条链本来就没部署"）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import clocks
from .collect import is_fresh
from .events import log_event, log_exception
from .ports import Ports

#: user ini 里"控制器往游戏里写过东西"的痕迹（面板状态 / probe / controller 标记）。
_INI_TOKENS = ("mc_probe", "mc_controller_loaded", "mc_last_wire", "mc_last_value", "mc_state_")
#: loader 的 `d3d11_log.txt` 里我们关心的记号。
_D3D11_TOKENS = ("MC_Probe", "mc_probe", "mc_controller", "EndfieldModControllerManaged",
                 "MC_Controller")
#: 只读尾部 2 MB：这份日志常有十几 MB，而"我们关心的 Mod 有没有被加载"在最近的记录里就能看出来。
_D3D11_TAIL_BYTES = 2 * 1024 * 1024


def _dedupe(items: list[tuple[str, Path]]) -> list[tuple[str, Path]]:
    seen: set[str] = set()
    out: list[tuple[str, Path]] = []
    for label, path in items:
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        out.append((label, path))
    return out


def log_efmi_state(ports: Ports, config: Any, *, user_ini_path: Path | None = None,
                   staging_root: Path | None = None) -> None:
    """记录 EFMI / 3DMigoto 到底有没有把 staged 的 Mods / controller / probe 读进去。"""
    probes = ports.files.efmi_probe_paths(config)

    ini_candidates = [("caller", Path(user_ini_path))] if user_ini_path is not None else []
    ini_candidates += list(probes.get("user_ini") or [])
    staging_candidates = [("caller", Path(staging_root))] if staging_root is not None else []
    staging_candidates += list(probes.get("staging") or [])

    def _step(name: str, func: Callable[[], None]) -> None:
        try:
            func()
        except Exception as exc:  # noqa: BLE001
            log_exception(ports, config, f"EFMI 状态采集失败: {name}", exc, category="efmi")

    # ---- ① user ini（谁写进去了什么：面板状态、probe、controller 标记）----
    for label, path in _dedupe(ini_candidates):
        def _read_ini(path: Path = path, label: str = label) -> None:
            if not ports.files.is_file(path):
                log_event(ports, config, "EFMI user ini missing", category="efmi", source=label,
                          path=path,
                          note="这条路径没有这个文件（见同批其它候选行，不要据此判定 EFMI 没部署）")
                return
            text = ports.files.read_text(path)
            if not text and ports.files.size(path) > 0:
                log_event(ports, config, "EFMI user ini 读取失败", level="WARN", category="efmi",
                          source=label, path=path, error="读不出内容")
                return
            log_event(ports, config, "EFMI user ini 命中", category="efmi", source=label,
                      path=path, size=ports.files.size(path))
            hits = 0
            for line in text.splitlines():
                lowered = line.lower()
                if any(token in lowered for token in _INI_TOKENS):
                    log_event(ports, config, "EFMI user ini state", category="efmi",
                              source=label, line=line)
                    hits += 1
                    if hits >= 60:
                        break
            if not hits:
                log_event(ports, config, "EFMI user ini 里没有任何 mc_* 状态",
                          level="WARN", category="efmi", source=label, path=path,
                          note="面板/控制器没往这份 ini 写过东西 —— 要么游戏里没按过面板，"
                               "要么游戏读的是**另一份** ini")

        _step(f"user ini {label}", _read_ini)

    # ---- ② staging（staged 的 Mods / probe / controller 到底在不在）----
    for label, root in _dedupe(staging_candidates):
        def _read_staging(root: Path = root, label: str = label) -> None:
            if not ports.files.is_dir(root):
                log_event(ports, config, "staged Mods 目录不存在（不是报错，是这条链本来就没部署）",
                          level="WARN", category="efmi", source=label, path=root)
                return
            managed = root / "EndfieldModControllerManaged"
            probe = root / "MC_Probe.ini"
            controller = root / "MC_Controller" / "controller.ini"
            log_event(ports, config, "staged metadata root", category="efmi", source=label,
                      path=managed, exists=ports.files.is_dir(managed))
            log_event(ports, config, "staged probe", category="efmi", source=label,
                      path=probe, exists=ports.files.is_file(probe))
            log_event(ports, config, "staged controller", category="efmi", source=label,
                      path=controller, exists=ports.files.is_file(controller))
            active_dirs = [item["name"] for item in ports.files.entries(root)
                           if item.get("is_dir") and str(item.get("name", "")).startswith("MC_")]
            ini_count = sum(1 for p in ports.files.files_under(root)
                            if Path(p).suffix.lower() == ".ini")
            log_event(ports, config, "staged inventory", category="efmi", source=label,
                      mod_dirs=len(active_dirs), ini_files=ini_count,
                      sample=", ".join(sorted(active_dirs)[:12]))

        _step(f"staging {label}", _read_staging)

    # ---- ③ loader 侧日志（含"这份日志是不是本次运行写的"）----
    loader_dir = probes.get("loader_dir")
    if loader_dir is not None:
        def _read_loader_debug() -> None:
            debug = Path(loader_dir) / "loader_debug.log"
            if not ports.files.is_file(debug):
                return
            lines = ports.files.read_text(debug).splitlines()
            for line in lines[-120:]:
                log_event(ports, config, "loader debug", category="efmi", line=line)

        def _read_loader_d3d11() -> None:
            log = Path(loader_dir) / "d3d11_log.txt"
            if not ports.files.is_file(log):
                return
            size = ports.files.size(log)
            mtime = ports.files.mtime(log)
            log_event(ports, config, "loader d3d11_log", category="efmi", path=log, size=size,
                      mtime=clocks.iso(mtime), fresh=is_fresh(mtime))
            text = ports.files.tail_text(log, _D3D11_TAIL_BYTES)
            for token in ("MC_Probe", "mc_probe", "mc_controller", "EndfieldModControllerManaged",
                          "MC_Controller"):
                count = text.count(token)
                if count:
                    log_event(ports, config, "loader d3d11_log token", category="efmi",
                              token=token, count=count)
            shown = 0
            for line in text.splitlines():
                if any(token in line for token in ("mc_probe", "mc_controller", "MC_Probe",
                                                   "MC_Controller", "EndfieldModControllerManaged")):
                    log_event(ports, config, "loader d3d11_log line", category="efmi",
                              line=line[:500])
                    shown += 1
                    if shown >= 40:
                        break
            if not shown:
                log_event(ports, config, "loader d3d11_log 里没有控制器铺的 Mod 的任何痕迹",
                          level="WARN", category="efmi", path=log,
                          note="要么游戏读的不是这个 loader 的 Mods，要么控制器铺的 Mod 没进游戏")

        _step("loader_debug", _read_loader_debug)
        _step("loader d3d11_log", _read_loader_d3d11)
