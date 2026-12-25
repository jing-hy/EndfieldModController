# SPDX-License-Identifier: AGPL-3.0-only
"""商城缓存落在哪 —— **纯路径推导**，不读不写。

为什么单独一个模块：索引、分类树、批量扫描结果、图片缓存各有自己的落点，
而"落在哪"是本模块对外承诺的一部分（旧版本留下的缓存要能被新代码认出来）。
写盘与建目录仍在 `usecases/store/` 通过端口做。
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


def categories_path(config: Any) -> Path:
    """分类树缓存（根分类 + 角色名单，TTL 一周）。"""
    return Path(config.runtime_path) / "_state" / "modstore_categories.json"


def scan_path(config: Any) -> Path:
    """批量扫描（库里已装的 Mod 有没有新版）的结果落盘处 —— 换页/重启后还能看到上次结论。"""
    return Path(config.runtime_path) / "_state" / "modstore_updates.json"


def index_path(config: Any) -> Path:
    """全量索引（本地排序 / 批量更新扫描都靠它）。"""
    return Path(config.runtime_path) / "_state" / "modstore_index.json"


def compat_path(config: Any) -> Path:
    """商城兼容性初筛结果缓存（仅记录已识别为「可能不支持」的条目）。"""
    return Path(config.runtime_path) / "_state" / "modstore_compat.json"


def thumb_root(config: Any) -> Path:
    """图片缓存目录（`ThumbServer` 只服务这个目录）。"""
    return Path(config.runtime_path) / "cache" / "modstore" / "thumbs"


def thumb_path(config: Any, url: str) -> Path:
    """图片缓存文件（**按源 URL 哈希**命名，存的是站点给的**原图字节**）。

    用 URL 做键（不是 mod id）：详情页一个 Mod 有多张预览图，用 id 会互相覆盖；
    不同尺寸档（530 / 800）本身就是不同 URL，天然分开存。
    """
    digest = hashlib.sha1(str(url).encode("utf-8")).hexdigest()[:16]
    return thumb_root(config) / f"{digest}.jpg"
