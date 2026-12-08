# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**读写原语**：容错解码读、原子写、损坏配置隔离、空壳目录扫描。

这里只放「怎么动手」，不放「要不要动手」（那在 usecases/config/）。三条硬约束：

* **编码必须容错**：Windows 用户用记事本「另存为 ANSI」（GBK）改 config.json 是常见操作，
  而 `read_text(encoding="utf-8")` 抛的是 `UnicodeDecodeError` —— 既不是 OSError 也不是
  JSONDecodeError，于是「隔离 + 重建默认配置」的自愈分支完全走不到，异常直接冒到 `load()`
  外面 ⇒ **程序起不来**。容错解码的唯一实现在 `fsutil.read_text_tolerant`（不在这里另写）。
* **写入必须原子**：直接 write_text 覆盖时，写到一半被杀/断电会留下半截 JSON，下次启动解析
  失败 → 配置静默重置（「配置莫名清空」就是这么来的）。原子写唯一实现在 `fsutil.write_text_atomic`。
* **损坏必须留证**：解析不了的 config.json 要挪成带时间戳的副本，否则每次启动都重复解析失败，
  用户看到的是「配置莫名清空/改了不生效」（2026-10-01 修）。

2026-12-08 v2 重构 · 卡「配置与路径」：从 config.py 原样搬出（含 2026-10-03 那次
`[WinError 2] config.json.tmp-10116 -> config.json` 的杀软吃临时文件教训）。
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from . import fsutil

#: 空壳判据的条目上限（条目太多 = 像真目录，别当空壳）。
EMPTY_SHELL_LIMIT = 200


def read_text(path: Path) -> str:
    """读配置文本（UTF-8 优先、GBK/cp932 兜底）—— 唯一实现是 `fsutil.read_text_tolerant`。"""
    return fsutil.read_text_tolerant(path)


def write_text_atomic(path: Path, text: str) -> None:
    """原子写配置文本（临时文件 + 每次换名 + 退避重试，唯一实现在 fsutil）。

    ⚠️ 这套「临时文件 + 每次换名 + 6 次退避重试」原先只写在 `AppConfig.save()` 里（2026-10-03
    用户实测 `[WinError 2] config.json.tmp-10116 -> config.json` —— 杀软实时扫描把刚写出的
    临时文件吃掉）。2026-10-04 下沉成 `fsutil.write_text_atomic`，这里只是复用。
    """
    fsutil.write_text_atomic(path, text, newline="\n")


def quarantine(path: Path) -> None:
    """把解析不了的 config.json 挪成带时间戳的副本，便于事后排查。

    2026-10-01 修：原先损坏分支只是「重新造一份默认配置」、既不落盘也不留证据，
    于是每次启动都重复解析失败，用户看到的是「配置莫名清空/改了不生效」。
    """
    try:
        if path.is_file():
            stamp = time.strftime("%Y%m%d-%H%M%S")
            path.replace(path.with_name(f"{path.name}.broken-{stamp}"))
    except OSError:
        pass


def entries(path: Path, limit: int = EMPTY_SHELL_LIMIT) -> list[tuple[Path, bool, bool]] | None:
    """列出 `path` 下的直接条目 (路径, 是否文件, 是否目录)，读不了返回 None。

    只给空壳判据用：它只关心「这里面到底有没有一个文件、要不要继续往下走」，
    不关心名字与顺序（所以不做排序、也不做过滤）。
    """
    found: list[tuple[Path, bool, bool]] = []
    try:
        with os.scandir(path) as scan:
            for entry in scan:
                if len(found) > limit:
                    return found
                try:
                    found.append((Path(entry.path),
                                  entry.is_file(follow_symlinks=False),
                                  entry.is_dir(follow_symlinks=False)))
                except OSError:
                    return None
    except OSError:
        return None
    return found
