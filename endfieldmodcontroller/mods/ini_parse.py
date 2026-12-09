# SPDX-License-Identifier: AGPL-3.0-only
"""3DMigoto ini 的**解析**原语：切段、命名空间、常量声明、段落引用拼装。

只解析、不写盘、不下判断 —— "这一行算不算动作、要不要收进面板"由
`usecases/library/actions.py` 决定。用例层可以直接 import 本模块（纯解析）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


_INI_SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")

_NAMESPACE_RE = re.compile(r"^\s*namespace\s*=\s*([^\s#;]+)", re.IGNORECASE)

_KEY_RE = re.compile(r"^\s*key\s*=", re.IGNORECASE)

_RUN_RE = re.compile(r"^\s*run\s*=\s*(.+?)\s*$", re.IGNORECASE)

_TYPE_RE = re.compile(r"^\s*type\s*=\s*(\w+)\s*$", re.IGNORECASE)

_CONDITION_RE = re.compile(r"^\s*condition\s*=\s*(.*?)\s*$", re.IGNORECASE)

_VAR_ASSIGN_RE = re.compile(r"^\s*\$([A-Za-z_\\][A-Za-z0-9_\\]*)\s*=(?!=)\s*(.*?)\s*$")


_CONST_RE = re.compile(
    r"^\s*(?P<flags>(?:(?:global|persist|locked|nopersist)\s+)*)\$(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*(?:=\s*(?P<value>.*?))?\s*$",
    re.IGNORECASE,
)


@dataclass
class IniSection:
    header: str
    start_line: int          # inclusive, 0-based
    end_line: int            # exclusive, 0-based
    lines: list[str]
    preamble: list[str] = field(default_factory=list)

    @property
    def body(self) -> list[str]:
        return self.lines


@dataclass
class ConstantDecl:
    name: str
    raw_name: str
    value: str
    global_: bool = False
    persist: bool = False


def split_ini(text: str) -> tuple[list[str], list[IniSection]]:
    """Split an ini into preamble lines and sections, preserving line order."""
    lines = text.splitlines()
    preamble: list[str] = []
    sections: list[IniSection] = []
    current_header: str | None = None
    current_start: int = 0
    current_lines: list[str] = []

    def flush(end_line: int) -> None:
        nonlocal current_header, current_start, current_lines
        if current_header is not None:
            sections.append(IniSection(
                header=current_header,
                start_line=current_start,
                end_line=end_line,
                lines=current_lines[:],
            ))
        current_lines = []

    for idx, line in enumerate(lines):
        m = _INI_SECTION_RE.match(line)
        if m:
            flush(idx)
            current_header = m.group(1).strip()
            current_start = idx
            current_lines = [line]
        else:
            if current_header is None:
                preamble.append(line)
            else:
                current_lines.append(line)

    flush(len(lines))
    return preamble, sections


def parse_namespace(text: str) -> str | None:
    for line in text.splitlines():
        m = _NAMESPACE_RE.match(line)
        if m:
            return m.group(1)
        if _INI_SECTION_RE.match(line):
            break
    return None


def parse_constants(section: IniSection) -> dict[str, ConstantDecl]:
    out: dict[str, ConstantDecl] = {}
    for line in section.lines[1:]:
        stripped = line.strip()
        if not stripped or stripped.startswith((";", "#")):
            continue
        m = _CONST_RE.match(line)
        if not m:
            continue
        flags = (m.group("flags") or "").lower()
        name = m.group("name")
        out[name.lower()] = ConstantDecl(
            name=name,
            raw_name=m.group("name"),
            value=(m.group("value") or "").strip(),
            global_="global" in flags,
            persist="persist" in flags,
        )
    return out


def _namespace_from_ini_path(ini_path: Path, mods_root: Path) -> str:
    """Approximate 3DMigoto's default namespace for a mod ini."""
    try:
        rel = ini_path.resolve().relative_to(mods_root.resolve())
    except ValueError:
        rel = ini_path.name
    return "\\mods\\" + str(rel).replace("/", "\\")


def namespaced_section_reference(section: str, namespace: str) -> str:
    """Return the fully namespaced section reference for a run/CommandList value."""
    if "\\" in section:
        return section
    prefixes = ("CommandList", "BuiltInCommandList", "CustomShader", "ShaderOverride", "TextureOverride")
    lower = section.lower()
    for prefix in prefixes:
        if lower.startswith(prefix.lower()):
            suffix = section[len(prefix):]
            ns = namespace.strip("\\")
            if not ns:
                return section
            return f"{prefix}\\{ns}\\{suffix}"
    return section


# ── 条件里的开关依赖：`$mode == 3` ──────────────────────────────────────────
# 条件里形如 `$mode == 3` 的依赖（莱万汀那套 Mod：每个部件只在对应模式下才有反应）
_CONDITION_EQ_RE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)\s*==\s*([^)&|]+)")

