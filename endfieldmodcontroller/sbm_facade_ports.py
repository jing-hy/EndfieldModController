# SPDX-License-Identifier: AGPL-3.0-only
"""门面用的组合根：把载荷与"原版取回"两个端口**钉在门面的打桩点**上。

为什么单列：`secondary_motion` 的两个既有打桩点（`_assets_root` / `_download_official`）
是测试按名替换的对象（`tests/reshade-dlss/test_sbm_plugin_sync.py`、
`tests/diagnostics/test_diagnostics_capture.py`）。门面只把这两个可调用对象传进来，
这里负责拼出完整的一组端口 —— 门面因此能保持"只 re-export + 注入"的薄形态。
"""
from __future__ import annotations

from typing import Any, Callable

from .adapters.sbm_ports import SbmPorts
from .adapters.sbm_ports import build_ports as _build_ports
from .sbm import payload as _payload


class _DataRootLike:
    """把 `data_root` 包成 `_assets_root` 认识的小对象（`getattr(config, "base_dir")`）。"""

    __slots__ = ("base_dir",)

    def __init__(self, base_dir: Any) -> None:
        self.base_dir = base_dir


class _PayloadOnFacade:
    """载荷端口：assets 根经门面的打桩点，其余转调接口层。"""

    def __init__(self, assets_root: Callable[[Any], Any]) -> None:
        self._assets_root_hook = assets_root

    def assets_root_of(self, data_root: Any) -> Any:
        return self._assets_root_hook(_DataRootLike(data_root))

    def candidates(self, assets: Any, tool_dir: Any) -> list[Any]:
        return _payload.candidates(assets, tool_dir)

    def pick_first(self, candidates: list[Any], *relative: str) -> Any:
        return _payload.pick_first(candidates, *relative)

    def same_content(self, left: Any, right: Any) -> bool:
        return _payload.same_content(left, right)


class _OriginalsOnFacade:
    """原版取回端口：经门面的 `_download_official` 打桩点。"""

    def __init__(self, download_official: Callable[..., dict[str, Any]]) -> None:
        self._download_hook = download_official

    def download_official(self, config: Any, name: str,
                          log: Callable[[str], None] = None) -> dict[str, Any]:
        return self._download_hook(config, name, log)


def build_ports(*, assets_root: Callable[[Any], Any],
                download_official: Callable[..., dict[str, Any]]) -> SbmPorts:
    ports = _build_ports()
    ports.payload = _PayloadOnFacade(assets_root)
    ports.originals = _OriginalsOnFacade(download_official)
    return ports


__all__ = ["build_ports"]
