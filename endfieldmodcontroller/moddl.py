# SPDX-License-Identifier: AGPL-3.0-only
"""Mod 下载：粘贴网址 → 并行下到临时目录 → 能解压的自动解压进库 —— **门面**。

用户 2026-10-02 原话：「在 mod 库页按钮下面加一个 mod 下载，**下载进临时文件夹**，
**能解压的解压进库**，**不能解压的提示用户需要手动解压**，**并行多线程下载**」，
并明确下载源 = **「给个输入框输入网址」**（不是内置清单）。

分层（2026-12-12 v2 重构 · 卡 #45）：
* **顺序与判断** —— `usecases/moddl/`（`download` 的唯一顺序、`urls` 收哪些地址、
  `formats` 能不能自动解压、`errors` 算不算网太慢、`gamebanana` 这一版要下哪些文件、
  `tasks` 计数口径）；
* **「怎么动手」** —— `moddownload/`（落盘下载、取 JSON、认文件头、唯一命名、侧车、
  香蕉网取数、下载目录与续传产物清理）；
* **端口与组合根** —— `usecases/moddl/ports.py` + `adapters/moddl_ports.py`，本文件注入。

为什么这里还是按旧名 re-export：`api/mixins/download.py` 与 `store.py` 按名字取用 20+ 处，
名字漂移会变成运行时 AttributeError。真正的实现在两个子包里。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Iterable

from .adapters.moddl_ports import build_ports as _build_ports
from .moddownload import http as _http_iface
from .moddownload import naming as _naming
from .moddownload import paths as _paths
from .moddownload import sidecar as _sidecar
from .moddownload import sniff as _sniff
from .moddownload.constants import (  # noqa: F401
    AUX_FILE_MAX_BYTES,
    DOWNLOAD_INFO_NAME,
    EXTRACTABLE_SUFFIXES,
    EXTRA_TIMEOUT,
    GAMEBANANA_API,
    GAMEBANANA_ROOT_CATEGORIES,
    GAMEBANANA_SKINS_CHILDREN,
    GAMEBANANA_UPDATES_API,
    MOD_DOWNLOAD_DEAD_MBPS,
    MOD_DOWNLOAD_STALL_SECONDS,
)
from .usecases.moddl import download as _download
from .usecases.moddl import errors as _errors
from .usecases.moddl import formats as _formats
from .usecases.moddl import gamebanana as _gamebanana
from .usecases.moddl import tasks as _tasks
from .usecases.moddl import urls as _urls
from .usecases.moddl.errors import GameBananaUnreachable  # noqa: F401

Progress = Callable[[int, int], None] | None

# 纯判断与纯数据是**同一个对象**（patch 与状态共享才不会失真）：
looks_like_slow = _errors.looks_like_slow
keeps_partial = _errors.keeps_partial
is_extractable = _formats.is_extractable
suffix_of = _urls.suffix_of
gamebanana_category = _gamebanana.category
split_mod_files = _gamebanana.split_mod_files
summarize = _tasks.summarize
sniff_suffix = _sniff.sniff_suffix
unique_path = _naming.unique_path
loads_tolerant = _http_iface.loads_tolerant_json
_cleanup_partial = _paths.discard_partial


def downloads_dir(config: Any) -> Path:
    """下载落地目录（临时文件夹）：`<数据根>/runtime/downloads`。"""
    return _paths.downloads_dir(config)


# ── 编排 wrapper：**组合根**在这里注入端口（顺序与判断在 usecases/moddl，不在这）──
def parse_urls(text: str | Iterable[str]) -> list[str]:
    """从输入框文本里挑出合法链接（只收 http/https，去重且保持顺序）。"""
    return _urls.parse_urls(_build_ports(), text)


def file_name_from(url: str) -> str:
    """从 URL 末段推断落盘文件名（推不出就给 `mod_<hash8>`，不猜）。"""
    return _urls.file_name_from(_build_ports(), url)


def ensure_known_suffix(path: Path) -> Path:
    """后缀不认识但内容认识 → 改名补上后缀（否则会被判「需手动解压」）。"""
    return _formats.ensure_known_suffix(_build_ports(), Path(path))


def gamebanana_id(url: str) -> int | None:
    """认得香蕉网的 **Mod 页面**地址就返回 Mod id（`/dl/<文件id>` 不算）。"""
    return _gamebanana.gamebanana_id(_build_ports(), url)


def gamebanana_updates(mod_id: int, *, timeout: int = EXTRA_TIMEOUT,
                       cancel: Any = None) -> list[dict]:
    """取一个 Mod 的更新记录（最新在前）；取不到返回空列表。"""
    return _gamebanana.updates(_build_ports(), int(mod_id), timeout=timeout, cancel=cancel)


def gamebanana_profile(mod_id: int, *, timeout: int = EXTRA_TIMEOUT,
                       cancel: Any = None) -> dict:
    """取一个 Mod 的元数据（真实直链 + 封面 + 网站分类 + 这一版要下什么）。

    访问不上时抛 `GameBananaUnreachable`（给用户看的是"检查 VPN"）；用户点的
    暂停/终止原样抛（那不是网络错误）。
    """
    return _gamebanana.profile(_build_ports(), int(mod_id), timeout=timeout, cancel=cancel)


def download_cover(url: str, dest_dir: Path, *, timeout: int = EXTRA_TIMEOUT,
                   cancel: Any = None) -> Path | None:
    """把封面图下到临时目录；失败/叫停返回 None（图只是锦上添花）。"""
    return _gamebanana.download_cover(_build_ports(), url, Path(dest_dir), timeout=timeout,
                                      cancel=cancel)


def download(url: str, dest_dir: Path, *, progress: Progress = None,
             timeout: int = 600, log: Callable[[str], None] | None = None,
             name: str = "", parallel: bool | None = None,
             cancel: Any = None, keep_partial: bool | Callable[[], bool] = False
             ) -> tuple[Path | None, str, bool]:
    """把 url 下到 dest_dir；返回 (路径, 错误信息, 是否"网太慢/连不上")。

    走 `dependencies._http_get` → `fastnet.download`：慢时自动并发分块、直连不通自动换镜像，
    断点续传与 sha256 校验都在那条链路里，**这里不重复实现**。第三个返回值是给前端用的：
    慢到被放弃要提示开 VPN，而不是只说失败。
    """
    return _download.download(_build_ports(), url, Path(dest_dir), progress=progress,
                              timeout=timeout, log=log, name=name, parallel=parallel,
                              cancel=cancel, keep_partial=keep_partial)


def write_download_info(mod_dir: Path, *, source_url: str = "", file_url: str = "",
                        file_name: str = "", title: str = "", author: str = "",
                        version: str = "", game: str = "", page: str = "",
                        site: str = "", site_category: str = "") -> Path | None:
    """往**这个 Mod 自己的文件夹**里写一份「从哪下的、什么时候下的」。"""
    return _sidecar.write_download_info(
        Path(mod_dir), source_url=source_url, file_url=file_url, file_name=file_name,
        title=title, author=author, version=version, game=game, page=page, site=site,
        site_category=site_category)


__all__ = [
    "AUX_FILE_MAX_BYTES", "DOWNLOAD_INFO_NAME", "EXTRACTABLE_SUFFIXES", "EXTRA_TIMEOUT",
    "GAMEBANANA_API", "GAMEBANANA_ROOT_CATEGORIES", "GAMEBANANA_SKINS_CHILDREN",
    "GAMEBANANA_UPDATES_API", "GameBananaUnreachable", "MOD_DOWNLOAD_DEAD_MBPS",
    "MOD_DOWNLOAD_STALL_SECONDS", "_cleanup_partial", "download", "download_cover",
    "downloads_dir", "ensure_known_suffix", "file_name_from", "gamebanana_category",
    "gamebanana_id", "gamebanana_profile", "gamebanana_updates", "is_extractable",
    "loads_tolerant", "looks_like_slow", "keeps_partial", "parse_urls", "sniff_suffix",
    "split_mod_files", "suffix_of", "summarize", "unique_path", "write_download_info",
]
