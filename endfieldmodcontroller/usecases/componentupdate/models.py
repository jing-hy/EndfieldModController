# SPDX-License-Identifier: AGPL-3.0-only
"""组件更新的数据模型（**纯数据**：不碰 IO，可单测）。

`ComponentUpdate` 是「一键更新全部组件」里**一项**的判定结果 —— 四态：
未安装 / 可更新 / 跳过（开关关着）/ 已是最新。
"""
from __future__ import annotations

from dataclasses import dataclass


#: 四态（前端按 `status` 渲染；别改字面，改了就是改前端）。
STATUS_INSTALL = "待安装"
STATUS_UPDATE = "可更新"
STATUS_SKIP = "跳过"
STATUS_LATEST = "已是最新"
STATUS_DONE_INSTALL = "已安装"
STATUS_DONE_UPDATE = "已更新"
STATUS_FAILED = "失败"


@dataclass(frozen=True)
class UpdateIntent:
    """一个组件这次该怎么动（`action` ∈ {"install", "update", "skip", "latest"}）。"""

    key: str
    action: str
    #: dry_run 时的展示状态（待安装 / 可更新 / 跳过 / 已是最新）
    status: str
    message: str
    download_url: str = ""

    @property
    def needs_work(self) -> bool:
        return self.action in ("install", "update")


def decide(current: str, latest: str, *, available: bool, enabled: bool = True,
           key: str = "") -> UpdateIntent:
    """四态判定（**唯一一份**判据）。

    * 开关关着 ⇒ 跳过（用户明确关掉的组件，一键更新不许偷偷装回来）；
    * 本地没有版本 ⇒ 未安装（"没装"不是"已是最新"—— 以前就错在这里）；
    * 上游比本地新 ⇒ 可更新；
    * 其余 ⇒ 已是最新。
    """
    cur = str(current or "")
    lat = str(latest or "")
    if not enabled:
        return UpdateIntent(key=key, action="skip", status=STATUS_SKIP,
                            message="启动页已关闭该组件")
    if not cur:
        return UpdateIntent(key=key, action="install", status=STATUS_INSTALL,
                            message=f"未安装 → {lat}" if lat else "未安装")
    if available and lat:
        return UpdateIntent(key=key, action="update", status=STATUS_UPDATE,
                            message=f"{cur} → {lat}")
    return UpdateIntent(key=key, action="latest", status=STATUS_LATEST,
                        message=f"v{cur or '?'}")