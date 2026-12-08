# SPDX-License-Identifier: AGPL-3.0-only
"""商城的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/store/*.py      （顺序与判断：拉哪几页、残缺怎么合并、图片什么时候算就绪）
            ↓ 只依赖
    usecases/store/ports.py  （本文件：Protocol）
            ↑ 实现
    adapters/store_ports.py  （薄转发到 store/*，零判断）

五个端口 = 五类"我们自己做不到、只能问外部"的事实：

* `Http`    —— 把一次 apiv11 请求发出去并解析成 JSON（含"站点拒绝"与"连不上"的区分）；
* `Files`   —— 缓存文件读得到、写不写得进去；
* `Images`  —— 本地只读服务起没起来、某张图在不在、缺的那批下不下载得动；
* `Aliases` —— 香蕉网的英文角色名对应我们表里的哪个中文名；
* `Tasks`   —— 后台线程怎么起（图片"下好一张显一张"靠它）。

⚠️ 本文件不 import `adapters/`、不 import `store/` 的实现：只描述形状。
一致的例外是 `store/constants.py`（纯数据）与 `store/errors.py`（异常定义），
用例层把它们当常量表用（见 `tests/architecture/test_store_module_layout.py`）。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

from ...store.constants import REQUEST_TIMEOUT

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]
#: 取消判据（`fastnet` 的原语）：调用方随时可能退出。
Cancel = Callable[[], bool] | None
#: 进度回调：索引翻页时给界面一句"已取 N/M"。
Progress = Callable[[str], None] | None


class Http(Protocol):
    """把一次 apiv11 请求发出去，返回解析后的 JSON（分类端点是裸数组）。"""

    def get(self, path: str, params: dict[str, Any], *, timeout: int = REQUEST_TIMEOUT,
            cancel: Cancel = None) -> Any: ...


class Files(Protocol):
    """缓存文件：读一份（读不到/坏了当空）、写一份（原子写，失败抛 OSError）。"""

    def read_json(self, path: Any) -> dict[str, Any]: ...

    def write_json(self, path: Any, payload: dict[str, Any]) -> None: ...


class Images(Protocol):
    """图片缓存与本地只读服务。"""

    def base_url(self, config: Any) -> str: ...

    def cached(self, config: Any, url: str) -> bool: ...

    def cache_name(self, config: Any, url: str) -> str: ...

    def fetch_many(self, config: Any, urls: list[str], *, timeout: int, workers: int,
                   log: Logger | None) -> list[bool]: ...


class Aliases(Protocol):
    """英文别名 → 中文官方名（与下载入库识别角色用的是同一份表）。"""

    def character_pairs(self) -> list[tuple[str, str]]: ...


class Tasks(Protocol):
    """后台线程（图片"下好一张显一张"、不阻塞调用方）。"""

    def spawn(self, name: str, work: Callable[[], None]) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    http: Http
    files: Files
    images: Images
    aliases: Aliases
    tasks: Tasks
