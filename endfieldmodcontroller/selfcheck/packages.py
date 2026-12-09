# SPDX-License-Identifier: AGPL-3.0-only
"""随包 / 可下载清单原语（接口层）：某个文件属于哪个可联网安装的组件。

判据一律委托给 `dlss5_fetcher`（依赖页与自检**共用同一份清单**）：两套判据一旦分叉，
就会出现"依赖页能装、自检却说没有"（同族教训：下载侧与激活侧必须共用判据）。
"""
from __future__ import annotations

from typing import Any, Callable


def downloadable_names() -> set[str]:
    """**有公开上游、能联网下载补齐**的文件名（小写）。"""
    try:
        from .. import dlss5_fetcher

        return dlss5_fetcher.downloadable_file_names()
    except Exception:  # noqa: BLE001 —— 判据拿不到时按"不可下载"处理（退回原来的 manual 文案）
        return set()


def component_key_for_file(name: str) -> str | None:
    """某个文件名属于哪个**可联网安装**的组件（用来在自检里直接补，而不是只喊一声）。"""
    try:
        from .. import dlss5_fetcher

        wanted = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
        for component in dlss5_fetcher.COMPONENTS:
            for relative in component.required:
                if relative.replace("\\", "/").rsplit("/", 1)[-1].lower() == wanted:
                    return component.key
    except Exception:  # noqa: BLE001 - 判据取不到就当"不可下载"，走原来的提示分支
        return None
    return None


def install_component(config: Any, key: str, *, log: Callable[[str], None] | None = None) -> Any:
    """联网补齐一个组件（判据与依赖页共用同一个键，见 `component_key_for_file`）。"""
    from .. import dlss5_fetcher

    return dlss5_fetcher.install(config, key, log=log)
