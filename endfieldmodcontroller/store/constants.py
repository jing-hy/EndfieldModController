# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 商城（GameBanana / 香蕉网）的常量与实测判据 —— **纯数据**，不 import 任何实现。

用例层与接口层都 import 本模块（前者拿判据与上限、后者拿端点与超时），
但它自己不带副作用，所以不构成反向依赖。

为什么只走 apiv11（不抓网页）：香蕉网的 Mod 页面是**前端渲染**的，HTML 里没有下载地址；
而 `apiv11/*` 一次就把名称、作者、封面、分类、文件直链给全。JASM（同类成熟项目）也是这么做的
—— 全项目 grep 不到任何 HTML 解析库。这是"读思路不抄代码"的那类借鉴。

三个列表端点各有硬约束（2026-10-07 逐条实测，别照直觉改）：

* `Mod/Index`  —— **唯一能翻大页**的（`_nPerpage` 上限 50），而且**完全不支持排序**
  （`_sSort` 试了 22 个值一律 400，`_sOrder` 被静默忽略），也不能搜索；
* `Game/<gid>/Subfeed` —— **唯一能排序**的（`_sSort` 只认 new/updated/default），
  但每页**固定 15**（官方 Admin 在 bug 4905 里明说 "This was intentional"），
  且不加 `_csvModelInclusions=Mod` 会混进 Question/Tool（1165 条里只有 707 个 Mod）；
* `Util/Search/Results` —— 搜索专用，限定游戏**只能用 `_idGameRow`**
  （`_aFilters[Generic_Game]` 在这儿无效），`_sSearchString` 必填（空值 400），每页固定 15。

⇒ 结论直接决定了商城的分页策略：**浏览用 Mod/Index 拉全量（707 条 ≈ 15 页）落本地缓存，
排序/筛选在本地做**；"最新/最近更新"用 Subfeed；关键词用 Search。

