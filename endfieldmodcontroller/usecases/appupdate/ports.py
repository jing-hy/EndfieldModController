# SPDX-License-Identifier: AGPL-3.0-only
"""自更新的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/appupdate/apply.py   （先检查什么、再做什么 —— 顺序只写在这里）
            down 只依赖
    usecases/appupdate/ports.py   （本文件：Protocol）
            up 实现
    adapters/appupdate_ports.py   （薄转发到 appupdate/*，零判断）

本文件不 import adapters/、也不 import appupdate/* 的实现：只描述形状。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 log= 约定一致（None = 不记）。
Logger = Callable[[str], None] | None
#: 下载进度回调：(已完成, 总数)。
Progress = Callable[[int, int], None]


class Upstream(Protocol):
    """上游事实：两条查询路线（正式版 / 含预发布）+ 补全 + 资产排序口径。"""

    def latest_release(self, repo_slug: str) -> dict[str, Any]:
        """正式版路线（网页优先的 releases/latest，只含正式版）。"""
        ...

    def list_releases(self, repo_slug: str) -> dict[str, Any]:
        """预发布路线（release 列表第一条，含 beta）。"""
        ...

    def enrich(self, release: dict[str, Any], *, timeout: int = 25,
               log: Logger = None) -> None:
        """尽力用官方 API 补 size / digest / 正文（两条路线版本不一致时不补）。"""
        ...

    def asset_sort_key(self, asset: dict[str, Any]) -> tuple:
        """挑资产的排序键（先看名字里的版本号，再退回体积）。"""
        ...


class Files(Protocol):
    """更新目录与缓存读写、安装记录、复制副本、残留清理。"""

    def update_dir(self, config: Any) -> Any: ...

    def cache_path(self, config: Any) -> Any: ...

    def applied_path(self, config: Any) -> Any: ...

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def stat_size(self, path: Any) -> int: ...

    def mtime(self, path: Any) -> float: ...

    def mkdir(self, path: Any) -> None: ...

    def unlink(self, path: Any) -> None: ...

    def copy(self, src: Any, dest: Any) -> None: ...

    def list_dir(self, path: Any) -> list[Any]: ...

    def list_payloads(self, config: Any) -> list[Any]: ...

    def read_cache(self, config: Any) -> dict[str, Any]: ...

    def write_cache(self, config: Any, data: dict[str, Any]) -> None: ...

    def read_applied(self, config: Any) -> dict[str, Any]: ...

    def write_applied(self, config: Any, payload: Any, *, tag: str, sha: str,
                      at: int) -> None: ...

    def cleanup_artifacts(self, exe: Any) -> list[str]: ...

    def purge_older(self, root: Any, cutoff: float) -> list[str]: ...

    def url_basename(self, url: str) -> str: ...


class Payload(Protocol):
    """载荷本体的事实：指纹、像不像可执行文件、zip 里解 exe。"""

    def sha256(self, path: Any) -> str: ...

    def looks_like_exe(self, path: Any) -> bool: ...

    def extract_exe(self, payload: Any) -> Any:
        """从 zip 里解出主程序；包里没有 exe 返回 None。"""
        ...


class RuntimeEnv(Protocol):
    """这台机器与进程的事实：是否打包运行、exe 在哪、把脚本宿主拉起来。"""

    def is_frozen(self) -> bool: ...

    def executable_path(self) -> Any: ...

    def spawn_script(self, script: Any, args: list[str], *, log: Logger = None) -> Any: ...


class Script(Protocol):
    """VBS 脚本：模板、纯 ASCII 校验、落盘。"""

    def template(self) -> str: ...

    def ensure_ascii(self, text: str) -> str: ...

    def write_script(self, text: str, dest: Any) -> None: ...


class Download(Protocol):
    """把包拉下来（多线下载器 + 它自己的第一道 sha256 校验）。"""

    def fetch(self, url: str, target: Any, *, digest: str = "", log: Logger = None,
              timeout: int = 900, progress: Progress = None) -> Any: ...


class Observe(Protocol):
    """环境事实：当前版本形态（Lite 只认自己那个包）。"""

    def is_lite(self) -> bool: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    upstream: Upstream
    files: Files
    payload: Payload
    runtime_env: RuntimeEnv
    script: Script
    download: Download
    observe: Observe
