# SPDX-License-Identifier: AGPL-3.0-only
"""随包资产的端口（**由用例层声明**，接口层实现，组合根注入）。

    usecases/assets/expand.py   （按什么顺序展开、什么时候去拉资产包）
            ↓ 只依赖
    usecases/assets/ports.py    （本文件：Protocol）
            ↑ 实现
    adapters/assets_ports.py    （薄转发到 assets/*，零判断）

⚠️ 本文件不 import `adapters/`、不 import `assets/*` 的实现：只描述形状。
`models` 里的 `AssetResult` / `DlssnrChoice` 是**纯数据**（跨端口两侧流动），
用例层可以 import 它们；端口方法本身的返回值一律按形状描述（`Any`）。
"""
from __future__ import annotations

from typing import Any, Callable, Protocol

#: 日志回调：与既有模块的 `log=` 约定一致（None = 不要日志）。
Logger = Callable[[str], None]


def emit(log: Logger = None, message: str = "") -> None:
    """统一的"有日志就写一句"—— 只为少写一层 `if log:`，不含任何判断。"""
    if log:
        log(message)


class Roots(Protocol):
    """随包资产在哪：候选根（按优先级，全部）与清单原文。"""

    def asset_roots(self, config: Any, group: str) -> list[Any]: ...

    def group_root(self, config: Any, group: str) -> Any | None: ...

    def project_root(self) -> Any: ...

    def read_manifest(self, root: Any) -> dict[str, Any]: ...


class Files(Protocol):
    """文件系统：查询、建目录、复制/移动/替换、json 与摘要、暂存路径。"""

    def is_file(self, path: Any) -> bool: ...

    def is_dir(self, path: Any) -> bool: ...

    def exists(self, path: Any) -> bool: ...

    def size(self, path: Any) -> int: ...

    def mkdir(self, path: Any) -> None: ...

    def glob(self, directory: Any, pattern: str) -> list[Any]: ...

    def iterdir(self, directory: Any) -> list[Any]: ...

    def move(self, source: Any, target: Any) -> None: ...

    def copy2(self, source: Any, target: Any) -> None: ...

    def replace(self, source: Any, target: Any) -> None: ...

    def unlink(self, path: Any) -> None: ...

    def read_json(self, path: Any) -> Any: ...

    def write_json(self, path: Any, data: Any) -> None: ...

    def read_stamp(self, path: Any) -> dict[str, Any]: ...

    def write_stamp(self, path: Any, payload: dict[str, Any]) -> None: ...

    def sha256(self, path: Any) -> str: ...

    def staging_path(self, target: Any) -> Any: ...

    def import_staging_path(self, directory: Any) -> Any: ...


class Packing(Protocol):
    """分卷解压与落位（同目录唯一暂存 → 校验大小/摘要 → 原子替换）。"""

    def ensure_file(self, config: Any, name: str, entry: dict[str, Any], root: Any, *,
                    group: str = "", progress: Any = None, log: Logger = None,
                    force: bool = False, verify: bool = False,
                    install_as: str = "") -> Any: ...

    def copy_plain_dll(self, config: Any, source: Any, target: Any, *,
                       log: Logger = None) -> Any: ...


class Probes(Protocol):
    """探测：这份 dll 内含哪些 CUDA 架构（fatbin 记录）。"""

    def dll_architectures(self, path: Any) -> set[int]: ...


class Archives(Protocol):
    """zip：成员名、逐条校验、安全解包、分块取出单个成员。"""

    def names(self, path: Any) -> list[str]: ...

    def inspect(self, path: Any) -> dict[str, Any]: ...

    def extract_bundle(self, path: Any, dest_root: Any) -> int: ...

    def copy_member(self, path: Any, member: str, dest: Any) -> None: ...


class Bundles(Protocol):
    """资产包来源：Release 查询、API 取 digest、下载到本地。"""

    def latest_release(self, repo: str, *, prefer_api: bool = False) -> Any: ...

    def api_get(self, url: str) -> Any: ...

    def download(self, url: str, target: Any, *, log: Logger = None,
                 expected_sha256: str = "") -> Any: ...

    def repo(self) -> str: ...

    def latest_api(self) -> str: ...


class Environment(Protocol):
    """当前版本形态：Lite 不含 ReShade，整条随包资产链都不该动。"""

    def is_lite(self) -> bool: ...


class Device(Protocol):
    """本机显卡：最高架构、建议变体、给人看的名字。"""

    def best_sm(self) -> int | None: ...

    def runtime_variant(self, sm: int | None) -> str: ...

    def sm_label(self, sm: int | None) -> str: ...


class Batches(Protocol):
    """批量：先全跑一遍，失败项最后集中重试（次数上限在接口层常量里）。"""

    def max_retries(self) -> int: ...

    def run_with_retry(self, items: list[Any],
                       worker: Callable[[Any, int], Any]) -> tuple: ...


class Concurrency(Protocol):
    """整段串行的那把锁（`ensure_all` 用；同一个组合根里必须是**同一把**）。"""

    def ensure_all_lock(self) -> Any: ...


class ClockPort(Protocol):
    """时间：纪元秒、备份戳、退避等待。"""

    def now(self) -> int: ...

    def stamp(self) -> str: ...

    def sleep(self, seconds: float) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供）。"""

    roots: Roots
    files: Files
    packing: Packing
    probes: Probes
    archives: Archives
    bundles: Bundles
    environment: Environment
    device: Device
    batches: Batches
    concurrency: Concurrency
    clock: ClockPort
