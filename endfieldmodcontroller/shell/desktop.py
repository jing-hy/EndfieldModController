# SPDX-License-Identifier: AGPL-3.0-only
"""桌面启动的**动手侧**：数据根搬迁（桌面 → D 盘，回退 C 盘）与桌面旧 exe 回收。

判断（要不要搬、搬成功了本进程该不该直接收工）在 `usecases/app/startup.py`；
这里只是把 `desktop_root` 的两个入口转出去，免得用例层 import 一个会动磁盘的模块。
"""
from __future__ import annotations

from typing import Any


def relocate_if_needed() -> dict[str, Any] | None:
    """桌面启动 ⇒ 搬到 D 盘（回退 C 盘）、建快捷方式、在那里重启；不需要搬返回 None。"""
    from .. import desktop_root

    return desktop_root.relocate_if_needed()


def schedule_source_cleanup() -> None:
    """后台线程带重试地收掉桌面上那份旧 exe（绝不阻塞界面）。"""
    from .. import desktop_root

    desktop_root.schedule_source_cleanup()
