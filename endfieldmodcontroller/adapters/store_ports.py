# SPDX-License-Identifier: AGPL-3.0-only
"""商城的端口实现：把 `usecases/store/ports.py` 的每个方法**薄转发**到 `store/*`。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。要不要合并、要不要后台跑，一律在 `usecases/store/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `modstore.py` 的写法一一对应；
* **转发用模块属性**（`_http._get`），不用 `from ... import _get` —— 测试按
  `store.http._get` 打桩时才能生效（这也让"实现住在哪个文件"一直可查）。
"""
from __future__ import annotations

import threading
from typing import Any, Callable

from .. import fsutil
from ..store import http as _http
from ..store import images as _images
from ..store import paths as _paths
from ..store.constants import REQUEST_TIMEOUT

Logger = Callable[[str], None]


class StorePorts:
    """五个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("http", "files", "images", "aliases", "tasks")

    def __init__(self) -> None:
        self.http = HttpAdapter()
        self.files = FilesAdapter()
        self.images = ImagesAdapter()
        self.aliases = AliasesAdapter()
        self.tasks = TasksAdapter()


def build_ports() -> StorePorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return StorePorts()


class HttpAdapter:
    """apiv11 请求：拼 URL + 节流 + 把 JSON 带回来。"""

    def get(self, path: str, params: dict[str, Any], *, timeout: int = REQUEST_TIMEOUT,
            cancel: Any = None) -> Any:
        return _http._get(_http.build_url(path, params), timeout=timeout, cancel=cancel)


class FilesAdapter:
    """缓存文件读写（原子写与损坏隔离都在 `fsutil`，与既有语义一致）。"""

    def read_json(self, path: Any) -> dict[str, Any]:
        return fsutil.read_json(path)

    def write_json(self, path: Any, payload: dict[str, Any]) -> None:
        fsutil.write_json(path, payload)


class ImagesAdapter:
    """图片缓存：本地服务、命中判据、批量下载。"""

    def base_url(self, config: Any) -> str:
        return _images.server_base(config)

    def cached(self, config: Any, url: str) -> bool:
        return _paths.thumb_path(config, url).is_file()

    def cache_name(self, config: Any, url: str) -> str:
        return _paths.thumb_path(config, url).name

    def cached_name(self, config: Any, url: str) -> str:
        path = _paths.thumb_path(config, url)
        return path.name if path.is_file() else ""

    def fetch_many(self, config: Any, urls: list[str], *, timeout: int, workers: int,
                   log: Logger | None) -> list[bool]:
        return _images.fetch_many(config, urls, timeout=timeout, workers=workers, log=log)


class AliasesAdapter:
    """角色别名表（与下载入库识别角色用的是同一份 `characters.json`）。"""

    def character_pairs(self) -> list[tuple[str, str]]:
        from .. import core      # 延迟到调用时：core 是重模块，别拖慢启动

        return list(core.character_alias_pairs())


class TasksAdapter:
    """后台线程（图片"下好一张显一张"）。"""

    def spawn(self, name: str, work: Callable[[], None]) -> None:
        threading.Thread(target=work, daemon=True, name=name).start()
