# SPDX-License-Identifier: AGPL-3.0-only
"""证据摘要·XXMI 侧：注入链配置、它自己的注入现场、EFMI 关键字段。"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .ports import Ports

_EXE_PATH = re.compile(r"exe_path=WindowsPath\('([^']+)'\)")
_WORK_DIR = re.compile(r"work_dir=WindowsPath\('([^']*)'\)")
_INJECTED = re.compile(r"Successfully injected DLL to process (\S+) \(PID: (\d+)\): (.+)")
_INJECT_FAILED = re.compile(r"注入额外库 (.+?) 失败")
_STOPPED = re.compile(r"Stopping process:")


def xxmi_importer_fields(ports: Ports, config: Any) -> dict[str, Any]:
    """XXMI 配置里 EFMI 段的**关键字段**（`game_folder` 一族决定"XXMI 认为游戏在哪"）。"""
    launcher = config.xxmi_launcher_path
    if launcher is None:
        return {}
    config_path = ports.observe.xxmi_config_path(launcher)
    if config_path is None or not ports.files.is_file(config_path):
        return {}
    data = ports.files.read_json(config_path)
    if not isinstance(data, dict):
        return {}
    importer = ((data.get("Importers") or {}).get("EFMI") or {}).get("Importer") or {}
    return dict(importer)


def xxmi_summary(ports: Ports, config: Any) -> list[str]:
    """XXMI 注入链摘要（**不含任何密钥内容**，只看配置写没写对、签名在不在）。

    为什么要有（2026-09-30）：反馈者用**外部 XXMI** 时报"DLSS5 / 第一人称没注入进去"，
    而诊断包里没有任何 XXMI 信息 —— 只能来回问他、没法定位。这里把关键字段一次收齐：
    `active_importer` 是不是 EFMI（写错 importer 等于白写）、`extra_libraries` 里实际列了
    哪些 DLL、文件在不在、`extra_libraries_signature` 与 `Security.user_signature` 的**长度**
    （签名无效时 XXMI 会弹 Reset 并把注入列表清空 —— 这是"看着配好了却没注入"最常见的原因）。
    """
    lines = ["", "-- XXMI 注入链摘要（DLSS5 / ReShade 没生效时先看这里）--"]
    launcher_path = config.xxmi_launcher_path
    lines.append(f"XXMI Launcher  : {launcher_path or '(未配置)'}")
    if launcher_path is None:
        return lines
    config_path = ports.observe.xxmi_config_path(launcher_path)
    lines.append(f"Config.json    : {config_path or '(找不到 —— XXMI 还没首次运行过？)'}")
    if config_path is None or not ports.files.is_file(config_path):
        return lines
    data = ports.files.read_json(config_path)
    if not isinstance(data, dict):
        lines.append("读取失败       : 不是合法 JSON")
        return lines
    # ⚠️ 段名是 **`Launcher`**（XXMI 的 `config_version` 2.2.x 实测），不是 `Config`。
    #    2026-10-02 由反馈者诊断包定位：读错段会让这一行**永远**打印 `active_importer: None`
    #    / `enabled_importers: None` —— 本机正常环境（`Launcher.active_importer == 'EFMI'`）
    #    也一样是 None，等于每次排查都被自己的摘要带偏。（`Config` 只作为老版兜底。）
    section = data.get("Launcher") or data.get("Config") or {}
    lines.append(f"active_importer   : {section.get('active_importer')!r}")
    lines.append(f"enabled_importers : {section.get('enabled_importers')!r}")
    importers = data.get("Importers") or {}
    lines.append(f"Importers 段      : {sorted(importers.keys())}")
    importer = ((importers.get("EFMI") or {}).get("Importer") or {})
    libs = [item.strip() for item in str(importer.get("extra_libraries") or "").splitlines()
            if item.strip()]
    # ★★ **`importer_folder` 必须单独报**（2026-10-07，lzh18 现场）：
    #    它决定 **XXMI 自己去注入哪份 `d3d11.dll`**（`<importer_folder>\d3d11.dll`），
    #    以及它在哪找 `d3dx.ini`。指向 Mod 库时 XXMI 会注入库里的同名 dll，
    #    而注入库那边列的是另一条路径的 loader ⇒ **两份 loader 同时进进程**
    #    ⇒ 游戏在创建 D3D11 设备时崩（`0xC0000005`）。以前这一项在包里完全没有，
    #    只能靠"库里那个 dll"这类旁证去猜（v1.0.10 / v1.0.29 两次都只修了"我们列哪份"）。
    folder_raw = str(importer.get("importer_folder") or "")
    lines.append(f"EFMI.importer_folder = {folder_raw!r}")
    if folder_raw.strip():
        try:
            state = ports.observe.xxmi_importer_folder(config)
            folder = state.get("path")
            root = state.get("root")
            lines.append(f"    解析后目录     : {folder}")
            lines.append(f"    里面有 d3d11.dll: {'是' if state.get('has_loader') else '**否**'}"
                         f"    d3dx.ini: {'是' if state.get('has_d3dx_ini') else '**否**'}"
                         "（EFMI 运行目录应当有 d3dx.ini）")
            lines.append(f"    在这个 XXMI 目录内: {'是' if state.get('in_xxmi_tree') else '**否**'}"
                         f"（XXMI 根 = {root}）")
            foreign = ports.observe.xxmi_foreign_loader(config)
            if foreign is not None:
                ours = ports.observe.active_efmi_loader(config)
                same = False
                try:
                    same = ours is not None and Path(ours).resolve() == Path(foreign).resolve()
                except OSError:
                    same = False
                lines.append(f"    ⚠ XXMI 自己会注入 `{foreign}`（不在这个 XXMI 里），"
                             f"注入库列的是 `{ours}` ⇒ "
                             + ("**同一份（会被去重，正常）**" if same
                                else "**不是同一份 ⇒ 进程里会有两份 d3d11 loader，"
                                     "游戏会在创建 D3D11 设备时崩（0xC0000005）**"))
        except Exception as exc:  # noqa: BLE001 - 取证不能反噬主流程
            lines.append(f"    （解析失败: {exc}）")
    lines.append(f"EFMI.extra_libraries_enabled = {importer.get('extra_libraries_enabled')!r}")
    lines.append(f"EFMI.extra_libraries（{len(libs)} 条）:")
    for lib in libs:
        lines.append(f"    {'存在' if ports.files.is_file(lib) else '**文件不存在**'}  {lib}")
    lines.append(f"extra_libraries_signature 长度 = {len(str(importer.get('extra_libraries_signature') or ''))}")
    lines.append(f"Security.user_signature 长度   = {len(str((data.get('Security') or {}).get('user_signature') or ''))}")
    security_dir = Path(config_path).parent / "Resources" / "Security"
    for name in ("private_key.der", "public_key.der"):
        lines.append(f"{name}: {'存在' if ports.files.is_file(security_dir / name) else '缺失'}")
    return lines


def xxmi_injection_summary(ports: Ports, config: Any, *, tail_lines: int = 4000,
                           keep: int = 6) -> list[str]:
    """XXMI 自己的注入现场（**解析成字段**，不是把 200 KB 日志原样塞进包）。

    为什么要有（2026-10-04 反馈者现场）：他报"ReShade 没注入"，而 XXMI 的日志里明明白白写着
    `Successfully injected DLL to process Endfield.exe (PID: 2632): E:\\新建文件夹\\d3d12.dll`
    —— 注入**确实发生了**，只是注入的是"另一个目录的那份 d3d12.dll"；同一份日志还记了
    `work_dir=E:/新建文件夹/Arknights Endfield`（游戏目录的真相）和一连串 `Stopping process`
    （"游戏被反复结束"）。这几条以前全靠人肉翻 208 KB 原始日志，等于没有判据。
    """
    lines = ["", "-- XXMI 注入现场（它才是真正启动游戏、注入 dll 的那一环）--"]
    launcher = config.xxmi_launcher_path
    if launcher is None:
        lines.append("（未配置 XXMI Launcher）")
        return lines
    root = Path(launcher).parent.parent.parent
    log = root / "XXMI Launcher Log.txt"
    if not ports.files.is_file(log):
        lines.append(f"（没有 {log}）")
        return lines
    text = ports.files.read_text(log)
    if not text and ports.files.size(log) > 0:
        lines.append(f"读取失败 {log}")
        return lines
    rows = text.splitlines()[-tail_lines:]
    starts: list[tuple[str, str]] = []
    injected: list[str] = []
    failures: list[str] = []
    stops = 0
    errors: list[str] = []
    for row in rows:
        if "Starting process:" in row:
            exe = _EXE_PATH.search(row)
            work = _WORK_DIR.search(row)
            starts.append((exe.group(1) if exe else "?", work.group(1) if work else "?"))
        match = _INJECTED.search(row)
        if match:
            injected.append(f"{match.group(1)} (PID {match.group(2)}) ← {match.group(3).strip()}")
            continue
        if _STOPPED.search(row):
            stops += 1
        failed = _INJECT_FAILED.search(row)
        if failed:
            failures.append(failed.group(1).strip())
        if " ERROR " in row:
            message = row.split(" ERROR ", 1)[1].strip()
            if message and message not in errors:
                errors.append(message[:200])
    lines.append(f"日志: {log}（解析尾部 {len(rows)} 行）")
    lines.append(f"窗口内统计：启动 {len(starts)} 次 / 成功注入 {len(injected)} 次 / "
                 f"Stopping process {stops} 次 / 注入失败 {len(failures)} 次")
    for exe, work in starts[-keep:]:
        lines.append(f"    启动 : exe={exe}  work_dir={work}")
    for row in injected[-keep * 2:]:
        lines.append(f"    注入 : {row}")
    for row in failures[-keep:]:
        lines.append(f"    !! 注入失败: {row}")
    if errors:
        lines.append("    XXMI 自己报的错（去重，最多 5 条）:")
        for row in errors[:5]:
            lines.append(f"      {row}")
    return lines
