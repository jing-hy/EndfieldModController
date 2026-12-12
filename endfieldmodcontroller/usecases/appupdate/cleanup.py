# SPDX-License-Identifier: AGPL-3.0-only
r"""启动清理：**上次替换留下的残留** + **与当前 latest 对不上的旧包**。

2026-09-30 的实测现场：`_update/EndfieldModController.exe` 里躺着更早下载的 0.6.0，
于是用户"反复弹窗、装的还是旧版"。所以对不上 latest 的包要**立刻**清掉，
不能等"7 天"那条规则。
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from . import pending as _pending
from . import ports as _ports

#: 更新目录里普通文件的保留期（7 天）：缓存 / 日志之类的残留过期即清。
STALE_SECONDS = 7 * 24 * 3600


def cleanup_stale(ports: _ports.Ports, config: Any) -> list[str]:
    """启动时清理上次更新留下的 .old / .new / .vbs 残留，返回删掉的文件名。"""
    removed: list[str] = []
    exe = ports.runtime_env.executable_path()
    removed.extend(ports.files.cleanup_artifacts(exe))

    update_dir = Path(ports.files.update_dir(config))
    if not ports.files.is_dir(update_dir):
        return removed
    # 与当前 latest 对不上的旧包**立刻**清掉（正是它让用户看到"反复弹窗、装的还是旧版"）。
    candidate = update_dir / "EndfieldModController.exe"
    if ports.files.is_file(candidate):
        reason = _pending.payload_stale_reason(ports, config, candidate)
        if reason:
            try:
                ports.files.unlink(candidate)
                removed.append(candidate.name)
            except OSError:
                pass
    removed.extend(ports.files.purge_older(update_dir, time.time() - STALE_SECONDS))
    return removed
