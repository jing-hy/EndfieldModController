# SPDX-License-Identifier: AGPL-3.0-only
"""香蕉网（GameBanana）**允许分块**，快慢交给实测爬坡决定（2026-12-12 改判）。

**旧结论（2026-10-06）**：同一个 6.9 MB 文件，直连无加速器时单连接 1.07~1.40 MB/s、
4 路分块只有 0.08 MB/s ⇒ 当时把 `gamebanana.com` 放进了 `NO_SPLIT_HOSTS`。

**为什么改**（2026-12-12 用户报「网页浏览正常、Mod 下载极慢」，实测复盘）：
* 本机走本地代理复测同一个 1019 MB 包，6 秒一档取平均：
  1 路 0.04 / 2 路 0.04 / 4 路 0.10 / 8 路 0.17 / 16 路 0.25 / **32 路 0.49 MB/s** —— 越多越快；
* 而香蕉网**只有一条线路**，那条线路会在 300~500 MB 处掐断长连接 ⇒ **单连接永远下不完大包**
  （日志里三次分别断在 377 / 544 / 398 MB，每次都从 0 重来）；32 路分块 89 秒下完整包。
⇒ 禁分块等于把用户钉死在全网最脆的那条路上。现在和其它源一样允许分片，
   快慢由 `usecases/net/ramp.py` 的实测爬坡决定（慢就一档一档加，降速就退回最好那档）。
"""
from __future__ import annotations

import pytest

from endfieldmodcontroller import dependencies, fastnet, moddl


@pytest.mark.parametrize("host", [
    "gamebanana.com",
    "www.gamebanana.com",
    "files.gamebanana.com",
    "filecache1.gamebanana.com",
    "filecache54.gamebanana.com",
    "filecache999.gamebanana.com",          # 以后新增的编号也必须覆盖
])
def test_gamebanana_subdomains_may_split(host: str) -> None:
    """★ 香蕉网（含所有子域）**允许分片** —— 单连接会在中途被掐断，永远下不完大包。"""
    allowed, _reason = fastnet._parallel_gate(
        f"https://{host}/dl/1820618", probe_mbps=0.2, policy="auto")
    assert allowed is True, f"{host} 又被禁分块了 —— 实测单连接下不完大包"


def test_other_hosts_still_split() -> None:
    """别的域名（镜像线路等）照常允许分块 —— 别把整个机制关掉。"""
    allowed, _reason = fastnet._parallel_gate("https://ghproxy.net/x/y", probe_mbps=0.2, policy="auto")
    assert allowed is True


def test_github_direct_still_needs_token() -> None:
    """别的源该禁的仍要禁：没有 token 的 GitHub 直连不许自己开多连接（抢块不含直连）。"""
    old = fastnet._TOKEN_CACHE[0]
    fastnet._TOKEN_CACHE[0] = False
    try:
        allowed, _reason = fastnet._parallel_gate(
            "https://github.com/o/r/releases/download/v1/x.zip", probe_mbps=0.2, policy="auto")
    finally:
        fastnet._TOKEN_CACHE[0] = old
    assert allowed is False


def test_explicit_always_still_wins() -> None:
    """用户/调用方显式要求加速时仍然放行（`policy="always"`），不改变既有语义。"""
    allowed, _reason = fastnet._parallel_gate(
        "https://filecache54.gamebanana.com/dl/1", probe_mbps=0.2, policy="always")
    assert allowed is True


@pytest.mark.parametrize("policy", ["auto", "always", "never"])
def test_mod_download_preserves_user_policy(tmp_path, monkeypatch, policy: str) -> None:
    """★ Mod 下载入口不得改写用户的档位（2026-12-03 用户反馈的现场）。

    原来把 `auto` 写死成 `always`，而 `_parallel_gate` 对 `always` 是**直接放行**、
    跳过香蕉网的禁分块门禁 ⇒ 32 路 Range 拿回 0 字节、判所有线路失败。
    （那条禁分块门禁已在 2026-12-12 撤掉，但"档位必须原样透传"这条仍然成立。）
    """
    monkeypatch.setattr(fastnet, "get_policy", lambda: policy)
    seen: list[str] = []

    def stop_after_policy(*_args, **kwargs) -> None:
        seen.append(kwargs.get("policy"))
        raise OSError("stop after policy capture")

    monkeypatch.setattr(dependencies, "_http_get", stop_after_policy)
    path, _message, _slow = moddl.download(
        "https://gamebanana.com/dl/1911834", tmp_path, name="mod.zip")
    assert path is None
    assert seen == [policy], "Mod 入口必须原样透传用户档位（auto 不能被改成 always）"
