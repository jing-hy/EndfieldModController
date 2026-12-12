# SPDX-License-Identifier: AGPL-3.0-only
"""按线路取一小段内容（HTML / JSON 这类小请求），直连不通时自动换镜像。

这是"**不消耗 GitHub API 额度**地读 release 页面"的关键：普通用户没有 token，
API 只有 60 次/小时，靠网页路线才稳。

⚠️ 读取期间也要能被叫停：原来是一口气 `read()` 读完、中途没有任何检查点，
于是用户在"读取香蕉网信息"（最长 25 秒）期间点「暂停 / 终止」完全无效。
现在"怎么读 + 每秒检查一次 cancel"在 `net/http.py` 的 `read_body` 里，
本文件只管"轮哪条线路、怎么记账"。

⚠️ `tolerate_error_status`（默认关）：站点用 4xx/5xx 也能带正文时别把正文丢掉
（`reshade.me` 首页恒定 500，但正文里带着 ReShade 的版本号）。
"""
from __future__ import annotations

from typing import Callable

from ...messages import msg
from ...net.constants import DIRECT, DIRECT_TCP_TIMEOUT, LINE_MODES, Cancelled
from . import lines as _lines
from . import state as _state
from .log import emit
from .ports import Ports as _Ports


def fetch_text(
    ports: _Ports,
    url: str,
    *,
    timeout: int = 25,
    headers: dict[str, str] | None = None,
    line_mode: str = "",
    cancel: Callable[[], bool] | None = None,
    tolerate_error_status: bool = False,
) -> tuple[str, bytes]:
    """按线路取一小段内容（HTML/JSON 这类小请求），返回 ``(最终 URL, 内容)``。

    直连不通时会自动换镜像线路；被用户叫停抛 `Cancelled`（不是线路故障，
    所以不要因此去换下一条）。**所有线路都失败**才抛 `OSError`，消息带上最后的失败原因。
    """
    mode = (line_mode or _state.get_line_mode() or "auto").lower()
    if mode not in LINE_MODES:
        mode = "auto"
    lines = _lines.resolve_lines(ports, url, mode)
    last_error: Exception | None = None
    for line in lines:
        # ⚠️ 直连先做一次 TCP 预检（2026-10-04）：连不上就立刻换镜像，别白赔十几秒。
        # 与 `download()` 里那条同一判据（只判"连不上"、不误杀"慢"）。
        if line is DIRECT and len(lines) > 1 and not ports.http.tcp_reachable(url):
            emit(None, f"直连不可达（{DIRECT_TCP_TIMEOUT:g}s 内连不上 "
                       f"{ports.environment.host_of(url)}）→ 直接换镜像线路")
            ports.lines.remember_line(line.name, False, 0.0)
            last_error = OSError(f"直连不可达: {ports.environment.host_of(url)}")
            continue
        try:
            final, body = ports.http.read_body(
                line.apply(url), headers=headers, timeout=timeout, cancel=cancel,
                tolerate_error_status=tolerate_error_status)
            ports.lines.remember_line(line.name, True, 0.0)   # 成功只清失败标记，不覆盖速度成绩
            return final, body
        except Cancelled:
            raise                                   # 用户停的，别当线路故障去换下一条
        except (OSError, TimeoutError) as exc:
            last_error = exc
            ports.lines.remember_line(line.name, False, 0.0)
            continue
    raise OSError(msg("net.all_lines_failed", url=url, last_error=last_error))
