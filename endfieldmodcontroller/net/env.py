# SPDX-License-Identifier: AGPL-3.0-only
"""本机环境事实：下载代理取哪条、有没有 GitHub token。

「用户填的代理」是状态（`_PROXY`，随 `set_proxy` 变），环境变量与系统代理是每次现读的 ——
用户可能刚在系统里开了加速器，缓存下来就会用过期的结论。"""
from __future__ import annotations

import os
import urllib.request

# ---------------------------------------------------------------------------
# 代理：VPN / 加速器大多**只对浏览器生效**（浏览器插件代理，或者系统代理开关没开）
# —— 那样本程序的下载就是**直连**，于是出现"浏览器秒下、程序慢得动不了"。
# 用户 2026-10-02 实机确认：`ProxyEnable=0`、无环境变量、`getproxies()` 为空 ⇒ 程序当时
# 确实没走任何代理。这里给出三条来源（优先级从高到低）：
#   ① 用户在设置页填的「下载代理」；
#   ② 环境变量 `HTTPS_PROXY` / `HTTP_PROXY`（命令行党的标准做法）；
#   ③ 系统代理（`urllib.request.getproxies()`，含 Windows 的 IE 代理设置）。
# 一条都没有 ⇒ 直连（保持原行为）。
# ---------------------------------------------------------------------------
_PROXY: str = ""


def set_proxy(value: str | None) -> None:
    """设置下载用的代理（`http://127.0.0.1:7890` 这种；留空 = 回到自动判断）。"""
    global _PROXY
    _PROXY = (value or "").strip()


def get_proxy() -> str:
    """当前生效的代理：用户填的 → 环境变量 → 系统代理 → 空（直连）。"""
    if _PROXY:
        return _PROXY
    for name in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        value = (os.environ.get(name) or "").strip()
        if value:
            return value
    try:
        proxies = urllib.request.getproxies()
    except Exception:  # noqa: BLE001
        return ""
    return (proxies.get("https") or proxies.get("http") or "").strip()


def proxy_in_use() -> str:
    """给界面/日志用：现在到底走不走代理、走哪条。"""
    return get_proxy()


def probe_github_token() -> bool:
    """本机有没有可用的 GitHub token（进程环境或 Windows 用户级环境变量）。

    复用 `github.token()`，保证与"检查更新"用的是**同一处判据**，不出现两套口径。
    延迟导入以避免 `fastnet` ←→ `github` 的循环依赖。**缓存不在这里** ——
    「这一刻有没有 token」是进程内状态，归 `usecases/net/state.py`；本函数只负责探测。
    """
    value = False
    try:
        from .. import github as _gh

        token, _source = _gh.token()
        value = bool(token)
    except Exception:                      # noqa: BLE001 —— 判不出来就当作"没有"
        value = False
    return value
