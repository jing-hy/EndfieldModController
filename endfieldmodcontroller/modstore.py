# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 商城（GameBanana / 香蕉网）—— **门面与组合根**。

**这个模块只管"看到什么"**：列表 / 搜索 / 分类树 / 详情元数据 / 缩略图 / 更新判定。
"下载什么、怎么下"仍然全在 `moddl`（真实文件直链、按最新更新记录选文件）与
`api.start_mod_download()`（并行下载 → 解压入库 → 角色识别）里 —— 一行都不重写。

拆包后（2026-12-08，卡 #32）分三层，顺序与判断都不在这里：

    modstore.py（本文件）          门面与组合根：只 re-export 与注入端口
        ↓
    usecases/store/               顺序与判断：catalog / categories / detail / index / images
                                 + records（归一化）/ names（角色中文名）/ updates（更新判定）
        ↓ 只依赖
    usecases/store/ports.py       端口（Http / Files / Images / Aliases / Tasks）
        ↑ 实现
    adapters/store_ports.py       薄转发，零判断
        ↑ 转发到
    store/                        接口层：constants（端点与实测上限）/ errors / http（请求层）
                                 / paths（缓存落点）/ images（本地只读服务 + 并发闸门）

站点侧的三条硬约束、ToS 边界与"为什么只走 apiv11"全部写在 `store/constants.py` 的模块头；
改动前先读那一份，别照直觉改参数。

