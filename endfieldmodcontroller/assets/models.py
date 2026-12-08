# SPDX-License-Identifier: AGPL-3.0-only
"""跨层流动的**纯数据载体**：一个资产的处理结果、一份运行库的选型结论。

为什么放在接口层而不是用例层：这些形状要同时穿过端口两侧（接口层产出、
用例层判断/组装、门面返回给调用方）。用例层 import 接口层的**纯数据**是允许的
（与 `dlss5/constants.py` 同一口径），反过来（接口层 import 用例层）才是踩穿分层。

⚠️ 本文件只有 dataclass 与类型别名：不许出现任何 IO、判断或 import 上层模块。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

#: 解压/下载的进度回调：(名字, 已完成字节, 总字节)
Progress = Callable[[str, int, int], None] | None


@dataclass
class AssetResult:
    name: str
    status: str          # present | extracted | missing_source | error
    message: str = ""
    size: int = 0
    sha256: str = ""
    path: str = ""
    group: str = ""
    seconds: float = 0.0

    @property
    def ok(self) -> bool:
        return self.status in {"present", "extracted"}


@dataclass
class DlssnrChoice:
    """「本机该用哪一份 DLSS5 运行库」的结论。"""
    sm: int | None                 # 本机最高架构（None = 不支持）
    variant: str                   # 首选变体（`deviceinfo` 的建议）
    effective: str                 # 实际会用的变体；空 = 一份可用的都没有
    source_name: str = ""          # 候选源文件名（随包资产名或裸 dll 名）
    source_kind: str = ""          # packed（随包压缩包，需解压）| plain（裸 dll，复制即可）
    target: str = ""               # 目标路径
    reason: str = ""               # 给用户看的理由
    candidates: tuple[str, ...] = ()   # 在位且含本机架构的变体

    @property
    def ok(self) -> bool:
        return bool(self.effective)
