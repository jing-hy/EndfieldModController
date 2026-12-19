# SPDX-License-Identifier: AGPL-3.0-only
"""内置组件的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/builtin/install.py  （要不要装、装哪个、按什么顺序装）
            ↓ 只依赖
    usecases/builtin/ports.py    （本文件：Protocol）
            ↑ 实现
    adapters/builtin_ports.py    （薄转发到 builtin/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `builtin/*` 的实现：只描述形状。
⚠️ 跨域能力（github / offline_deps / dependencies / crashwatch / game_clean /
   reshade_integration / initialize / launcher / fsutil）**全部经这里**：
领域层不直接认识它们，换实现只改适配器。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致。
Logger = Callable[[str], None]
#: 依赖页进度回调：(当前, 总数, 组件 key, 状态)。
Progress = Callable[[int, int, str, str], None] | None
#: 下载进度回调：(当前, 总数, 组件 key, 已收字节, 总字节)。
ByteProgress = Callable[[int, int, str, int, int], None] | None


class Files(Protocol):
    """文件与 marker：原子写、同内容免写、用户配置快照与还原、临时目录、哈希。"""

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def files_under(self, root: Any) -> list[Any]: ...

    def read_bytes(self, path: Any) -> bytes: ...

    def file_size(self, path: Any) -> int: ...

    def write_bytes_atomic(self, path: Any, data: bytes) -> None: ...

    def read_marker(self, root: Any) -> dict[str, Any]: ...

    def write_marker(self, root: Any, data: dict[str, Any]) -> None: ...

    def same_content(self, left: Any, right: Any) -> bool: ...

    def sha256_file(self, path: Any) -> str: ...

    def snapshot_files(self, root: Any, names: tuple[str, ...]) -> dict[str, bytes]: ...

    def restore_files(self, root: Any, saved: dict[str, bytes]) -> list[str]: ...

    def temporary(self, prefix: str) -> Any: ...

    def library_conflict(self, library_root: Any, target: Any) -> str: ...


class Archives(Protocol):
    """压缩包：取回资产、解包、按 basename 挑成员、逐文件原子合并。"""

    def fetch(self, url: str, dest: Any, *,
              chunk_callback: Callable[[int, int], None] | None = None,
              expected_sha256: str = "", log: Logger = None) -> Any: ...

    def fetch_bytes(self, url: str, *, expected_sha256: str = "") -> bytes: ...

    def extract_archive(self, archive: Any, dest: Any) -> None: ...

    def pick_members(self, root: Any, names: tuple[str, ...], *, parent: str = "") -> list[Any]: ...

    def merge_tree(self, staging: Any, target: Any) -> None: ...

    def install_archive(self, url: str, asset_name: str, target: Any,
                        byte_progress: ByteProgress = None, index: int = 1, total: int = 1,
                        key: str = "builtin", expected_sha256: str = "",
                        log: Logger = None) -> None: ...


class Upstream(Protocol):
    """上游事实：release、资产、下载地址、digest。"""

    def latest_release(self, repo: str) -> dict[str, Any]: ...

    def latest_release_asset(self, repo: str, pattern: str, *,
                             include_prerelease: bool = False) -> tuple[str, str, str, str]: ...

    def release_info(self, repo: str) -> dict[str, Any]: ...

    def asset_url(self, release: dict[str, Any], name: str) -> str: ...

    def streamline_asset(self) -> tuple[str, str, str, str]: ...


class Offline(Protocol):
    """离线依赖包：解析、定位、索引条目。"""

    def resolve_offline(self, config: Any, key: str) -> tuple[str, str, str, str] | None: ...

    def find_asset(self, config: Any, asset_name: str) -> Any: ...

    def entry_for(self, config: Any, key: str) -> dict[str, Any] | None: ...


class Processes(Protocol):
    """本机进程：XXMI Launcher 现在是不是开着。"""

    def launcher_running(self) -> bool: ...


class Targets(Protocol):
    """目标根：exe 在哪、这个目录像不像一棵 XXMI 树。"""

    def find_xxmi_exe(self, root: Any) -> Any: ...

    def looks_like_xxmi_root(self, path: Any) -> bool: ...


class Launcher(Protocol):
    """XXMI 门面：依赖页日志、XXMI 配置里的 importer_folder、版本形态。"""

    def note(self, config: Any, message: str) -> None: ...

    def log(self, config: Any, message: str) -> None: ...

    def importer_folder(self, config: Any) -> dict[str, Any]: ...

    def is_lite(self) -> bool: ...


class Crashwatch(Protocol):
    """崩溃取证：游戏自带的 Streamline 是不是读不懂 server manifest。"""

    def manifest_broken(self, config: Any) -> str: ...


class Game(Protocol):
    """游戏目录与统一备份（`game_clean` / `reshade_integration` 的门面能力）。"""

    def detect_game_dir(self, config: Any) -> str: ...

    def backup_files(self, config: Any, game_dir: Any, names: list[str], *,
                     kind: str, note: str, log: Logger = None) -> dict[str, Any]: ...


class VcRuntime(Protocol):
    """VC++ 运行库（系统组件，得跑微软官方安装器）。"""

    def missing_versions(self) -> dict[str, Any]: ...

    def summary(self, found: dict[str, Any]) -> str: ...

    def url(self) -> str: ...

    def system32_dir(self) -> Any: ...


class Batches(Protocol):
    """批量：先全跑一遍，失败项最后集中重试（次数上限在接口层常量里）。"""

    def retry_limit(self) -> int: ...

    def run_with_retry(self, items: list[Any], worker: Callable[[Any, int], Any], *,
                       on_retry: Callable[[int, list[Any]], None] | None = None) -> tuple: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    files: Files
    archives: Archives
    upstream: Upstream
    offline: Offline
    processes: Processes
    targets: Targets
    launcher: Launcher
    crashwatch: Crashwatch
    game: Game
    vc_runtime: VcRuntime
    batches: Batches
