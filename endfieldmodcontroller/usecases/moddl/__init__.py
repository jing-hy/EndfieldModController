# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载的**用例层**：只要不要做、做什么（纯判断，不碰网络 / 磁盘 / 线程）。

    usecases/moddl/download.py  唯一顺序：确认地址 → 取名 → 挑落点 → 下载 → 补后缀 → 交回调用方
            ↓ 只依赖
    usecases/moddl/ports.py     端口（Protocol，由接口层实现、组合根注入）

其余判断按主题分文件：`urls`（收哪些地址、文件名怎么推）、`formats`（能不能自动解压）、
`errors`（这条失败算不算网太慢）、`gamebanana`（Mod id / 分类 / 更新记录 / 这一版要下什么）、
`tasks`（计数口径）、`models`（纯数据）。

⚠️ 本包不 import `os` / `subprocess` / `winreg` / `urllib`，也没有裸 `open()`：
这些"怎么动手"一律经端口向接口层要。
"""
