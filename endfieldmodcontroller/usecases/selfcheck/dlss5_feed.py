# SPDX-License-Identifier: AGPL-3.0-only
r"""喂帧组件的"多余又抢链路"判定，以及 `NRStyle` 的**只读报告**。

两件容易搞反的事：

* 游戏**真的**跑在 D3D12、用得上自己那套 DLSS 时，喂帧组件才是多余的；而 XXMI/EFMI 强制
  `-force_d3d11` 时它反而是 **DLSS5 的必需环节** —— 只看"游戏目录里有 sl.interposer.dll"
  就把 feed 停掉，等于把 DLSS5 关掉（v0.9.5 就是这么坏的）；
* `NRStyle=2` **只报告、绝不改动**（2026-10-02 定案：它不是崩因，也没有证据支持去改它）。
"""
from __future__ import annotations

import re
from typing import Any, Callable

from ...selfcheck.constants import NRSTYLE_BAD_VALUE, NRSTYLE_SECTION
from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_dlss5_feed_redundant(ports: _ports.Ports, config: Any, report: Report,
                               log: Callable[[str], None] | None = None) -> None:
    r"""游戏**自带 DLSS** 时，自动停用「喂帧组件」（`dlss5-feed.addon64`）。

    2026-10-01，用户原话：「**你把 2 做了，然后在设置留个这个开关，默认开启自动停用**」。
    起因是 `dlss5-feed` 组件自己在日志里写的诊断：
    「this game runs NVIDIA Streamline (sl.interposer.dll): it has DLSS of its own …
      This project is for games WITHOUT DLSS — use the game's own DLSS with OptiScaler,
      and remove dlss5-feed.addon64」—— 自带 DLSS 的游戏上它多余，还会与游戏自己的 DLSS
    （以及 OptiScaler 这类第三方 NGX 注入器）抢同一条 NGX 链路。

    行为（都**可逆**，只移动 addon 文件，不动 preset/shader）：
    * 自带 DLSS 且喂帧组件在启用状态 → **停用**（移进 `_disabled`），报 `fixed=True`；
    * 不自带 DLSS 但它是被"上次按开关停用"的 → **自动放回**（换了游戏/换了版本也能自愈）；
    * 设置页把 `auto_disable_feed_on_native_dlss` 关掉 → 整项跳过（用户自己决定）。
    """
    # ⚠️ **DLSS5 总开关关着 ⇒ 本项整项跳过**（2026-10-05 补）。
    # 原来这里只看 `auto_disable_feed_on_native_dlss`，**完全不看 `dlss5_addon_enabled`** ——
    # 于是"非 50 系显卡 → 自动关掉 DLSS5"之后，这段自愈又会以「游戏跑在 D3D11、喂帧组件是
    # DLSS5 的必需环节」为理由把 `dlss5-feed.addon64` **放回顶层**。DLSS5 都关了，
    # "给 DLSS5 喂帧是必需的"这句话本身自相矛盾；后果是一台控制器**自己判定**
    # "没 N 卡、DLSS5 用不了"的机器，NGX 喂帧链却一直活着（还会预加载 165 MB 的
    # `nvngx_dlssnr.dll`）。2026-10-05 反馈者现场：`dlss5_addon_enabled=False`，
    # 而 ReShade 实载 5 个 addon（含 DLSS 5 Neural Rendering 与 feed）。
    if not getattr(config, "dlss5_addon_enabled", True):
        report.add("dlss5:feed", True,
                   "DLSS5 已在启动页关闭 → 喂帧组件一并保持停用（跳过「自带 DLSS」自愈）")
        return
    if not getattr(config, "auto_disable_feed_on_native_dlss", True):
        report.add("dlss5:feed", True,
                   "已在设置页关闭「游戏自带 DLSS 时自动停用喂帧组件」（跳过）")
        return

    try:
        status = ports.components.feed_addon_status(config)
    except Exception as exc:  # noqa: BLE001
        report.add("dlss5:feed", True, f"读取喂帧组件状态失败（不影响使用）: {exc}")
        return
    if not status.get("present"):
        report.add("dlss5:feed", True, "喂帧组件不在位（跳过）")
        return

    game_dir = ports.files.game_dir(config, allow_scan=False)
    if game_dir is None:
        game_dir = ports.files.game_dir(config)
    native = ports.components.native_dlss_present(game_dir)
    hits = "、".join(native.get("files") or [])

    # ⚠️ **光看文件不够**（2026-10-03 核实了用户转来的反馈）：
    # `native_dlss_present()` 只回答"游戏目录里有没有 sl.interposer.dll / nvngx_dlss.dll"，
    # 但 XXMI/EFMI 会强制 `-force_d3d11`，那时游戏**根本建不出 DLSS 特性**
    # （`Player.log` 里是 `Forcing GfxDevice: Direct3D 11`），喂帧组件反而是 DLSS5 的
    # **必需**环节 —— 停掉它等于把 DLSS5 彻底关掉（v0.9.5 就是这么把它弄坏的）。
    # 只有游戏**真的跑在 D3D12 上**、用得上自己那套 DLSS 时，"feeder 多余"才成立。
    # 用的是运行时证据（游戏自己的 Player.log），不是文件存在性。
    try:
        render_api = ports.components.detect_render_api(game_dir)
    except Exception:  # noqa: BLE001
        render_api = "unknown"
    feed_redundant = render_api == "d3d12"

    if native.get("present") and status.get("on") and not feed_redundant:
        report.add(
            "dlss5:feed", True,
            f"游戏目录里有自带 DLSS 的组件（{hits}），但**运行时并不是在跑它自己的 DLSS**"
            f"（检测到渲染 API：{render_api}）—— 这种情况下游戏建不出 DLSS 特性，"
            f"喂帧组件（dlss5-feed.addon64）是 DLSS5 的必需环节，**保持启用**"
            f"（停掉它等于把 DLSS5 关掉，v0.9.5 就是这么坏的）。"
            f"若你确实想让游戏用自己的 DLSS，请在 XXMI/EFMI 里去掉强制 -force_d3d11。",
        )
        return

    if native.get("present") and status.get("on"):
        result = ports.components.set_feed_addon_enabled(config, False, log=log)
        if result.get("ok") and result.get("moved"):
            report.add(
                "dlss5:feed", True,
                f"检测到游戏**自带 DLSS**（{hits}）：喂帧组件（dlss5-feed.addon64）对这个游戏是"
                f"多余的，还会与游戏自己的 DLSS 抢同一条 NGX 链路 —— **已自动停用**"
                f"（移到 runtime\\dlss5\\_disabled\\，想在设置页关掉这个行为就会自动放回）。",
                fixed=True,
            )
        else:
            report.add("dlss5:feed", False,
                       f"检测到游戏自带 DLSS（{hits}），但停用喂帧组件失败：{result.get('message')}",
                       manual=True)
        return

    # 需要放回的两种情况：游戏不自带 DLSS；或自带但运行时根本不走它自己的 DLSS
    # （后者正是被 v0.9.5 那个只看文件的判据误停用的机器，必须能自愈）。
    if (not native.get("present") or not feed_redundant) and not status.get("on"):
        result = ports.components.set_feed_addon_enabled(config, True, log=log)
        if result.get("ok") and result.get("moved"):
            report.add("dlss5:feed", True,
                       ("当前游戏未检测到自带 DLSS" if not native.get("present")
                        else f"游戏自带 DLSS 但运行时不在 D3D12（{render_api}），喂帧组件是必需的")
                       + " → 已把之前停用的喂帧组件**放回**",
                       fixed=True)
        else:
            why = ("当前游戏未检测到自带 DLSS" if not native.get("present")
                   else f"游戏自带 DLSS 但运行时不在 D3D12（{render_api}）")
            report.add("dlss5:feed", False, f"喂帧组件已停用，{why}（放回失败，稍后重试）", manual=True)
        return

    report.add("dlss5:feed", True,
               f"喂帧组件状态正常（{'启用中' if status.get('on') else '已停用'}；"
               f"游戏自带 DLSS={'是' if native.get('present') else '否'}）")


