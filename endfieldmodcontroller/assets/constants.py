# SPDX-License-Identifier: AGPL-3.0-only
"""随包资产的**纯数据常量**（零 IO、零判断）—— 接口层与用例层共用同一份口径。

放在这里而不是散在门面里，是为了让"判据只有一个来源"：用例层判断用哪一份运行库、
基线比对算多少字节、打包脚本切多少分卷，读的都是本文件。
"""
from __future__ import annotations

# 资产组：目录名 → 说明（都解压到 dlss5_dir）
ASSET_GROUPS: dict[str, str] = {
    "nvngx": "NVIDIA DLSS 运行库（随包，压缩分卷）",
    "dlss5": "DLSS5 组件包（随包内置：第一人称插件 + 面板汉化 + NR 引擎 7.0.0-rc8）",
}
MANIFEST_NAME = "manifest.json"
CHUNK = 1 << 22
TMP_SUFFIX = ".mc-tmp"

# 哈希校验只对小资产做：`nvngx_dlss.dll`(59 MB) / `nvngx_dlssnr.dll`(165 MB) 全量 sha256
# 每次自检要读两百多 MB，会把"一键启动"拖慢好几秒 —— 大文件只比大小；几个 addon
# （合计约 6 MB）才逐个校验内容，"大小对但内容被换过"就能查出来了。
MAX_HASH_BYTES = 16 << 20

# ---------------------------------------------------------------------------
# 随包组件基线校验（2026-09-30 加）
# ---------------------------------------------------------------------------
# 「DLSS5-Feeder」是在线组件（不随包、由 dlss5_fetcher 安装），所以它的基线写在这里。
# ⚠ 2026-09-30 实测更正：**0.1.0（76,800 B）与 1.18.0-beta.1（332,800 B）在终末地上都能
# 正常出帧**（modtest 实测：1.18 从 13:19 跑到 13:22、frame 7200、35 fps、NGX 310.8），
# 所以"与随包不同"**只是差异提示，不是故障判定** —— 别再写"1.18 不会出帧"这种断言
# （此前 README 与自检文案都这么写，是错的）。真不出帧时要看 dlss5-feed.log 与面板 NR 帧。
FEED_NAME = "dlss5-feed.addon64"
FEED_BASELINE_SIZE = 76_800
FEED_BASELINE_SHA256 = "6ea59b3237ed9f1e2bdc6e258518347ccb7e03dfdc2f96fc08addc8974527dad"
# **已知可用的 feed 版本集合**（按字节数认）。它是在线组件，「一键安装/更新全部组件」
# 本来就会装上游最新版 —— 所以"**不等于随包那一版**"**不算异常**，只有落在集合之外才提醒。
#   76,800  = 0.1.0（随包那一版，"built Aug 29"）
#   332,800 = 1.18.0-beta.1（上游 2026-09-29 发布；09-30 与 10-02 两次实测在终末地上正常出帧）
#   344,064 = 1.18.0-beta.2（上游 2026-10-06 04:30 发布）
#             ★ 2026-10-07 本机实测：**正常** —— ReShade 日志
#               `Registered add-on "DLSS 5 Feed 1.18.0-beta.2" v1.18.0.2`，
#               NR `inline feature 18 evaluation succeeded (count=1 → count=60)`，
#               游戏 `Player.log` 444 行、正常退出收尾（非早退）。
#             ⚠️ 这条实测是必要的：此前集合停在 10-02，而 beta.2 是 10-06 发的，
#               **落在集合外** ⇒ 每次自检都报"不在已知可用的版本里"（纯噪音，用户 10-02
#               就为此抱怨过一次），且会让人误以为"上游新版有问题"。**实测不支持这个推断**：
#               那次反馈者崩溃的诱因另有其因（他跑 v1.0.28，而"数据根优先 ⇒ 拿不到新随包资产"
#               的修复在 v1.0.29）。
FEED_KNOWN_GOOD_SIZES = (76_800, 332_800, 344_064)

# 运行时清单里算 sha256 的上限。比 `MAX_HASH_BYTES` 大得多：`nvngx_dlssnr.dll` 有 165 MB，
# 而它恰恰是最需要留指纹的那个（2026-09-30 一整轮误判就是因为它被换过）。
INVENTORY_HASH_LIMIT = 512 << 20

