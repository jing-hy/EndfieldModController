# SPDX-License-Identifier: AGPL-3.0-only
"""采集留痕：**每一份"本该有"的现场都留一行结果**（ok / missing / error）。

为什么要有（用户 2026-10-04 原话：「日志包尽量多塞东西，**不要老是判据不够**」，
以及 issue #13 反馈者指出的原话：「采集失败连一条日志都不会留」）：
  * 原来的 `capture_tail` 在源文件不存在时**静默 return** —— 包里那条目直接消失，
    看包的人分不清"这份日志不存在"和"这份日志是空的"（2026-10-04 那份包里
    `ReShade.log` 就是这样整条不见的，把排查方向带偏了一整轮）。
  * 现在每条采集项都记一行结果（ok / missing / error）+ 来源路径 + 大小 + mtime +
    **是不是本次游戏运行写过的**（`fresh`）。清单本身作为一个文件进包。
判据（三问）："没有现场"和"没去抓"必须能一眼分开 —— 这就是这份清单的唯一目的。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import clocks, state
from .ports import Ports


def new_manifest() -> list[dict[str, Any]]:
    """一份空的采集清单（就是一个列表，条目由 `manifest_add` 追加）。"""
    return []


def manifest_add(
    manifest: list[dict[str, Any]] | None,
    *,
    arcname: str,
    source: Any,
    status: str,
    note: str = "",
    size: int | None = None,
    mtime: float | None = None,
    fresh: bool | None = None,
) -> None:
    if manifest is None:
        return
    manifest.append({
        "arcname": str(arcname),
        "source": str(source),
        "status": status,
        "note": note,
        "size": size,
        "mtime": mtime,
        "fresh": fresh,
    })


def is_fresh(mtime: float | None) -> bool | None:
    """这份文件是不是**本次游戏运行**（进程被发现之后）写过的。"""
    if mtime is None:
        return None
    started = state.game_started_at()
    if not started:
        return None
    return mtime >= (started - 5.0)


def manifest_text(manifest: list[dict[str, Any]]) -> str:
    """把人读的采集清单渲染出来（进包的一个纯文本文件）。"""
    counts: dict[str, int] = {}
    for item in manifest:
        key = item.get("status", "?")
        counts[key] = counts.get(key, 0) + 1
    lines = [
        "诊断包采集清单（每一行 = 一个「本该有」的条目；missing/error 是采集不到，不是「没有内容」）",
        "status: ok=收进包了｜missing=源文件/目录不存在｜error=读取失败｜note 里有原因",
        f"合计 {len(manifest)} 项：" + "，".join(f"{key} {value}" for key, value in sorted(counts.items())),
        "",
    ]
    for item in manifest:
        extra = []
        if item.get("size") is not None:
            extra.append(f"{int(item['size']):,} B")
        if item.get("mtime"):
            extra.append("mtime=" + clocks.iso(float(item["mtime"])))
        if item.get("fresh") is True:
            extra.append("**本次运行写过**")
        elif item.get("fresh") is False:
            extra.append("⚠ 上次运行留下的旧文件")
        if item.get("note"):
            extra.append(str(item["note"]))
        suffix = ("  " + "  ".join(extra)) if extra else ""
        lines.append(f"[{item.get('status')}] {item.get('arcname')}{suffix}")
        lines.append(f"        来源: {item.get('source')}")
    return "\n".join(lines) + "\n"


def capture_tail(
    ports: Ports,
    source: Path,
    target: Path,
    *,
    lines: int = 300,
    manifest: list[dict[str, Any]] | None = None,
    arcname: str | None = None,
    required: bool = False,
) -> bool:
    """把 `source` 的尾部写进 `target`。**采集不到也要留痕**（见模块头的说明）。

    `required=True` 表示"这个源本该存在"（比如 EFMI 的 d3dx_user.ini）——
    仍不会抛异常，但会在包内的占位文件里写成明确的警告，而不是一句 "missing"。
    """
    arc = arcname or target.name
    try:
        if not ports.files.is_file(source):
            manifest_add(manifest, arcname=arc, source=source, status="missing",
                         note=("本该存在却找不到" if required else "源文件不存在"))
            ports.files.write_text(
                target,
                f"[诊断包] 这个条目采集不到：源文件不存在\n源: {source}\n"
                f"（{'这条链本该有这个文件 —— 请把这条一并反馈' if required else '按当前配置它不存在，属正常'}）\n",
            )
            return False
        content = ports.files.read_text(source).splitlines()
        ports.files.write_text(target, "\n".join(content[-lines:]) + "\n")
        facts = ports.files.stat_of(source)
        size = facts.get("size") if facts else None
        mtime = facts.get("mtime") if facts else None
        manifest_add(manifest, arcname=arc, source=source, status="ok",
                     note=f"取最后 {lines} 行（原文件 {len(content)} 行）",
                     size=size, mtime=mtime, fresh=is_fresh(mtime))
        return True
    except OSError as exc:
        manifest_add(manifest, arcname=arc, source=source, status="error", note=str(exc))
        return False
