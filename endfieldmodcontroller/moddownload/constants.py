# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载的**纯数据**：落地目录名、可解压后缀、卡死秒数、慢网阈值、香蕉网 API 与三个根分类 id。

这一层不碰网络 / 磁盘 / 线程，供接口层 `moddownload/*` 与用例层 `usecases/moddl/*` 共用 ——
用例层对接口层的唯一例外就是 `import moddownload.constants`（结构守护测试钉住）。
"""
from __future__ import annotations

import re

# 能自动解压的格式 —— **必须与 `api.IMPORT_SUFFIXES` 保持一致**
# （拖入导入支持的格式就是这几种；两边不一致会出现"拖入能导入、下载却说不能解压"）
EXTRACTABLE_SUFFIXES: tuple[str, ...] = (".zip", ".7z", ".rar")

#: 下载信息侧车（写在 Mod 自己的文件夹里，给人看的）
DOWNLOAD_INFO_NAME = "download-info.json"


class Stopped(Exception):
    """用户点了「暂停 / 终止」—— **不是失败**，上层要按"用户停的"收尾。

    与 `net.constants.Cancelled` 同一职责：接口层把它翻译成本类型，于是用例层不必
    认识 `fastnet`（它只认识本文件的纯数据）。
    """


# 按**内容**认压缩包（很多下载地址根本不含文件名 —— 香蕉网的 `/dl/<id>` 就是纯数字）。
# 现场（用户 2026-10-02）：`https://gamebanana.com/dl/1820618` 下回来 6.9 MB，
# 前 8 字节是 `Rar!\x1a\x07\x01\x00`（RAR5），却因为文件名叫 `1820618` 没有后缀，
# 被判成「需手动解压」—— **整个包白下了**。
MAGIC_SUFFIXES: tuple[tuple[bytes, str], ...] = (
    (b"Rar!\x1a\x07\x01\x00", ".rar"),     # RAR5
    (b"Rar!\x1a\x07\x00", ".rar"),         # RAR4
    (b"PK\x03\x04", ".zip"),               # ZIP
    (b"PK\x05\x06", ".zip"),               # 空 ZIP
    (b"7z\xbc\xaf\x27\x1c", ".7z"),
    (b"\x1f\x8b", ".gz"),
)

# Mod 下载专用的"这条线路还能不能救"阈值。
# fastnet 默认 0.3 MB/s（给 GitHub 组件用的 —— 那边有镜像可换，极慢就该换线路）；
# 而 Mod 下载面对的是**没有镜像**的站点（香蕉网等），判死就等于用户下不到东西。
# 实测（用户 2026-10-02，开 VPN）：探测只有 **0.036 MB/s**，而实际能跑到 **0.229 MB/s**
# —— 探测值明显偏低（首字节延迟占大头），拿它判死会误杀。所以这里**干脆不判死**：
# 慢就慢慢下（有进度条、可以取消），至少文件能下完。
MOD_DOWNLOAD_DEAD_MBPS = 0.0

# 长时间没有任何数据往来就判定"卡死"（秒）。用户 2026-10-02 实测遇到任务永远挂着
# "下载中"、进度 0/0、也没速度 —— 界面必须能自己收尾。5 分钟是"零字节增长"的阈值，
# 正常慢速下载（实测 0.12~0.23 MB/s）每几秒就会有字节进来，不会误伤。
MOD_DOWNLOAD_STALL_SECONDS = 300

# ── 香蕉网（GameBanana）──────────────────────────────────────────────────────
# 为什么走 **apiv11 而不是抓网页**：那个页面是前端渲染的，HTML 里没有直接的下载地址；
# 而 `apiv11/Mod/<id>/ProfilePage` 一次就给全 —— 真实文件名、每个文件的下载直链、
# 封面图、所属游戏、作者、版本、点赞数。
GAMEBANANA_API = "https://gamebanana.com/apiv11/Mod/{mod_id}/ProfilePage"
# 只认 **Mod 页面**地址；`/dl/<id>` 是**文件直链**（本来就指向文件），当普通链接下即可 ——
# 拿文件 id 去查 Mod API 只会 404，会把一个好链接误报成"访问不上"。
GAMEBANANA_PATH_RE = re.compile(r"^/mods/(?:download/)?(\d+)(?:/|$)")
# 更新记录（Updates）接口 —— **"这一版需要下什么"的权威来源**。
GAMEBANANA_UPDATES_API = "https://gamebanana.com/apiv11/Mod/{mod_id}/Updates"
EXTRA_TIMEOUT = 25

# ⚠️ 小于这个大小的文件视为**配套小文件**（作者单独发的 `_Core.ini` / 补丁 ini 之类）。
# 很多 Mod 的「主包 + 配套」是**分开的文件**，只下主包会缺关键 ini、装上去毫无效果
#（2026-10-03 实测：CharacterChange 1.3.1 缺 `_Core.ini`，作者在 Read me 里明写需要它，
#  而它作为 `_core_2.zip`(275 B) 单独挂在同一个 Mod 页面上）。
AUX_FILE_MAX_BYTES = 2 * 1024 * 1024

# ── 网站分类（"这是皮肤还是 UI"）─────────────────────────────────────────────
# 用户 2026-10-04 要求：「把 mod 在香蕉网中的分类接入管理器的分类」。
#
# 实测（2026-10-04，把终末地全部 **695** 个 Mod 拉下来逐条统计）：
#   * `Mod/<id>/ProfilePage` 给 `_aCategory`（叶子 / 直接分类）与 `_aSuperCategory`
#     （它的父级，**可以为空**）；列表与搜索接口反而直接给根分类 `_aRootCategory`。
#   * 终末地只有三个**根**分类：Skins(35464) / UI(42706) / Other-Misc(42780)，
#     而且 **100% 的 Mod 都带分类**（没有"未分类"漏网）。
#   * ⚠️ **光看 `_aSuperCategory` 定不了根**：UI 与 Other/Misc 类 Mod 的 super 是空的，
#     而 `Skins → Operators → 角色` 的 super 是 `Operators`(42770) 而不是 `Skins`。
#   * ⚠️ **别硬编码叶子 id**：它们会随新角色增长（Arcane 47395 / Liino 48075 /
#     Typhoeus 48868 都是后加的）。所以只硬编码 3 个根，其余靠"根的直接子分类"映射回去。
GAMEBANANA_ROOT_CATEGORIES = {35464: "Skins", 42706: "UI", 42780: "Other/Misc"}
GAMEBANANA_SKINS_CHILDREN = {42770, 42771, 42772, 42778, 42779}
