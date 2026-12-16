# SPDX-License-Identifier: AGPL-3.0-only
"""动作解析：一个 Mod 的 ini 里，**哪些东西是用户能点的**，叫什么、有几个档、绑过什么键。

输出 `Action` 列表（面板、actions.tsv、controller.ini 都由它派生）。
两条产品语义在这里落地：
* 「**mode 是就应该被屏蔽，他是给其他按钮辅助的**」⇒ 被 ≥2 个动作写进 condition 的变量
  不算功能项，从清单里去掉（真正的开关由面板在切档前自动设好）；
* 「**那些滑块要真的有用，不要就做表面功夫**」⇒ 中文推不出时的标签用变量名清洗后的
  英文短语，不编造中文。

纯解析 + 判断：文本经端口读，切段用 `mods.ini_parse`，不写盘。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Sequence

from ... import hotkey_hints
from ...mods.ini_parse import (
    _CONDITION_EQ_RE,
    _CONDITION_RE,
    _KEY_RE,
    _RUN_RE,
    _TYPE_RE,
    _VAR_ASSIGN_RE,
    _namespace_from_ini_path,
    namespaced_section_reference,
    parse_namespace,
    split_ini,
)
from ...mods.text import absolute_var, stable_id
from .models import Action
from .ports import Ports

def parse_mod_actions(ports: Ports, mod_dir: Path, mods_root: Path) -> list[Action]:
    """Extract user-facing actions from every .ini inside *mod_dir*."""
    actions: list[Action] = []
    # 按住类按键：若同一变量同时有「按住=1」和「按住=0」两段（如 Typhoeus 的形状开关），
    # 面板里等价于一个 0/1 开关；单独一段的瞬时 hold（鼠标点击等）仍然不面板化。
    hold_groups: dict[str, dict[str, Any]] = {}
    if not ports.files.is_dir(mod_dir):
        return actions
    mod_id = stable_id(str(mod_dir.resolve()), mod_dir.name)
    for ini_path in ports.ini.list_files(mod_dir):
        try:
            text = ports.ini.read_text(ini_path)
        except OSError:
            continue
        ini_lines = text.splitlines()
        # 「内部标记」变量的名单（例如每个 Key 段里都跟着的 `$creditinfo = 0`）——
        # 这类东西不是给用户用的开关，面板上不该出现（用户 2026-10-02：「creditinfo 要过滤掉」）
        internal_markers = internal_marker_vars(text)
        # 正文里**真的**调用了 RabbitFX？（注释里提到不算 —— `; Draw-local isolation from
        # optional RabbitFX bindings` 那种是"声明不依赖"）—— 那种包在 RabbitFX 不加载时
        # 部件切了也没有画面，面板上要如实标出来
        needs_rabbitfx = any(
            "rabbitfx" in line.lower() and not line.strip().startswith(";")
            for line in ini_lines
        )
        ini_rel = ports.files.rel_path(ini_path, mod_dir)
        namespace = parse_namespace(text) or _namespace_from_ini_path(ini_path, mods_root)
        _, sections = split_ini(text)
        for sec in sections:
            key_lines = [line for line in sec.lines if _KEY_RE.match(line)]
            if not key_lines:
                continue

            run_matches = [_RUN_RE.match(line) for line in sec.lines]
            run_command = next((m.group(1).strip() for m in run_matches if m), None)
            type_match = next((m.group(1).strip().lower() for m in (_TYPE_RE.match(line) for line in sec.lines) if m), None)
            condition_match = next((m.group(1).strip() for m in (_CONDITION_RE.match(line) for line in sec.lines) if m), "")
            var_assignments: list[tuple[str, str, str, list[str]]] = []   # (绝对名, 命名空间, 短名, 值)
            for line in sec.lines:
                m = _VAR_ASSIGN_RE.match(line)
                if m:
                    raw_name = m.group(1)
                    raw_value = m.group(2).strip()
                    values = [v.strip() for v in raw_value.split(",") if v.strip()] if raw_value else []
                    if not values:
                        continue
                    # 变量可能是相对的 `$coat`，也可能是**带命名空间的绝对引用**
                    # `$\FangyiVar\open`（KatModular 那一套全是这种写法，
                    # 老正则不认反斜杠，整个 Mod 因此一个开关都解析不出来）。
                    if "\\" in raw_name:
                        ns_part, _, short = raw_name.rpartition("\\")
                        own_ns = "\\" + ns_part.strip("\\")
                    else:
                        own_ns = namespace
                        short = raw_name
                    var_assignments.append((absolute_var(own_ns, short), own_ns, short, values))

            original_keys = [line.split("=", 1)[1].strip() for line in key_lines]
            if type_match == "hold":
                label_match = next((m.group(1).strip() for m in (
                    __import__("re").match(r"^\s*label\s*=\s*(.+)$", line) for line in sec.lines) if m), "")
                for target, own_ns, short, values in var_assignments:
                    group = hold_groups.setdefault(target, {
                        "namespace": own_ns, "short": short, "values": set(),
                        "keys": [], "label": "", "header": sec.header,
                        "ini_rel": ini_rel, "source": str(ini_path),
                        "condition": condition_match, "run_command": run_command,
                        "ini_lines": ini_lines,
                    })
                    group["values"].update(values)
                    group["keys"].extend(original_keys)
                    if label_match and not group["label"]:
                        group["label"] = label_match
                continue

            if var_assignments and len(var_assignments) > 1:
                option_values = [values for _, _, _, values in var_assignments]
                option_count = len(option_values[0])
                if option_count and all(len(values) == option_count for values in option_values):
                    names = [short for _, _, short, _ in var_assignments]
                    # 只有一个取值（例如庄方宜那两个 `ResetPanel1Pos` 段全是 `= 0`）时，
                    # 它的语义是"按一下复位"而不是开关 —— 面板上给按钮，不给滑块。
                    if option_count == 1:
                        group_kind = "command"
                    elif type_match == "cycle" or option_count > 1:
                        group_kind = "cycle"
                    else:
                        group_kind = "toggle"
                    actions.append(_enrich_action(Action(
                        id=stable_id(mod_id, ini_rel, sec.header, ",".join(names), run_command or ""),
                        mod_id=mod_id,
                        mod_name=mod_dir.name,
                        label=_group_action_label(sec.header, names, run_command),
                        kind=group_kind,
                        ini_rel=ini_rel,
                        section=sec.header,
                        namespace=namespace,
                        values=[_group_option_label(names, option_values, index) for index in range(option_count)],
                        run_command=run_command,
                        run_command_full=namespaced_section_reference(run_command, namespace) if run_command else None,
                        original_keys=original_keys,
                        condition=condition_match,
                        source=str(ini_path),
                        targets=[target for target, _, _, _ in var_assignments],
                        option_values=[list(values) for values in option_values],
                        send_index=True,
                    ), ini_lines, names))
                    continue

            if var_assignments and internal_markers:
                var_assignments = [
                    item for item in var_assignments
                    if (item[2] or "").lstrip("$").lower() not in internal_markers
                ]
            if var_assignments:
                for target, own_ns, var_name, values in var_assignments:
                    kind = "cycle" if (type_match == "cycle" or len(values) > 1) else "toggle"
                    if kind == "toggle":
                        if values == ["0"]:
                            values = ["0", "1"]
                        elif len(values) == 1 and values[0] != "0":
                            values = ["0", values[0]]
                    label = _humanize_action_label(sec.header, var_name, run_command)
                    actions.append(_enrich_action(Action(
                        id=stable_id(mod_id, ini_rel, sec.header, var_name, run_command or ""),
                        mod_id=mod_id,
                        mod_name=mod_dir.name,
                        label=label,
                        kind=kind,
                        ini_rel=ini_rel,
                        section=sec.header,
                        namespace=own_ns,
                        var_name=var_name,
                        values=values,
                        run_command=run_command,
                        run_command_full=namespaced_section_reference(run_command, namespace) if run_command else None,
                        original_keys=original_keys,
                        condition=condition_match,
                        source=str(ini_path),
                        target_absolute=target,
                        targets=[target],
                        option_values=[list(values)],
                        send_index=True,
                    ), ini_lines, [var_name]))
            elif run_command:
                actions.append(_enrich_action(Action(
                    id=stable_id(mod_id, ini_rel, sec.header, run_command),
                    mod_id=mod_id,
                    mod_name=mod_dir.name,
                    label=_humanize_action_label(sec.header, None, run_command),
                    kind="command",
                    ini_rel=ini_rel,
                    section=sec.header,
                    namespace=namespace,
                    run_command=run_command,
                    run_command_full=namespaced_section_reference(run_command, namespace),
                    original_keys=original_keys,
                    condition=condition_match,
                    source=str(ini_path),
                    send_index=True,
                ), ini_lines, [], needs_rabbitfx=needs_rabbitfx))

    # ── 「辅助开关」屏蔽（用户 2026-10-02 原话：「**mode 是就应该被屏蔽，他是给其他按钮辅助的**」）──
    # 一个变量若被 **≥2 个别的动作**写在 condition 里（例如 `($mode == 3)` 这种分组条件），
    # 它自己就不是给用户点的功能，而是"分组 / 前置开关"；面板在切档前**会自动把它设好**
    # （见 `condition_switches`），所以从面板清单里去掉，免得混在真功能里让人点。
    condition_refs: dict[str, int] = {}
    for action in actions:
        for ref_name, _ref_value in _CONDITION_EQ_RE.findall(action.condition or ""):
            key = ref_name.lower()
            condition_refs[key] = condition_refs.get(key, 0) + 1
    if condition_refs:
        actions = [
            action for action in actions
            if condition_refs.get((action.var_name or "").lstrip("$").lower(), 0) < 2
        ]

    for target, group in hold_groups.items():
        values = group["values"]
        if not ({"0", "1"} <= values):
            continue
        short = str(group["short"] or "").lstrip("$")
        option = ["0", "1"]
        label = str(group["label"] or _humanize_action_label(
            str(group["header"]), short, group["run_command"]))
        action = Action(
            id=stable_id(mod_id, str(group["ini_rel"]), str(group["header"]), short, "hold-pair"),
            mod_id=mod_id,
            mod_name=mod_dir.name,
            label=label,
            kind="toggle",
            ini_rel=str(group["ini_rel"]),
            section=str(group["header"]),
            namespace=str(group["namespace"]),
            var_name=short,
            values=option,
            run_command=group["run_command"],
            run_command_full=(namespaced_section_reference(group["run_command"], str(group["namespace"]))
                              if group["run_command"] else None),
            original_keys=list(dict.fromkeys(group["keys"])),
            condition=str(group["condition"] or ""),
            source=str(group["source"]),
            target_absolute=target,
            targets=[target],
            option_values=[list(option)],
            send_index=True,
        )
        action = _enrich_action(action, group["ini_lines"], [short])
        action.hint = action.hint or "按住类操作（面板用开关代替）"
        actions.append(action)

    actions.sort(key=lambda a: (a.mod_id, a.ini_rel, a.section, a.id))
    return actions


def mod_requires_eff(ports: Ports, mod_dir: Path) -> bool:
    """这个 Mod 是不是 EFF（Endfield Framework）专用格式。

    EFF 2.x 的 mod.ini 用 `[Mod] format=3` 和 `[ReplaceS_...]`，EFMI/3DMigoto 根本不认识这些段，
    放进 EFMI 的 Mods 里只会静默不生效 —— 需要在面板里如实标明，而不是假装它已加载。
    """
    try:
        inis = ports.ini.list_files(mod_dir)
    except Exception:  # noqa: BLE001
        return False
    for ini_path in inis:
        try:
            text = ports.ini.read_text(ini_path)
        except OSError:
            continue
        lowered = text.lower()
        if "[replaces_" in lowered:
            return True
        if "[mod]" in lowered and re.search(r"(?m)^\s*format\s*=\s*3\s*$", text):
            return True
    return False


def _enrich_action(action: Action, ini_lines: Sequence[str], var_names: Sequence[str],
                   *, needs_rabbitfx: bool = False) -> Action:
    """给一个动作补上统一面板要用的展示字段（推测含义 / 键位 / 证据）。

    中文推不出时**不回退成编造的中文**，而是给出变量名清洗后的英文短语 ——
    用户 2026-10-01 的原则是"那些滑块要真的有用，不要就做表面功夫"，标签同理：
    宁可显示 `head horns` 也不要猜一个错的中文。

    *needs_rabbitfx* = 这个 ini **正文里真的调用了 RabbitFX**
    （``run = CommandList\\RabbitFX\\SetTextures``）。那种包在 RabbitFX 不加载时，
    **部件切了也不会有画面** —— 面板上直接标出来（用户 2026-10-02 实测：
    「全裸那些还是切不了，而且似乎原生按键也切不了」就是这个原因，与面板无关）。
    """
    tokens: list[str] = []
    for name in var_names:
        for token in hotkey_hints.mesh_tokens("", name, limit=8, lines=ini_lines):
            if token not in tokens:
                tokens.append(token)
    primary = var_names[0] if var_names else None
    action.context_tokens = tokens
    action.hint = hotkey_hints.hint_for(primary, section=action.section, tokens=tokens)
    action.var_phrase = hotkey_hints.var_phrase(primary) if primary else ""
    action.key_label = hotkey_hints.key_labels(action.original_keys)
    if needs_rabbitfx and action.hint:
        action.hint = f"{action.hint}（需 RabbitFX）"
    return action


def internal_marker_vars(text: str) -> set[str]:
    """找出「内部标记」变量（**不该出现在面板上**的那些）。

    现场例子（莱万汀 as 2B 那个 Mod）：`$creditinfo` 在**每个** `[Key*]` 段里都跟着一句
    `$creditinfo = 0`，Mod 自己的注释写着
    ``; This acts as the "lock" for the UI notification`` —— 它是 Mod 内部的 UI 通知锁，
    不是给用户用的开关，摆在面板上只会让人困惑（用户 2026-10-02：「creditinfo 要过滤掉」）。

    判据（保守，尽量不误伤真开关）：
      * 变量在 `[Constants]` 里**没有** `persist`；
      * 在同一个文件里被**赋值 ≥3 次**，且**每次都是单值**（没有 `0, 1` 这种逗号列表）。

    实测校准（莱万汀 2B 那个 Mod）：`$creditinfo` 出现 15 次、值是 `{0,1}`（不是恒定单值，
    所以"值恒定"那条判据**不成立** —— 第一版就是这么漏掉它的）。真开关要么带 `persist`
    （`$backSkirt`、`$mode` 都是），要么在自己的段里写成逗号列表（`$coat = 0, 1, 2`）——
    两者都不会命中。
    """
    persisted: set[str] = set()
    listed: set[str] = set()          # 出现过"逗号列表"赋值的变量（真开关的写法）
    counts: dict[str, int] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith((";", "//", "#")):
            continue
        lowered = stripped.lower()
        if lowered.startswith("global") and "persist" in lowered:
            match = re.search(r"(\$[^\s=]+)", stripped)
            if match:
                persisted.add(match.group(1).lstrip("$").lower())
        match = _VAR_ASSIGN_RE.match(line)
        if not match:
            continue
        short = match.group(1).rpartition("\\")[2].lstrip("$").lower()
        counts[short] = counts.get(short, 0) + 1
        if "," in match.group(2):
            listed.add(short)

    return {
        name for name, count in counts.items()
        if name not in persisted and name not in listed and count >= 3
    }


def _humanize_action_label(section: str, var_name: str | None, run_command: str | None) -> str:
    label = section
    for prefix in ("Key", "Toggle", "Switch", "CommandList"):
        if label.lower().startswith(prefix.lower()):
            label = label[len(prefix):]
            break
    label = re.sub(r"[_\-]+", " ", label).strip()
    if var_name:
        label += f" ({var_name})"
    elif run_command:
        label += f" ({run_command})"
    return label or section


def _common_prefix(strings: list[str]) -> str:
    if not strings:
        return ""
    prefix = strings[0]
    for value in strings[1:]:
        while prefix and not value.lower().startswith(prefix.lower()):
            prefix = prefix[:-1]
        if not prefix:
            break
    return prefix


def _group_option_label(names: list[str], values: list[list[str]], index: int) -> str:
    active = [name for name, option_values in zip(names, values) if option_values[index] not in {"0", ""}]
    # Drop base names that are only prefixes of a more specific active name,
    # e.g. "dress" -> "dress1" for the first dress option.
    specific = [
        name for name in active
        if not any(name != other and other.lower().startswith(name.lower()) for other in active)
    ]
    chosen = specific or active
    return ", ".join(chosen) if chosen else "默认"


def _group_action_label(section: str, names: list[str], run_command: str | None) -> str:
    base = _humanize_action_label(section, None, run_command)
    prefix = _common_prefix(names)
    if prefix and len(prefix) >= 2 and any(name.lower() != prefix.lower() for name in names):
        return f"{base} ({prefix})"
    return base