⚠️ **共享对象不能换**：`_SERVER`、`_IMAGE_SLOTS`、`_image_get` 与 `_INDEX_LOCK` 都指向
`store/` / `usecases/store/` 里的**同一对象**。`character_avatars` 直接用
`modstore._IMAGE_SLOTS` 与 `modstore._image_get`（头像与商城图片共用同一个 6 路闸门），
换成新对象就等于把并发上限悄悄翻倍 —— 2026-11-14 实测那样会让整批图全部失败。
"""
from __future__ import annotations

from typing import Any, Callable, Iterable

from .adapters.store_ports import build_ports
from .store.constants import (  # noqa: F401 —— 兼容面：调用方按 `modstore.X` 取这些常量
    BASE_URL, CATEGORIES_TTL_SECONDS, CSV_PROPERTIES, ENDFIELD_GAME_ID, IMAGE_CONCURRENCY,
    INDEX_HEAD_PAGES, INDEX_INCOMPLETE_RETRY_SECONDS, INDEX_PAGE_ATTEMPTS,
    INDEX_TTL_SECONDS, NSFW_VISIBILITY, PAGE_MAX, PREVIEW_WIDTH, REQUEST_INTERVAL,
    REQUEST_TIMEOUT, ROOT_NAMES_ZH, STORE_SCHEMA, SUBFEED_PER_PAGE, THUMB_KEYS,
    THUMB_WIDTH,
)
from .store.errors import StoreBadRequest, StoreUnreachable
from .store import images as _images_iface
from .store.http import user_agent
from .store.images import ThumbServer
from .store.paths import categories_path, index_path, scan_path, thumb_path, thumb_root

#: ⚠️ **共享对象**（`character_avatars` 直接按 `modstore.X` 用），必须原样转出 ——
#: 换成新对象就等于把"头像 + 商城图片共用一道 6 路闸门"悄悄拆掉（2026-11-14 实测翻倍会整批失败）。
_SERVER = _images_iface._SERVER
_IMAGE_SLOTS = _images_iface._IMAGE_SLOTS
_image_get = _images_iface.image_get
from .usecases.store import catalog as _catalog
from .usecases.store import categories as _categories
from .usecases.store import detail as _detail
from .usecases.store import images as _images
from .usecases.store import index as _index
from .usecases.store import names as _names
from .usecases.store import records as _records
from .usecases.store.index import index_state
from .usecases.store.ports import Cancel, Logger, Progress
from .usecases.store.records import (category_counts, is_nsfw, merge_index_items,
                                     preview_image, sort_items, thumb_url)
from .usecases.store.updates import compare_updates, parse_download_time

#: 组合根注入的那组端口（进程内一份：`names` 的查表缓存按它做键，换掉就得重建表）。
_PORTS_SINGLETON: Any = None


def _PORTS() -> Any:
    global _PORTS_SINGLETON
    if _PORTS_SINGLETON is None:
        _PORTS_SINGLETON = build_ports()
    return _PORTS_SINGLETON


# ── 纯函数（无端口、同签名直出）─────────────────────────────────────────────
def normalize(raw: dict) -> dict:
    """把列表记录归一化成界面直接可用的形状（三个端点的字段差异在这里抹平）。"""
    return _records.normalize(raw, character_zh=_names.resolver(_PORTS()))


def chinese_character(name: str) -> str:
    """香蕉网的英文角色名 → 中文显示名（对不上就原样返回，不猜）。"""
    return _names.chinese_character(_PORTS(), name)


# ── 列表 / 搜索（三个端点的顺序与参数在用例层）───────────────────────────────
def list_mods(page: int = 1, per_page: int = PAGE_MAX, category: int = 0,
              *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """按游戏（可再按分类）翻页 —— 商城的"浏览全部"（**不支持排序**，排序在本地做）。"""
    return _catalog.list_mods(_PORTS(), page, per_page, category,
                              timeout=timeout, cancel=cancel)


def list_recent(page: int = 1, sort: str = "new",
                *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """最新 / 最近更新 —— **唯一能排序**的端点（每页固定 15，传什么都改不了）。"""
    return _catalog.list_recent(_PORTS(), page, sort, timeout=timeout, cancel=cancel)


def search(query: str, order: str = "best_match", page: int = 1,
           *, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """关键词搜索（空搜索词就地拒绝，不发无效请求）。"""
    return _catalog.search(_PORTS(), query, order, page, timeout=timeout, cancel=cancel)


# ── 分类树 ───────────────────────────────────────────────────────────────────
def categories(*, timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None) -> dict:
    """根分类 + 角色名单（商城的两个下拉框）。"""
    return _categories.categories(_PORTS(), timeout=timeout, cancel=cancel)


def load_categories(config: Any, *, ttl: int = CATEGORIES_TTL_SECONDS, force: bool = False,
                    timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None,
                    log: Callable[[str], None] | None = None) -> dict:
    """分类树（带缓存 + 失败静默回退；schema 对不上就不当可用）。"""
    return _categories.load_categories(_PORTS(), config, ttl=ttl, force=force,
                                       timeout=timeout, cancel=cancel, log=log)


# ── 详情 ─────────────────────────────────────────────────────────────────────
def detail(mod_id: int, *, timeout: int = REQUEST_TIMEOUT,
           cancel: Cancel = None) -> dict:
    """单个 Mod 的详情（含完整文件列表；白名单字段漂移时回退全量接口）。"""
    return _detail.detail(_PORTS(), mod_id, timeout=timeout, cancel=cancel)


# ── 图片 ─────────────────────────────────────────────────────────────────────
def prepare_images(config: Any, urls: Iterable[str], *, timeout: int = 20,
                   workers: int = 6, background: bool = False,
                   log: Callable[[str], None] | None = None) -> dict:
    """确保这批图都在本地，并返回可直接给 `<img src>` 的本地 URL。"""
    return _images.prepare_images(_PORTS(), config, urls, timeout=timeout,
                                  workers=workers, background=background, log=log)


# ── 索引 ─────────────────────────────────────────────────────────────────────
def load_index(config: Any) -> dict:
    """读本地索引（读不到/坏了当空；schema 对不上也当没有）。"""
    return _index.load_index(_PORTS(), config)


def index_age(config: Any) -> float:
    """这份索引距今多少秒。"""
    return _index.index_age(_PORTS(), config)


def build_index(*, pages: int = 0, per_page: int = PAGE_MAX,
                timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None,
                progress: Progress = None, log: Logger | None = None) -> dict:
    """把所有 Mod 拉一遍（每页失败重试，仍失败就如实标记残缺，不 fail-fast）。"""
    return _index.build_index(_PORTS(), pages=pages, per_page=per_page, timeout=timeout,
                              cancel=cancel, progress=progress, log=log)


def ensure_index(config: Any, *, ttl: int = INDEX_TTL_SECONDS, force: bool = False,
                 cancel: Cancel = None, progress: Progress = None,
                 log: Logger | None = None) -> dict:
    """确保索引可用：新鲜直接用；残缺按 10 分钟重试；拉失败回退旧缓存。"""
    return _index.ensure_index(_PORTS(), config, ttl=ttl, force=force, cancel=cancel,
                               progress=progress, log=log)


def head_refresh(config: Any, *, pages: int = INDEX_HEAD_PAGES, per_page: int = PAGE_MAX,
                 timeout: int = REQUEST_TIMEOUT, cancel: Cancel = None,
                 log: Logger | None = None) -> dict:
    """顶部**增量**刷新：只拉最上面几页，其余条目一条都不动。"""
    return _index.head_refresh(_PORTS(), config, pages=pages, per_page=per_page,
                               timeout=timeout, cancel=cancel, log=log)


#: 索引缓存的读-改-写锁（与用例层是**同一对象**，`_INDEX_LOCK` 被测试与调用方直接引用）。
_INDEX_LOCK = _index._INDEX_LOCK

__all__ = [
    "BASE_URL", "ENDFIELD_GAME_ID", "PAGE_MAX", "SUBFEED_PER_PAGE", "CSV_PROPERTIES",
    "REQUEST_TIMEOUT", "REQUEST_INTERVAL", "IMAGE_CONCURRENCY",
    "INDEX_TTL_SECONDS", "INDEX_INCOMPLETE_RETRY_SECONDS", "INDEX_PAGE_ATTEMPTS",
    "INDEX_HEAD_PAGES", "CATEGORIES_TTL_SECONDS", "STORE_SCHEMA", "NSFW_VISIBILITY",
    "THUMB_KEYS", "THUMB_WIDTH", "PREVIEW_WIDTH", "ROOT_NAMES_ZH",
    "StoreUnreachable", "StoreBadRequest",
    "user_agent", "normalize", "thumb_url", "preview_image", "is_nsfw",
    "list_mods", "list_recent", "search", "sort_items",
    "categories", "load_categories", "categories_path",
    "detail",
    "index_path", "load_index", "index_age", "build_index", "ensure_index",
    "head_refresh", "index_state", "category_counts", "merge_index_items",
    "compare_updates", "parse_download_time", "scan_path",
    "thumb_root", "thumb_path", "prepare_images", "ThumbServer",
]
