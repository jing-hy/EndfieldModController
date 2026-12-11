# SPDX-License-Identifier: AGPL-3.0-only
"""依赖页日志的**动手侧**：把关键节点写进 `runtime/logs/launch.log`。"""
from __future__ import annotations

from typing import Any

from ..launch import state as _launch_state


def note(config: Any, message: str) -> None:
    """把关键节点写进 `runtime/logs/launch.log`（依赖页的日志框读的就是它）。

    用户定过：「接后台任务 ≠ 界面看得到」—— 开始 / 进行中 / 成功 / 失败四种状态都要有痕迹。
    ⚠️ 用 `logging` 不够：项目统一走 `_append_log` 写那个文件，
    光 `logging.info` 在 noconsole 的打包版里等于丢进黑洞。

    为什么取 `launch.state._append_log` 而不是 `launcher` 门面：`launcher.py` 在**模块级**
    import 了本门面（`runtime_deps`），本文件又住在 `runtime_deps` 的依赖链上 ——
    走门面就成环（`launcher → runtime_deps → adapters → builtin.notes → launcher`，
    从 `adapters.builtin_ports` 先导入时直接 ImportError）。`launcher` 门面自己的
    docstring 也写着"要给某个函数打补丁，请 patch 它真正的实现模块"。
    """
    if config is None:
        return
    try:
        _launch_state._append_log(config, f"[组件] {message}")
    except Exception:  # noqa: BLE001
        pass

def log(config: Any, message: str) -> None:
    """原样写一行（**不加** `[组件]` 前缀）：沿用拆包前 `_skip_online_check` 的写法。

    那条路径的文案本身就是给用户看的完整句子（"本地已就位……跳过联网检查"），
    再套一层前缀会跟依赖页里其它行的样式不一致。
    """
    if config is None:
        return
    try:
        _launch_state._append_log(config, message)
    except Exception:  # noqa: BLE001
        pass
