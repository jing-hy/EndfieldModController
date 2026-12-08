# SPDX-License-Identifier: AGPL-3.0-only
"""随包资产的**用例层**：顺序与判断（要不要展开、装哪一份运行库、怎么修基线）。

    usecases/assets/          本包：顺序（expand / install / bundle / importing / repair / retire）
            ↓ 只依赖
    usecases/assets/ports.py  端口（Protocol，由本层声明）
            ↑ 实现
    assets/                   接口层：真实现（文件 / 压缩包 / 下载 / 探测）
    adapters/assets_ports.py  薄转发 + 组合根

三条红线（`tests/architecture/test_assets_module_layout.py` 钉住）：

1. **领域不摸 OS**：本包不出现 `import os / subprocess / winreg / urllib / threading`，
   也不直接 open/读写文件 —— 一切落到端口；
2. **依赖单向**：本包不 import `adapters/`，也不 import 接口层的实现细节
   （只允许纯数据 `assets.constants` / `assets.models`）；
3. **端口由领域定**：`ports.py` 声明的每个方法都由 `adapters/assets_ports.py` 实现。
"""