# ---------------------------------------------------------------------------
# DLSS5 神经渲染运行库：按显卡架构自动选变体（2026-10-05 新增）
# ---------------------------------------------------------------------------
# 背景（用户 2026-10-05 原话）：「把目前管理器采用的 dlss5 方案换成现在这个，
# 去掉所有对非 50 系的锁」+「不论任何支持的型号，都能相同步骤一键启动」。
#
# DLSS5 的神经渲染代码跑在 `nvngx_dlssnr.dll` 里，而那份运行库是**按 CUDA 架构分别
# 编译**的 —— NVIDIA 官方那份只带 sm_120（Blackwell）。本项目实测的三份候选：
#
#   变体        来源                            内含内核（fatbin 记录，2026-10-05 实测）
#   official    310.8.0（NVIDIA 官方）          sm_120 ×30
#   rtx40       310.8.0-RTX40（社区重定向）     sm_89 ×15 + sm_120 ×30
#   sf          310.8.SF-v2（社区 FP16 路径）   sm_75 ×15 + sm_86 ×15 + sm_89 ×15 + sm_120 ×23
#
# **随包 `official` + `sf` 两份即可覆盖 RTX 20/30/40/50 全部受支持型号** ⇒ 一键启动
# 永远不需要为运行库下载任何东西（四种机器走完全同一条链、耗时同量级）。
# `rtx40` 是 40 系的**可选优化**（依赖页下载）：不装也完整可用，装了一键启动自动切到它。
DLSSNR_TARGET = "nvngx_dlssnr.dll"
DLSSNR_MARKER = ".dlssnr_variant.json"
# 目标架构 → 候选变体优先级（取第一个"在位且含本机架构"的）
DLSSNR_ORDER: dict[int, tuple[str, ...]] = {
    120: ("official", "sf", "rtx40"),
    89: ("rtx40", "sf", "official"),
    86: ("sf", "official", "rtx40"),
    75: ("sf",),
}
# CUDA fatbin 魔数（0xBA55ED50 小端）与已知 sm 号（同上游工具的判据集合）
_FATBIN_MAGIC = (0xBA55ED50).to_bytes(4, "little")
_KNOWN_SM = frozenset({75, 80, 86, 87, 89, 90, 100, 120, 121})

# 已退役的随包 NR 引擎（2026-10-06：由 4.70 换成官方 7.0.0-rc8）。
# 为什么必须**主动搬走**而不是只报出来：ReShade 会加载底座根目录里的**所有** `*.addon64`，
# 而两个 neural addon 同装时**两个都不工作**（DLSS5-Feeder 原话：
# "Never install two neural add-ons … it does nothing at all for the whole session"）；
# 且旧版 4.70 在驱动 616.64 及以上会 evaluate 崩在 NVIDIA 自己的 `nvngx_dlssnr.dll`
# （Feeder issue #54，官方矩阵 0/300）。用户升级后旧文件会留在原地
# ⇒ 不搬走就等于"升级了还是坏的"。
RETIRED_NR_ADDONS = ("renodx-dlss5-4.7.addon64", "renodx-dlss5-4.7_汉化.addon64")
# 匹配用的通配（覆盖中文/拼音等历史命名：`_汉化` / `_hanhua` / 无后缀）
RETIRED_NR_GLOB = "renodx-dlss5-4.7*.addon64"
# 换代后**新** NR 引擎在随包清单里的条目名 —— 退役模块用它校验
# "停用了旧的之后，新的到底在不在清单里"；不在就说明这台机器的 `assets\` 是旧的一份
# （换 exe 不会更新它），必须明确报警而不是照旧清单把旧的装回去（2026-10-06 定案）。
NEW_NR_ENTRY = "renodx-dlss5.addon64"
RETIRED_DIR = "_retired_addons"

# ---------------------------------------------------------------------------
# 资产包：单文件 exe 用户没有本地 assets 时，从 Release 拉一次
# ---------------------------------------------------------------------------
BUNDLE_PATTERN = "assets-bundle"
BUNDLE_STALE_SECONDS = 24 * 3600

#: addon 的"停用区"目录名 —— 与 `launcher.ADDON_DISABLED_DIR` **必须同一个值**
#: （这里不直接 import launcher，避免模块级循环依赖；两处都改才算改）。
ADDON_DISABLED_DIR = "_disabled"
