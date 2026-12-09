# SPDX-License-Identifier: AGPL-3.0-only
"""ini 体检原语：控制流清洗、shader 汇编的条件平衡检查、成批体检。

⚠️ 这里藏着本项目**改坏过用户 Mod** 的那段历史（见 `_ASM_TEXT_SECTION_SUFFIXES`
的说明）：`[ShaderRegex*.Pattern.Replace]` 里是要塞进 shader 的**汇编**，那里的
`if_nz … endif` 与 ini 控制流无关，绝不能按 ini 的 if/endif 配对删除。
判据（段名后缀 + 行尾字面 `\\n`）两道闸都保留着，别删。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .constants import _ASM_TEXT_LINE_SUFFIX, _ASM_TEXT_SECTION_SUFFIXES


def sanitize_ini_control_flow(path: Path) -> int:
    """Remove unmatched ``else`` / ``elif`` / ``endif`` lines from a staged INI.

    A few Endfield mods contain a duplicated ``endif``.  3DMigoto then reports
    ``Statement "endif" missing "if"`` and may skip the remainder of that mod.
    This cleanup is intentionally conservative: it only drops control-flow
    keywords that have no matching ``if`` in the same file.  It is applied to
    the staged copy, never to the user's library download.

    ⚠️ **绝不碰 shader 汇编文本**（2026-10-02 修）：`*.Pattern` /
    `*.Pattern.Replace` / `*.InsertDeclarations` 段里的内容是要**插进 shader 的汇编**，
    那里的 `if_nz … endif` 与 ini 的控制流无关。双重保险：① 整段跳过；② 行尾是字面
    ``\\n`` 的行也跳过（汇编文本的每一行都以它结尾）。**踩过的坑**：这两道闸都没有时，
    旗袍的 `CutoutMask.ini` 被删掉 4 行 `endif` ⇒ 汇编不闭合 ⇒ 游戏启动几十秒后崩在
    着色器编译器（而同一个包在别的 XXMI 环境里完好可用）。
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    stack: list[str] = []
    removed = 0
    in_asm_text = False
    for line in lines:
        stripped = line.strip()
        lowered = stripped.lower()
        if stripped.startswith("["):
            section = stripped.strip("[]").strip().lower()
            in_asm_text = section.endswith(_ASM_TEXT_SECTION_SUFFIXES)
            out.append(line)
            continue
        if in_asm_text or line.rstrip("\r\n").endswith("\\n"):
            out.append(line)          # shader 汇编文本，原样保留
            continue
        if not stripped or stripped.startswith((";", "//", "#")):
            out.append(line)
            continue
        if lowered.startswith("if ") or lowered.startswith("if(") or lowered == "if":
            stack.append(line)
            out.append(line)
            continue
        if lowered.startswith(("elif ", "elif(")) or lowered == "elif":
            if stack:
                out.append(line)
            else:
                removed += 1
            continue
        if lowered.startswith("else") and (lowered == "else" or lowered[4:5] in (" ", "	", ";")):
            if stack:
                out.append(line)
            else:
                removed += 1
            continue
        if lowered.startswith("endif"):
            if stack:
                stack.pop()
                out.append(line)
            else:
                removed += 1
            continue
        out.append(line)
    if removed:
        with path.open("w", encoding="utf-8", newline="") as fh:
            fh.write("".join(out))
    return removed


def ini_asm_if_unbalanced(path: Path) -> dict[str, int] | None:
    """这个 ini 里**要塞进 shader 的汇编**是不是 `if_nz` 比 `endif` 多？

    这是 **0.9.2 之前那个 bug 的确切指纹**：旧版 `sanitize_ini_control_flow()` 会把
    `[ShaderRegex*.Pattern.Replace]` 里、行尾带字面 ``\\n`` 的 **shader 汇编文本**当成
    ini 控制流，把 `endif` 整行删掉（实测：`RabbitFX.ini` 删 62 行、`（重要前置）湿润效果修复\\Shader.ini`
    删 11 行、庄方宜两份 `CutoutMask.ini` 各删 4 行）。汇编不闭合 ⇒ 驱动着色器编译器当场崩
    （`nvgpucomp64`）、剔除遮罩失效导致模型干脆出不來。

    **为什么需要它**：那个 bug 只改写 **staging 副本**（`activation.py` 里对 `dest` 调用的），
    所以**库里的原件是好的**；但**已经生成过的 staging 会一直带着伤** —— 用户升级到新版后
    若不重新「一键启动」，游戏读到的仍是坏的，他会以为"新版没用"。有了这个判据，自检就能
    发现并**按库里的原件自动重新生成**。

    返回 ``{"if_nz": n, "endif": m, "missing": n - m}``；配平、或文件里没有汇编文本时返回 ``None``。
    只数 `if_nz`（这是该 bug 的指纹，宁可漏报也不误报），不看 ini 自己的 `if/endif` 控制流。
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    asm_lines = [ln for ln in text.splitlines() if ln.rstrip().endswith(_ASM_TEXT_LINE_SUFFIX)]
    if not asm_lines:
        return None
    asm = "\n".join(asm_lines)
    n_if = len(re.findall(r"\bif_nz\b", asm))
    n_end = len(re.findall(r"\bendif\b", asm))
    if n_if > n_end:
        return {"if_nz": n_if, "endif": n_end, "missing": n_if - n_end}
    return None


def find_unbalanced_asm_inis(root: Path, *, limit: int = 40) -> list[dict[str, Any]]:
    """扫一棵目录树，列出所有"汇编里 `if_nz` 比 `endif` 多"的 ini（旧版 bug 的受害者）。

    只在**控制器自己的产物**（staging 的 `MC_*` 目录）或用户库上调用，用于自检与修复。
    """
    found: list[dict[str, Any]] = []
    if not root.is_dir():
        return found
    for ini in sorted(root.rglob("*.ini")):
        if len(found) >= limit:
            break
        detail = ini_asm_if_unbalanced(ini)
        if detail:
            found.append({"path": str(ini), "name": ini.name, **detail})
    return found