def check_dlss5_nrstyle(ports: _ports.Ports, config: Any, report: Report,
                        log: Callable[[str], None] | None = None) -> None:
    r"""**只报告** `[RenoDX.DLSS5] NRStyle` 的当前值，不做任何改动。"""
    ini = config.dlss5_ini_path
    if not ports.files.is_file(ini):
        report.add("dlss5:nrstyle", True, "还没有 ReShade.ini（跳过 NRStyle 检查）")
        return
    try:
        text = ports.files.read_text(ini, encoding="utf-8", errors="replace")
    except OSError as exc:
        report.add("dlss5:nrstyle", False, f"读取 ReShade.ini 失败: {exc}", manual=True)
        return
    block = re.search(
        rf"\[{re.escape(NRSTYLE_SECTION)}\](.*?)(?=\n\s*\[|\Z)", text, re.S | re.I
    )
    current = ""
    if block:
        found = re.search(r"^\s*NRStyle\s*=\s*(\S+)\s*$", block.group(1), re.M | re.I)
        if found:
            current = found.group(1).strip()
    if current != NRSTYLE_BAD_VALUE:
        report.add(
            "dlss5:nrstyle",
            True,
            f"NRStyle={current or '未设置'}（不是会崩的 {NRSTYLE_BAD_VALUE}）",
        )
        return
    # NRStyle=2 = 预发布字段 `DLSSNR.Style` 选「神经渲染模型 C」（0/1/2 = 模型 A/B/C）。
    # **这是用户自己的设置，一律保留不动**（2026-10-02 定案：它既不是这里的崩因，
    # 也没有任何证据支持去改它）。
    report.add(
        "dlss5:nrstyle",
        True,
        f"NRStyle={NRSTYLE_BAD_VALUE} 是「神经渲染模型 C」（预发布字段 DLSSNR.Style，"
        "不是电影风格）—— 这是你的设置，**保留不动**",
    )
