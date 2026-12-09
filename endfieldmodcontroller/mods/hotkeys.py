# SPDX-License-Identifier: AGPL-3.0-only
"""热键补丁的**纯文本原语**：把 `[Key*]` 段里的 `key = …` 行改写成统一锁键。

只有"怎么改这一行"（纯函数，零 IO）；"改哪些文件、什么时候改、备份到哪"在
`usecases/library/hotkeys.py`，写回与备份走 Files 端口。
"""
from __future__ import annotations

from typing import Callable


def rewrite_key_lines(
    text: str,
    key_line_indexes: set[int],
    assign: Callable[[str], str],
    *,
    newline: str = "\n",
) -> tuple[str, bool]:
    """把命中的 `key = …` 行改写成 `<前缀>key-name = no_modifiers <键>`。

    *`key_line_indexes`* 是**该 ini 里 `[Key*]` 段的 key 行号**（由
    `ini_parse.split_ini()` 切段后算出来，判断在用例层）；这里只负责按行替换，
    并保持缩进、行序与"末尾有没有换行"一致（改坏格式会让 3DMigoto 解析出偏差）。
    """
    lines = text.splitlines()
    changed = False
    new_lines: list[str] = []
    for idx, line in enumerate(lines):
        if idx in key_line_indexes:
            stripped = line.strip()
            prefix = line[: len(line) - len(line.lstrip())]
            if "=" in stripped:
                key_name = stripped.split("=", 1)[0].strip()
                new_lines.append(f"{prefix}{key_name} = no_modifiers {assign(key_name)}")
                changed = True
                continue
        new_lines.append(line)
    if not changed:
        return text, False
    patched = newline.join(new_lines)
    if text.endswith(newline):
        patched += newline
    return patched, True
