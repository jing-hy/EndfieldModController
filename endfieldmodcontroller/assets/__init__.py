# SPDX-License-Identifier: AGPL-3.0-only
"""随包资产的**接口层**：怎么动手（候选根与清单、分卷解压与原子落位、fatbin 探测、zip 解包校验）。

    usecases/assets/          顺序与判断（要不要展开、选哪份运行库、按什么顺序修基线）
            ↓ 只依赖
    usecases/assets/ports.py  端口（Protocol，**由用例层声明**）
            ↑ 实现
    assets/                   本包：真实现（文件 / 压缩包 / 下载 / 探测）
    adapters/assets_ports.py  薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `runtime_assets`：
接口层反向依赖用例层 = 分层被踩穿（延迟 import / 反射绕开也一样）。

接口层只放"怎么动手"，判据一律在 `usecases/assets/` —— 唯一的例外是本包
`constants.py` / `models.py`：纯数据（零 IO、零判断），用例层可以 import 形状，
与 `dlss5/constants.py` 同一口径。
"""
