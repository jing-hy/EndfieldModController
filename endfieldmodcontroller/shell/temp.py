# SPDX-License-Identifier: AGPL-3.0-only
r"""PyInstaller onefile 的临时残留清理：环境变量与 `%TEMP%\_MEI*` 目录。

**清理 onefile 的环境变量残留**（2026-10-01 用户实测到弹窗
`Warning / Failed to remove temporary directory: …\Temp\_MEI0002b002`）：
onefile 的启动器会把 `_MEIxxxx` / `_PYI_*` 塞进环境，**我们启动的所有子进程都会继承**；
子进程只要引用过那个临时目录，主进程退出时就删不掉它 —— 于是弹出上面那个 Warning。
两件事一起做：
① **从本进程环境里删掉这些键** → 之后启动的子进程不再继承（**一处修全部**，
   25 个 subprocess 调用点不用逐个改；自更新脚本另有一份显式 `env=` 清理做双保险）。
   Python 层找资源用的是 `sys._MEIPASS`，不依赖这两个环境变量，删除是安全的。
② **清掉以前没删掉、堆在 %TEMP% 里的 `_MEI*` 目录**（不是当前进程在用的那个；删不掉就跳过）。
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time as _time
from pathlib import Path

# 只清理**够老**的 `_MEI*` 残留：比这更年轻的，可能正是**另一个实例正在解压**的目录。
# 根因（2026-10-08 用户实测「双击第二次报 Traceback」）：onefile 每次启动都要先把自己解压到
# `%TEMP%\_MEIxxxxxx`（约 336 个文件、10 秒上下），而**解压发生在 Python 代码之前** ——
# 单实例锁那一刻还没写。于是第一个实例起来后跑本清理，把第二个实例**正在解压**的目录当垃圾
# 删掉；第二个实例接着就 `FileNotFoundError: …\_MEIxxxxxx\base_library.zip`
# （窗口标题 "Unhandled exception in script"）。5 分钟足够覆盖"解压 + 启动到写锁"整段窗口，
# 又不会让真正的残留长期堆积。
STALE_MEI_MIN_AGE_SECONDS = 300


def drop_leaked_env() -> list[str]:
    """① 从本进程环境里删掉 onefile 泄漏的 `_MEI* / _PYI*` 键，返回被删掉的键（已排序）。

    **一处修全部**：之后启动的子进程不再继承这些键；见模块开头的两段说明。
    """
    leaked = sorted(k for k in os.environ if k.upper().startswith(("_MEI", "_PYI")))
    for key in leaked:
        os.environ.pop(key, None)
    return leaked


def cleanup_stale_mei_dirs(bases: list[str] | None = None, *,
                           min_age_seconds: float = STALE_MEI_MIN_AGE_SECONDS,
                           now: float | None = None) -> list[str]:
    """删掉 `%TEMP%` 下**上次没删掉**的 `_MEI*` 目录，返回被删掉的目录名。

    PyInstaller onefile 退出时会删自己的 `_MEIxxxxxx`；删不掉（子进程继承、杀软扫描等）
    就弹 `Failed to remove temporary directory` 并把目录留在 `%TEMP%` 里越积越多。
    这里在**下次启动时**补删：
    * 只认 `_MEI` 开头的目录（PyInstaller 的命名），别的一律不碰；
    * **跳过当前进程正在用的那个**（`sys._MEIPASS`）；
    * **跳过不够老的**（最后写入距今 < `min_age_seconds`）—— 那多半是**另一个实例
      正在解压/启动**的目录，删了它对方就会在 import 标准库时崩（见常量处的注释）；
    * 删不掉（正被别的进程用着）就**静默跳过**，下次启动再试 —— 绝不报错、绝不打扰用户。
    """
    current = str(getattr(sys, "_MEIPASS", "") or "")
    if not current:
        # 不是 onefile 跑起来的（源码方式启动 / 被别的宿主塞进来）：**没有"自己的"目录可比对**，
        # 谁在跑完全看不出来 —— 那就一个都别动。删错的话，正在运行的那个实例会**当场崩**
        # （它的 DLL/标准库就在被删的目录里），比启动时崩更糟。
        return []
    moment = _time.time() if now is None else now
    threshold = max(0.0, float(min_age_seconds))
    roots = bases if bases is not None else [
        tempfile.gettempdir(), os.environ.get("TEMP", ""), os.environ.get("TMP", ""),
    ]
    removed: list[str] = []
    for root in {r for r in roots if r}:
        try:
            entries = list(Path(root).glob("_MEI*"))
        except OSError:
            continue
        for item in entries:
            try:
                if not item.is_dir() or str(item) == current:
                    continue
                # 太新 ⇒ 极可能是"另一个实例刚解压到一半"，绝不能碰（2026-10-08 崩溃根因）
                if moment - item.stat().st_mtime < threshold:
                    continue
                shutil.rmtree(item)
                removed.append(item.name)
            except OSError:
                continue
    return removed
