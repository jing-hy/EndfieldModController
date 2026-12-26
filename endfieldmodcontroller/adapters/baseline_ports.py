# SPDX-License-Identifier: AGPL-3.0-only
"""原版基线的端口实现：把 `usecases/baseline/ports.py` 的每个方法**薄转发**。

设计约束（改这个文件前先读）：
* **零判断**：这里只做转发与形状适配。采不采基线、算不算 proxy、要不要补文件，
  一律在 `usecases/baseline/`；
* **不改既有语义**：参数怎么传、异常怎么抛，与拆包前 `game_original.py` 的写法一一对应；
* **转发用模块属性**（`_files.sha256` / `_upstream.probe` / `_detect.game_dir`），
  不用 `from ... import sha256` —— 测试按接口层模块属性打桩时才能生效；
* **跨域一律走这里**：`reshade_integration`（游戏目录 / loader 标记 / OptiScaler）与
  `game_clean.audit`（净化口径）都是别的领域的结论，本领域只取结论、不重算。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..baseline import detect as _detect
from ..baseline import files as _files
from ..baseline import snapshot as _snapshot
from ..baseline import upstream as _upstream


class BaselinePorts:
    """五个端口的容器：只是注入载体，不含任何判断。

    它住在接口层而不是用例层，是为了让**接口层不需要 import 用例层的任何东西**
    （连容器类都不认识）：用例层用 `Protocol` 描述形状，结构化满足即可。
    """

    __slots__ = ("files", "upstream", "detect", "snapshot", "audit")

    def __init__(self) -> None:
        self.files = FilesAdapter()
        self.upstream = UpstreamAdapter()
        self.detect = DetectAdapter()
        self.snapshot = SnapshotAdapter()
        self.audit = AuditAdapter()


def build_ports() -> BaselinePorts:
    """组合根用：造一组实现（每次都是新的轻量对象，无 IO、无状态）。"""
    return BaselinePorts()


class FilesAdapter:
    """文件与清单。"""

    def is_file(self, path: Any) -> bool:
        return _files.is_file(Path(path))

    def is_dir(self, path: Any) -> bool:
        return _files.is_dir(Path(path))

    def read_json(self, path: Any) -> dict[str, Any]:
        return _files.read_json(Path(path))

    def write_json(self, path: Any, data: dict[str, Any]) -> None:
        return _files.write_json(Path(path), data)

    def read_text_tolerant(self, path: Any) -> str:
        return _files.read_text_tolerant(Path(path))

    def sha256(self, path: Any) -> str:
        return _files.sha256(Path(path))

    def md5(self, path: Any) -> str:
        return _files.md5(Path(path))

    def stat_size(self, path: Any) -> int:
        return _files.stat_size(Path(path))

    def stat_mtime(self, path: Any) -> float:
        return _files.stat_mtime(Path(path))

    def mkdir(self, path: Any) -> None:
        return _files.mkdir(Path(path))

    def rmtree(self, path: Any) -> None:
        return _files.rmtree(Path(path))

    def copy2(self, src: Any, dst: Any) -> None:
        return _files.copy2(Path(src), Path(dst))

    def copytree(self, src: Any, dst: Any) -> None:
        return _files.copytree(Path(src), Path(dst))

    def unlink(self, path: Any) -> None:
        return _files.unlink(Path(path))

    def replace(self, src: Any, dst: Any) -> None:
        return _files.replace(Path(src), Path(dst))

    def rotate_prev(self, root: Any) -> None:
        return _files.rotate_prev(Path(root))


class UpstreamAdapter:
    """官方接口。"""

    def fetch_latest(self, version: str, *, timeout: int = 20) -> dict[str, Any]:
        return _upstream.fetch_latest(version, timeout=timeout)

    def official_file_url(self, official: dict[str, Any] | None, relpath: str) -> str:
        return _upstream.official_file_url(official, relpath)

    def probe(self, url: str, *, timeout: int = 20) -> dict[str, Any]:
        return _upstream.probe(url, timeout=timeout)

    def download_to(self, url: str, dest: Any, *, timeout: int = 120,
                    cancel_check: Any = None, on_progress: Any = None) -> int:
        return _upstream.download_to(
            url, Path(dest), timeout=timeout,
            cancel_check=cancel_check, on_progress=on_progress)


class DetectAdapter:
    """跨域事实：游戏目录 / proxy 长相 / 随包 assets。"""

    def game_dir(self, config: Any) -> Any:
        return _detect.game_dir(config)

    def loader_proxy_markers(self, path: Any) -> bool:
        return _detect.loader_proxy_markers(Path(path))

    def optiscaler(self, path: Any) -> bool:
        return _detect.optiscaler(Path(path))

    def bundled_proxy_hashes(self, config: Any) -> set[str]:
        return _detect.bundled_proxy_hashes(config)

    def bundled_dll_names(self, config: Any) -> set[str]:
        return _detect.bundled_dll_names(config)


class SnapshotAdapter:
    """随包官方候选快照。"""

    def read(self) -> dict[str, Any] | None:
        return _snapshot.read_snapshot()


class AuditAdapter:
    """净化的结论（口径归 game_clean 卡，这里只取它扫出来的清单）。

    ⚠️ 延迟 import：`game_clean` 的适配器会反过来取本领域的门面，模块级 import 会成环。
    """

    def findings(self, config: Any) -> list[dict[str, Any]]:
        from .. import game_clean        # noqa: PLC0415 —— 见类 docstring

        return game_clean.audit(config).get("findings") or []