合规（照香蕉网 ToS 的边界来）：ToS 没有禁止自动化访问、robots.txt 也没有 Disallow，但站方保留了
"restrict, suspend, or terminate your access … for any or no reason" 的权利，而且取到的每个 Mod 还可能
自带 `CC BY-NC-ND`（禁止再分发）。所以这里 ① **只拿元数据与链接、绝不镜像/重分发文件**（文件永远
实时从 `dl/<fileId>` 拉）；② 自报身份的 UA + 请求串行且间隔 ≥200ms（实测站点无任何速率头 ⇒ 只能保守）；
③ 卡片上必须显示作者与来源页链接（对外那层在 UI 里做）。
"""
from __future__ import annotations

# ── 端点与常量（全部来自 2026-10-07 实测）────────────────────────────────────
BASE_URL = "https://gamebanana.com/apiv11/"
ENDFIELD_GAME_ID = 21842

#: `Mod/Index` 的每页上限 —— 实测 51 直接 400（`_nPerpage cannot exceed 50`）。
PAGE_MAX = 50
#: `Subfeed` / `Search` 的每页固定值 —— 服务端写死，传什么都被忽略。
SUBFEED_PER_PAGE = 15

REQUEST_TIMEOUT = 20
#: 两次请求之间的最小间隔（秒）。站点实测没有任何速率限制头，只能自己保守。
REQUEST_INTERVAL = 0.2

INDEX_TTL_SECONDS = 24 * 3600          # 全量索引：一天一次足够
#: 索引**残缺**（有页没取到 / 条数不够）时的重试间隔 —— 残缺不该等一整天，
#: 但也不能每进一次商城就重拉十几页（那会让站点限流、用户只看到"一直转圈"）。
INDEX_INCOMPLETE_RETRY_SECONDS = 10 * 60
#: 索引单页最多重试几次（站点/线路抖一下不要整页丢掉，见 `usecases/store/index.py`）。
INDEX_PAGE_ATTEMPTS = 3
#: **顶部增量刷新**默认拉几页。实测 `Mod/Index` 第 1 页就是"最近更新"靠前的那批
#: （2026-11-07：Subfeed 最新的 15 条全在第 1 页里），所以 1 页 × 50 条足够覆盖
#: 打开商城前新增/刚更新的 Mod；比全量 16 页快一个数量级（实测 1 页约 2 秒）。
INDEX_HEAD_PAGES = 1
CATEGORIES_TTL_SECONDS = 7 * 24 * 3600  # 分类树（角色名单）：一周一次

#: 商城**缓存字段版本号**（全量索引与分类树共用）。
#:
#: ⚠️ 归一化口径一变（加字段、换档位），磁盘上的旧缓存就会让新前端读到旧字段 ——
#: 表现是"代码改了、界面没变"，而缓存文件本身完全正常，极难往缓存上想。
#: 2026-10-07 一天内连踩三次（先加 `thumb_big`、再加 `thumb_tiny`、最后加 `character_zh`，
#: 第三次才发现分类树**也有自己的缓存**）。所以：**每次动 `records.normalize()` 或分类树字段就 +1**。
STORE_SCHEMA = 1

#: NSFW 判据：`Mod/Index` 与 `Subfeed` 都带 `_sInitialVisibility`；实测 "hide" 就是被
#: 站点标为内容分级的那批（JASM 用同一条判据）。`_bHasContentRatings` 是它的旁证。
NSFW_VISIBILITY = "hide"

#: 根分类 id（与 `moddl.GAMEBANANA_ROOT_CATEGORIES` 同一份口径，别各写一套）。
SKINS_CATEGORY_ID = 35464
OPERATORS_CATEGORY_ID = 42770

#: `Mod/<id>?_csvProperties=…` 的**字段白名单**。
#:
#: ⚠️⚠️ 实测：**字段名写错会让整个请求 400**（没有"忽略未知字段"这种宽容），
#: 所以只能拼这一份实测确认过的；要加字段必须先真打一次请求验证，
#: 并做好"某个字段哪天变非法 ⇒ 整个详情接口挂掉"的回退（见 `usecases/store/detail.py`）。
CSV_PROPERTIES: tuple[str, ...] = (
    "_idRow", "_sName", "_sProfileUrl", "_sText", "_sDescription", "_sVersion",
    "_nLikeCount", "_nViewCount", "_nPostCount", "_nDownloadCount",
    "_tsDateAdded", "_tsDateModified", "_tsDateUpdated", "_bIsObsolete",
    "_aCategory", "_aSuperCategory", "_aSubmitter", "_aGame", "_aFiles",
    "_aPreviewMedia", "_sLicense",
)

#: 缩略图尺寸降级链 —— 不是每张图都有全部尺寸（实测同一 Mod 的第 2、3 张截图
#: 只有 `_sFile100`），所以必须逐级退，全没有才回退原图。
THUMB_KEYS: tuple[str, ...] = ("_sFile530", "_sFile220", "_sFile100")

#: 根分类的中文名（只有三个、站点也不常改，所以直接映射；角色则一律查表）
ROOT_NAMES_ZH = {"Skins": "皮肤", "UI": "界面", "Other/Misc": "其它"}

#: 降级用（本地服务起不来时走 data URI）的默认解码宽度。
#:
#: ⚠️ 正常路径**不再缩放**：站点自己就给了 530/800 两档（`_sFile530` / `_sFile800`），
#: 直接原样存盘最清晰也最省 CPU。曾经按 220 解码再显示在 320px 的框里 —— 那就是用户
#: 2026-10-07 看到的「图片清晰度太低」。
THUMB_WIDTH = 360
PREVIEW_WIDTH = 800

#: **全局**同时连图片 CDN 的上限 —— 所有批次共用这一道闸门。
#:
#: ⚠️⚠️ 2026-11-14 用户实测：「详情页第一张图能正常加载，后面的图不点进去就一直显示加载中」。
#: 拆开是两件事，这里负责第一件：**并发**。记忆里三次实测的结论是「6 路是甜点、
#: 12 路会让整批全部失败」（服务端按同 IP 并发连接数限制），而原来这个上限是**每个批次各 6 路**
#: —— 列表页的后台批次还没跑完时打开详情，就是 6 + 6 = 12 路，于是详情那几张原图
#: （实测单张 0.5~1 MB）在慢网下反复失败。现在**进程内总量**恒 ≤ 6，批次之间排队而不互相打死。
#: （前端那一侧的问题见 `frontend/src/pages/StorePage.vue` 里 `watchPending` 的注释。）
IMAGE_CONCURRENCY = 6
