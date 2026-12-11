# SPDX-License-Identifier: AGPL-3.0-only
"""覆盖层窗口的**接口层**：怎么动手（Win32 句柄 / 屏幕与光标 / 窗口样式与显隐 / 热键 / 页面位置 / 进程模块）。

    usecases/overlay/           顺序与判断（该不该出现、贴哪、显示还是隐藏）
    usecases/panel/             面板动作（读清单、切档、补记、节流、合并重载）
            ↓ 只依赖
    usecases/overlay/ports.py   端口（Protocol）
            ↑ 实现
    adapters/overlay_ports.py   薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `overlay_host`：
接口层反向依赖用例层 = 分层被踩穿。
"""

