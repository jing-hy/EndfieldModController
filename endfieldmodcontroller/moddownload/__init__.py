# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载的**接口层**：怎么动手（下载 / 取数 / 认文件头 / 命名 / 侧车 / 香蕉网 / 路径）。

    usecases/moddl/      顺序与判断（收哪些地址、能不能解压、这一版要下哪些文件）
            ↓ 只依赖
    usecases/moddl/ports.py   端口（Protocol）
            ↑ 实现
    moddownload/         本包：真实现
    adapters/moddl_ports.py   薄转发到本包，零判断

⚠️ 本包不 import `usecases/`、`adapters/`，也不 import 门面 `moddl`：
接口层反向依赖用例层 = 分层被踩穿。
"""
