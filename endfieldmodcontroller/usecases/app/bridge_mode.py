# SPDX-License-Identifier: AGPL-3.0-only
"""无窗 Bridge 后台模式（供 Tauri/Rust 壳以受管子进程方式拉起）。

与 GUI 启动路径共用单实例锁与 `api` 构造逻辑，但不检查/不依赖 `pywebview` 窗口循环；
收到 `/shutdown` 或父进程 stdin EOF 后统一收尾并释放锁。
"""
from __future__ import annotations

import json

from . import lock as _lock
from . import ports as _ports
from . import trace as _trace


def run(ports: _ports.Ports) -> int:
    """运行 `--bridge` 模式：输出握手 JSON 并等待关停信号。"""
    ports.runtime.stdout_utf8()
    try:
        # Tauri 壳先建主窗口（标题同样以 EndfieldModController 开头），若子进程再跑
        # lock.already_running() 会把父进程自己的窗口误判成“另一个实例”直接自杀。
        # 因此由受管父进程拉起时（EMC_MANAGED_BRIDGE=1）跳过子进程侧的窗口自检。
        managed = bool(ports.runtime.managed_bridge()) if hasattr(ports.runtime, "managed_bridge") else False
        if not managed and getattr(ports.config.load(), "single_instance", True) and _lock.already_running(ports):
            ports.runtime.print_line(
                json.dumps(
                    {"ready": False, "error": "already_running", "message": "另一个 EndfieldModController 实例正在运行"},
                    ensure_ascii=False,
                )
            )
            return 1
    except Exception:  # noqa: BLE001
        pass

    ports.runtime.at_exit(lambda: _lock.release(ports))

    api = ports.application.create_api()
    _trace.mark(ports, "api")

    # 与 GUI 模式一致：按开关启动本机 UI 自动化通道（覆盖层窗口与热键已由 Tauri 原生托管）。
    try:
        if bool(getattr(api.config, "ui_api_enabled", False)):
            ports.automation.start(
                api.config,
                log=lambda message: ports.logs.append(api.config, message),
                port=int(getattr(api.config, "ui_api_port", 0) or 0),
            )
    except Exception as exc:  # noqa: BLE001 —— 自动化通道失败绝不阻断主后端握手
        try:
            ports.logs.append(api.config, f"WARN 无障碍通道没能启动（忽略）: {exc}")
        except Exception:  # noqa: BLE001
            pass

    # 后台清理历史 _MEI* 与过期日志，绝不推迟握手输出
    def _bg_cleanup() -> None:
        try:
            ports.temp.drop_leaked_env()
            ports.temp.cleanup_stale_mei_dirs()
        except Exception:  # noqa: BLE001
            pass
        try:
            ports.logs.auto_clear(api.config)
        except Exception:  # noqa: BLE001
            pass

    ports.runtime.start_thread("bridge-bg-cleanup", _bg_cleanup)

    code = 0
    try:
        code = ports.bridge.serve_until_shutdown(api, watch_stdin=True)
    finally:
        try:
            ports.automation.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            api.shutdown()
        except Exception:  # noqa: BLE001
            pass
        _lock.release(ports)
    return code
