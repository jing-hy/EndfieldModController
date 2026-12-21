# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层接线：把覆盖层域的服务接进启动/退出链路（**本文件不含任何编排**）。

编排只有一处：`usecases/overlay/service.py`（待命 → 等游戏 + 过门禁 → 建窗 → 绑定句柄 →
注册热键 → 显隐 → 退出收尾）。卡 #39 收口时把原来搬在这里的四段（`_overlay_create` /
`_overlay_supervisor` / `_overlay_ready` / 关窗收尾）全部交给那个服务，本文件只剩两件事：

* `standby` —— 面板开着且产物在 ⇒ **构造**服务（不建窗、不起线程）；
* `on_closing` —— 关主窗时先停监督线程、再销毁面板窗口。

为什么面板不随管理器启动（用户要求：「同一面板应该在游戏启动后再启动」）：
   * 待命时**还没有窗口**，也没有常驻的 WebView2 实例；
   * 真正的透明置顶窗口留到监督线程检测到终末地在跑、且门禁通过再创建
     （用户 2026-11-29：「学一下 poser，现在统一管理器出现太早了」）。
"""
from __future__ import annotations

from typing import Any, Callable

from . import ports as _ports


def standby(ports: _ports.Ports, api: Any) -> Any:
    """待命段：只**构造**覆盖层服务（不建窗、不起线程；建窗在服务的 `start()` 里）。

    面板后端不是 overlay、或用户关了面板、或前端产物缺失时返回 None —— 三种情况都只
    写一行日志，**绝不挡住主程序启动**（面板是可选件）。
    """
    backend = str(getattr(api.config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend != "overlay" or not bool(getattr(api.config, "panel_enabled", True)):
        return None
    try:
        html = ports.overlay.html_path()
        if not ports.overlay.available():
            ports.logs.append(
                api.config, f"统一面板未构建（缺 {html}），本次不提供游戏内面板"
            )
            return None
        return ports.overlay.create_service(
            api.config,
            api,
            log=lambda message: ports.logs.append(api.config, message),
        )
    except Exception as exc:  # noqa: BLE001 - 面板不可用绝不能挡住主程序
        try:
            ports.logs.append(api.config, f"统一面板初始化失败（忽略）：{exc}")
        except Exception:  # noqa: BLE001
            pass
        return None


class OverlayController:
    """持有可热启停的覆盖层服务（开关变动且游戏未运行时无需重启管理器）。"""

    def __init__(self, ports: _ports.Ports, api: Any) -> None:
        self._ports = ports
        self._api = api
        self._service: Any = standby(ports, api)

    def start(self) -> None:
        if self._service is not None:
            self._service.start()

    def sync(self, enabled: bool) -> bool:
        """根据开关状态立即启用或停用覆盖层待命。返回是否完成热切换。"""
        if not enabled:
            service = self._service
            self._service = None
            if service is not None:
                try:
                    service.shutdown()
                except Exception:  # noqa: BLE001
                    pass
            return True
        if self._service is not None:
            return True
        service = standby(self._ports, self._api)
        if service is None:
            return False
        self._service = service
        service.start()
        return True

    def set_hotkey(self, hotkey: str) -> str:
        """热更新面板呼出/收起热键；未启用服务时返回空串。"""
        service = self._service
        if service is None:
            return ""
        return str(service.set_hotkey(hotkey) or "")

    def shutdown(self) -> None:
        service = self._service
        self._service = None
        if service is not None:
            service.shutdown()

    def status(self) -> dict[str, Any]:
        if self._service is None:
            return {"started": False, "window": False}
        return self._service.status()


def create_controller(ports: _ports.Ports, api: Any) -> OverlayController:
    """创建并挂载覆盖层控制器，供设置页开关热启停。"""
    controller = OverlayController(ports, api)
    api._overlay_controller = controller
    return controller


def on_closing(service: Any) -> Callable[[], bool]:
    """关主窗时的收尾：**先停监督线程、再销毁面板窗口**，然后才允许关闭。

    ⚠️⚠️ 2026-11-29 用户实测「管理器启动不起来」的根因就在这里：
      面板窗口（hidden）还活着时关主窗口，pywebview 的 GUI 循环**不会退出**
      ⇒ 进程留在后台、继续持有 `.mc.lock` ⇒ 下一次启动被防多开挡掉
      （日志原文：`已有实例在运行 → 本次启动退出（防多开）`，用户看到的就是"点了没反应"）。
      所以关主窗口这一下，必须先把面板窗口销毁、把监督线程停掉。

    关窗口本身**不做任何拦截**（2026-10-03 用户拍板：「如果难搞就直接不要那个弹窗了」）：
    两版"关闭前确认"都会把 × 变成"点了没反应"——`closing` 返回 False 后 pywebview 已进入
    收尾流程，前端再 `await call(...)` 等不到返回。代价是下载中关窗口不再提示（已下载部分保留）。

    ⚠️ 返回值语义（pywebview `event.py` 的 `Event.set()`：`return len(false_values) != 0`）
      ⇒ **回调返回 False 才表示"取消关闭"**；返回 True / 不返回 = 允许关闭。
      所以这里必须返回 True（2026-11-29 一度改成 False，反而把 × 变成了"点了没反应"）。
    """

    def _on_closing() -> bool:
        try:
            if service is not None:
                service.shutdown()
        except Exception:  # noqa: BLE001
            pass
        return True

    return _on_closing
