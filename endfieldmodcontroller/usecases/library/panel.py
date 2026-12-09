# SPDX-License-Identifier: AGPL-3.0-only
"""面板遥控：把「切到下一档」注入**Mod 自己的（staging）ini**，controller.ini 只负责呼叫。

为什么要注入到 Mod 那边（2026-10-02 实测定案）：`[CommandList]` 里的变量赋值只认
本 ini 声明过的 `$name`；带路径的跨命名空间引用会被**静默丢弃**。而跨命名空间
**调用命令列表**是支持的 ⇒ 所以"改 Mod 变量"必须发生在 Mod 自己的命名空间里。

⚠️ `MC_Panel<n>` 段名与 `reshade_addon/src/*.cpp` 是**双端契约**，两边一起改。
"""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

from ...mods.constants import PANEL_LIST_PREFIX, _PANEL_BEGIN, _PANEL_END
from ...mods.ini_parse import _CONDITION_EQ_RE, namespaced_section_reference
from ...mods.text import normalized_var_name
from .models import Action
from .ports import Ports

def panel_list_section(wire_id: int) -> str:
    return f"CommandList{PANEL_LIST_PREFIX}{wire_id}"


def _short_var_of(target: str, ini_namespace: str) -> str | None:
    """绝对变量引用 → **本 ini 命名空间里的短名**（`$\\mods\\mc_x\\0.ini\\coat` → `coat`）。

    命名空间与本 ini 不一致时返回 None（那种引用写短名会指到别的变量上）。
    """
    name = target.strip()
    if not name.startswith("$"):
        return None
    if not name.startswith("$\\"):
        return name[1:]
    body = name[2:]
    ns, _, short = body.rpartition("\\")
    if not short:
        return None
    if normalized_var_name(ns) != normalized_var_name(ini_namespace.strip("\\")):
        return None
    return short


def condition_switches(condition: str, switchable: dict[str, str]) -> list[tuple[str, str]]:
    """从 `condition` 里挑出**需要先设好的**开关（变量, 值）。

    现场（莱万汀 as 2B）：`backSkirt` 的 condition 是
    ``($object_detected == 1) && ($mode == 3)`` —— 当前 `mode=0` 时，面板把 `$backSkirt`
    改对了**游戏里也不会有反应**（那个段根本不参与），用户的手感就是"点了没用"。

    ⇒ 注入段里先把这类"模式开关"设成要求的档位（等同用户手按 ↓ 切好模式、再按 →）。
    只认**本身也是面板上一个可切换变量**的名字（`$mode` ✓；`$object_detected` / `$active1`
    这类 EFMI 内建或每帧复位的运行时状态 ✗ —— 绝不能去写）。
    *switchable* = `{变量名小写: 变量名原样}`（用原样名去写，免得大小写对不上声明）。
    """
    if not condition:
        return []
    found: list[tuple[str, str]] = []
    used: set[str] = set()
    for name, value in _CONDITION_EQ_RE.findall(condition):
        key = name.lower()
        if key in switchable and key not in used:
            used.add(key)
            found.append((switchable[key], value.strip()))
    return found


def next_step_lines(target: str, values: Sequence[str], *, indent: str = "") -> list[str]:
    """让一个 Mod 变量**切到下一档**的 3DMigoto 语句（面板协议第二版的核心）。

    面板只发"哪个动作"，档位由这里算：读当前值 → 写列表里的下一个值（末尾回到第一个）。
    这样面板**不需要知道** Mod 现在在第几档，你在游戏里手按键改过的档位也不会和面板打架。

    * `values` 只有一个值时（复位/命令类动作，例如 `ResetPanel1Pos = 0`）就是"写回它"；
    * 语法只用 `if` / `else if` / `else` + `endif`（3DMigoto **不认 `elif`**）；
    * `else` 兜底：当前值不在列表里（用户手改过、或 Mod 换了版本）→ 回到第一个值。
    """
    if not values:
        return []
    if len(values) == 1:
        return [f"{indent}{target} = {values[0]}"]
    out: list[str] = []
    for index, value in enumerate(values):
        keyword = "if" if index == 0 else "else if"
        out.append(f"{indent}{keyword} {target} == {value}")
        out.append(f"{indent}    {target} = {values[(index + 1) % len(values)]}")
    out.append(f"{indent}else")
    out.append(f"{indent}    {target} = {values[0]}")
    out.append(f"{indent}endif")
    return out


