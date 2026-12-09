# SPDX-License-Identifier: AGPL-3.0-only
"""诊断包的**摘要装配**：`summary.txt` 里那十几段的顺序与内容。

⚠️ 顺序是用户反复要求过的判据（"崩溃取证一页结论"必须在包内、各段不能少），
**改顺序或删段都属于回归**，不是整理。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import clocks
from .ports import Ports
from .summary_addon import addon_log_summary, reshade_addon_summary
from .summary_dirs import dlss5_dir_summary, game_dir_reality_summary
from .summary_dlss5 import nr_frames_summary, nvngx_fingerprint, shader_summary
from .summary_inject import (game_injection_summary, injection_trace_summary,
                             ngx_consumer_summary, pe_deps_summary)
from .summary_xxmi import xxmi_injection_summary, xxmi_summary


def build_summary(ports: Ports, config: Any, game_path: Path | None, *,
                  note: str, runtime: Path, loader_dir: Path) -> tuple[list[str], str]:
    """按固定顺序拼出 summary 行；同时返回"运行时组件清单"正文（后面还要单独进包）。"""
    lite = ports.observe.is_lite()
    summary = [
        "EndfieldModController diagnostic bundle",
        f"created={clocks.now_iso()}",
        f"note={note}",
        # 2026-11-28 用户要求：「确定一下反馈包会收集是否为 lite」——反馈者说是哪个版本，
        # 排查才能先排掉"这个功能轻量版本来就没有"这一类。
        f"edition={ports.observe.edition_name()}（{ports.observe.edition_label()}）",
        f"session_log={ports.paths.session_log_path(config)}",
        f"runtime={runtime}",
        f"loader={loader_dir}",
        f"game_dir={game_path}",
    ]
    summary.extend(game_injection_summary(ports, config, game_path))
    # 注入 DLL 的依赖预检（2026-10-05 加）：把"**缺哪个 DLL**"直接写进包。
    # 起因：一台机器上游戏以 `0xC0000135` 极早期退出，而包里只能看出"它死得早"。
    summary.extend(pe_deps_summary(ports, config, game_path))
    summary.extend(injection_trace_summary(ports, config))
    if not lite:
        summary.extend(nvngx_fingerprint(ports, config))
    summary.extend(xxmi_summary(ports, config))
    # XXMI 自己的注入现场（启动参数 / work_dir / 每个 dll 的注入结果 / 它报的错）—— 2026-10-04 加
    summary.extend(xxmi_injection_summary(ports, config))
    summary.extend(ngx_consumer_summary(ports, game_path))
    if not lite:
        summary.extend(nr_frames_summary(ports, config))
    # 崩溃取证一页结论（2026-10-06 加，用户「你加判据，多加一点」）：
    # 各回答一个原本要人肉翻的问题 —— 异常是什么、自己退还是被强杀、崩在 addon 之前还是之后、
    # 当时的 NR 档位。**判定在崩溃域**，这里只把它那一页原样搬进包。
    try:
        forensics = ports.observe.crash_forensics(config)
        if forensics:
            summary.append("")
            summary.append("-- 崩溃取证（异常 / 退出方式 / ReShade 日志 / NR 档位）--")
            summary.extend(f"  {line}" for line in forensics)
    except Exception as exc:  # noqa: BLE001
        summary.append(f"（崩溃取证生成失败：{exc}）")
    if not lite:
        summary.extend(shader_summary(ports, config))
    # ⚠️ 2026-10-04 补的四段（用户原话：「你能不能一次加完」）。
    #    这四段全是"数据本来就在现场、只是没人解析/没人列"，不是新采集：
    #      * reshade_addon_summary —— ReShade.log 里的 add-on 成功/失败行（本次事故的直接答案）；
    #      * addon_log_summary    —— 面板 addon 自己的日志（加载失败时的"走到哪一步"）；
    #      * game_dir_reality_summary —— "我们以为的游戏目录 vs 实际跑的"；
    #      * dlss5_dir_summary    —— DLSS5/base 目录里到底有什么 + 同名 addon 重复检查。
    if not lite:
        summary.extend(reshade_addon_summary(ports, config, game_path))
        summary.extend(addon_log_summary(ports, config, game_path))
    summary.extend(game_dir_reality_summary(ports, config, game_path))
    if not lite:
        summary.extend(dlss5_dir_summary(ports, config, game_path))
    # 运行时组件清单（2026-10-02 加）：文件名 / 字节 / sha256 / 是否偏离随包基线。
    # 那天用户遇到"配套损坏 ⇒ 游戏启动几十秒后崩"，包里却没有这份清单，
    # 事后连"装的是哪一版组件"都回答不了。
    inventory = ""
    if not lite:
        try:
            inventory = ports.observe.runtime_inventory_text(config)
        except Exception as exc:  # noqa: BLE001
            inventory = f"（收集运行时清单失败：{exc}）"
        summary.append("")
        summary.append("-- 运行时组件清单（runtime\\dlss5）--")
        summary.extend(inventory.splitlines())
    else:
        inventory = "（轻量版不含 ReShade / DLSS5，跳过运行时组件清单）"
    # 设备型号 / 显卡与驱动（用户 2026-10-01 要求）：判断"是不是显卡不支持"就靠这段。
    try:
        summary.extend(ports.observe.device_summary_lines())
    except Exception as exc:  # noqa: BLE001
        summary.append(f"（设备信息读取失败: {exc}）")
    return summary, inventory