def inject_panel_lists(
    ports: Ports,
    ini_path: Path,
    entries: Sequence[tuple[int, Sequence[tuple[str, Sequence[str]]], Sequence[tuple[str, str]]]],
) -> list[str]:
    """把「切到下一档」的命令列表追加到（**staging 副本**的）Mod ini 末尾。

    **为什么在这里做**（2026-10-02 实测定案）：
      * `[CommandList]` 里的变量赋值**只认本 ini 声明过的 `$name`**；
      * 带路径的跨命名空间引用（`$\\mods\\mc_xxx\\0.ini\\coat = 1`）会被**静默丢弃** ——
        现场证据：同一个段里本命名空间的 `$mc_action_seen = $mc_action_seen + 1` 生效，
        而 11 个 Mod 变量引用**全部无效**（面板点了没反应）；
      * 但**跨命名空间调用命令列表是支持的**（`run = CommandList\\<ns>\\<name>`，
        源码 `ParseRunExplicitCommandList` + `get_namespaced_section_name_lower`）。

    所以"改 Mod 变量"这件事**必须发生在 Mod 自己的命名空间里**：这里把段写进 Mod 的
    （staging）ini（变量用短名 `$coat`），controller.ini 那边只用 `run =` 呼叫它。

    只改 staging 副本，**库原件一个字节都不动**；每轮 staging 都会重新复制，所以不会累积。
    返回注入的段名（供 controller.ini 生成 `run =` 引用）。
    """
    if not entries:
        return []
    try:
        text = ports.ini.read_text(ini_path)
    except OSError:
        return []

    # 防御：同一份 ini 万一被注入过两次，先把上一段摘掉（否则变量/段名重复）
    if _PANEL_BEGIN in text:
        head, _, rest = text.partition(_PANEL_BEGIN)
        _, _, tail = rest.partition(_PANEL_END)
        text = head.rstrip("\n") + "\n" + (tail or "").lstrip("\n")

    body: list[str] = [_PANEL_BEGIN]
    names: list[str] = []
    for wire_id, pairs, presets in entries:
        section = panel_list_section(wire_id)
        names.append(section)
        body.append(f"[{section}]")
        # 先把"模式开关"设好（例如 `$mode = 3`）—— 否则那个部件的段根本不参与，
        # 改了变量游戏里也没反应（用户手感就是"点了没用"）。见 condition_switches。
        for preset_name, preset_value in presets:
            body.append(f"${preset_name} = {preset_value}")
        for short_name, values in pairs:
            body.extend(next_step_lines("$" + short_name, list(values)))
        body.append("")
    body.append(_PANEL_END)

    patched = text.rstrip("\n") + "\n\n" + "\n".join(body) + "\n"
    try:
        ports.files.write_text(ini_path, patched, newline="")
    except OSError:
        return []
    return names


def inject_panel_lists_for_actions(
    ports: Ports, actions: Sequence["Action"], *, library_root: Path | None = None
) -> dict[str, str]:
    """给一组动作注入面板命令列表。

    返回 `{action.id: "CommandList\\<ns>\\MC_Panel<wire>"}`（**只含注入成功的**）——
    controller.ini 用它生成 `run = …`；没在里面的动作，面板点不动（会在日志里说明）。

    ⚠️ **命名空间要用动作自己带的那个**（`parse_mod_actions` 推出来的）：很多 Mod ini
    **没有 `namespace =` 行**，命名空间是从**文件路径**推的（`\\mods\\<目录>\\<文件>`）——
    重新解析 ini 会拿到空值、导致整批被跳过（2026-10-02 踩过）。

    ⚠️ 传了 `library_root` 时会**拒绝写库内文件**（用户的 Mod 库只读是硬红线）。
    """
    by_ini: dict[Path, list[Action]] = {}
    for action in actions:
        if not action.source or action.wire_id <= 0 or not action.targets:
            continue
        by_ini.setdefault(Path(action.source), []).append(action)

    refs: dict[str, str] = {}
    for ini_path, group in by_ini.items():
        if library_root is not None:
            conflict = ports.files.library_conflict(Path(library_root), ini_path)
            if conflict:
                continue                      # 绝不碰用户的 Mod 库
        namespace = (group[0].namespace or "").strip("\\")
        if not namespace:
            continue
        switchable = {(a.var_name or "").lstrip("$").lower(): (a.var_name or "").lstrip("$")
                      for a in actions if a.var_name}
        entries: list[tuple[int, Sequence[tuple[str, Sequence[str]]], Sequence[tuple[str, str]]]] = []
        for action in group:
            pairs: list[tuple[str, Sequence[str]]] = []
            for target, values in zip(action.targets, action.option_values):
                short = _short_var_of(target, namespace)
                if short and values:
                    pairs.append((short, list(values)))
            if pairs:
                # 条件里若要求"先切模式"（`$mode == N`），注入段里先设好它
                presets = [
                    (name, value) for name, value in condition_switches(action.condition, switchable)
                    if name.lower() != (action.var_name or "").lstrip("$").lower()
                ]
                entries.append((action.wire_id, pairs, presets))
        names = inject_panel_lists(ports, ini_path, entries)
        for action in group:
            if panel_list_section(action.wire_id) in names:
                refs[action.id] = namespaced_section_reference(
                    panel_list_section(action.wire_id), namespace
                )
    return refs

