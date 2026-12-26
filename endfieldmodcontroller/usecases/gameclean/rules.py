# SPDX-License-Identifier: AGPL-3.0-only
"""净化与审计的**判定**：什么算"原版不会有"、什么必须原地留着。

这里全是纯函数（给事实出结论），不读写磁盘 —— 事实由 `scan.py` 经端口取来，
所以每条判据都能在单测里直接摆出来验。

```text
① 随包官方候选快照（只读、不联网）：官方明确"没有这个位置" ⇒ 本地有就是第三方；
   官方有、且本地大小与官方一致 ⇒ 官方原版，不动（不依赖本地基线，也不读内容）；
② 可信本地基线：基线里**记过这个位置**且 sha256 一致 ⇒ 原版，不动；
   记过但对不上 ⇒ 真被顶替了，移走；
③ 内容标记 / "与 System32 不同"（`Layout.proxy_origin()` 给出的血统）：
   但**游戏原版就会自带的位置**在没有基线时只认内容标记 —— 比不了就不动。
```

⚠️ ①②③ 的先后不能换（2026-12-06 用户拍板"与官方基线比较后不一致才动"）：
先看官方快照、再看本地基线、最后才是内容与 System32 的差异。反过来会把
游戏自带的 `d3dcompiler_47.dll`（与 System32 本来就不一样）每轮当第三方移走。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...gameclean.constants import (
    BACKUP_VARIANT_SUFFIXES,
    _EFF_GENERATED_LOGS_LOWER,
    _GAME_BUNDLED_LOWER,
    _POSER_GENERATED_LOGS_LOWER,
    _SBM_GENERATED_LOGS_LOWER,
    NGX_CONFLICT_KIND,
    NGX_CONFLICT_PREFIX,
    RESTORABLE_KINDS,
    USER_CONFIG_PATHS_LOWER,
    _PATH_SEPARATORS,
)
from ...messages import msg

#: 判定结论：留下（官方原版）。
KEEP = "keep"
#: 判定结论：备份并移走（第三方）。
MOVE = "move"
#: 判定结论：留下，但**不是**因为证明了它是原版，而是因为没有可比对的依据
#: （"比不了就不动"—— 误移会让游戏当场起不来，漏移只是体检少报一项）。
KEEP_UNPROVEN = "keep-unproven"


# ─────────────────────── 位置与豁免（纯数据判据） ───────────────────────


def may_be_game_bundled(relative: str) -> bool:
    """这个相对路径是不是「游戏原版就会自带」的位置。

    这几处（根目录 `d3dcompiler_47.dll` / `CefView` 那两份）在游戏本体里本来就有：
    没有可信基线时，`is_third_party_proxy()` 的第 ③ 条判据（"与 System32 不同"）
    对它们**分不出「原版」与「被顶替」** —— 2026-12-05 实测事故：新装环境还没有官方
    基线，点一次一键启动，净化把 4,524,496 B 的游戏原版 `d3dcompiler_47.dll` 当第三方
    移走（`CefView` 下两份同样被移走），之后每次启动都「缺系统模块」。
    """
    return str(relative or "").replace("\\", "/").lower() in _GAME_BUNDLED_LOWER


def is_user_config(relative: str) -> bool:
    """用户可改的设置/配置（Poser 的快捷键与窗口布局）—— **净化绝不搬走**。

    判据仍是"原版有没有"，但**用户数据不得因净化而丢失**（与"Mod 库只读"同一条红线）。
    """
    return str(relative or "").replace("\\", "/").lower() in USER_CONFIG_PATHS_LOWER


_POSER_PROXY_LOWER = frozenset({"d3dcompiler_47.dll", "vulkan-1.dll"})


def is_enabled_plugin_generated(
    category: str,
    relative: str,
    *,
    poser_enabled: bool = False,
    sbm_enabled: bool = False,
    eff_enabled: bool = False,
) -> bool:
    """该项是否属于本次启动已启用插件自身的文件/数据/日志（自动净化保留）。

    2026-12-26 用户要求：启用 Poser 时，启动前自动净化不再移走 Poser 的
    `d3dcompiler_47.dll` / `vulkan-1.dll` loader proxy —— 否则每次启动都要
    “移走 37KB proxy → 联网重下 4.5MB 官方原版 → Poser 再盖回 proxy”。
    手动点击「清理游戏目录注入」不传 `preserve_enabled_plugins`，或关闭 Poser 开关后仍会正常清理。
    """
    rel = str(relative or "").replace("\\", "/").lower()
    if poser_enabled and category == "loader_proxy" and rel in _POSER_PROXY_LOWER:
        return True
    specs = (
        (poser_enabled, "poser_data", _POSER_GENERATED_LOGS_LOWER),
        (sbm_enabled, "plugin_data", _SBM_GENERATED_LOGS_LOWER),
        (eff_enabled, "eff_data", _EFF_GENERATED_LOGS_LOWER),
    )
    return any(
        enabled and (category == data_category or (category == "plugin_log" and rel in log_paths))
        for enabled, data_category, log_paths in specs
    )


def has_path_separator(name: str) -> bool:
    """这个条目名里带路径吗（带路径的不是"根目录文件名"，不能拿去拼 `.bak` 变体）。"""
    return any(sep in str(name or "") for sep in _PATH_SEPARATORS)


def is_inside(root: Path, target: Path) -> bool:
    """`target` 是不是落在 `root` 之内（还原时的越界校验，防清单被改坏）。

    2026-10-01 修（⑤b）：`relative` 来自清单（外部可改的数据），拼出来的目标必须落在
    游戏目录之内 —— 否则清单被改坏/从别处拷来时，这里会"先 rmtree 现位置、再复制"，
    把游戏目录之外的目录删掉且不可逆。
    """
    try:
        return Path(target).is_relative_to(Path(root))
    except (OSError, ValueError):
        return False


# ─────────────────────── 加载器 proxy 的三级判据 ───────────────────────


def loader_proxy_verdict(
    *,
    relative: str,
    origin: str,
    snapshot: dict[str, Any] | None,
    local_size: int,
    baseline_recorded: bool,
    baseline_matches: bool,
) -> str:
    """这个"被顶替的系统模块位置"到底动不动（`KEEP` / `MOVE` / `KEEP_UNPROVEN`）。

    参数都是**事实**：官方快照条目、本地大小、基线记没记过、基线内容对不对上。
    """
    if snapshot is not None and not snapshot.get("exists"):
        # 官方清单明确没有这个位置（根目录 vulkan-1.dll 就是这种）→ 本地有就是第三方。
        return MOVE
    # 最新基线优先于随包静态快照：游戏大版本更新后静态快照 size 可能过期，
    # 若把静态快照排在前面会把新版官方系统库误判为第三方代理移走并陷入死循环。
    if baseline_recorded:
        # 基线里记过这个位置：内容一致才是原版，对不上就是真被顶替了。
        return KEEP if baseline_matches else MOVE
    if snapshot is not None and origin == "third-party" and int(snapshot.get("size") or 0):
        # 官方说有、且与官方大小一致 ⇒ 官方原版（日志里不必刷一条"保留"）。
        return KEEP if local_size == int(snapshot.get("size") or 0) else MOVE
    if origin == "third-party" and may_be_game_bundled(relative):
        # 基线里**没有这个位置**（不是"有基线"就够了）⇒ 无从证明它被顶替。
        # 现场：CefView 下两个官方原版文件从不在本地基线里，却每轮被判成第三方移走
        # → 前端自动从官方 CDN 补回 → 再移走，一键启动死循环。
        # 带 sbm / poser / OptiScaler / loader 标记的 origin 不是 "third-party"，照旧移走。
        return KEEP_UNPROVEN
    return MOVE


def origin_label(origin: str) -> str:
    """血统 → 写得进一句人话的说法（`detail` 里用）。"""
    from ...gameclean.constants import PROXY_ORIGIN_LABELS

    return PROXY_ORIGIN_LABELS.get(origin, origin)


# ─────────────────────── plugin/ 里的一项算哪一类 ───────────────────────


def plugin_item_category(*, relative: str, name: str, suffix: str,
                         disabled_suffix: str) -> str | None:
    """`plugin/` 里这个文件算哪一类；返回 None 表示**不动**。

    `relative` 形如 `plugin/poser_config.txt`（用户配置按它比），`name` 是文件名。
    """
    # ★ 用户配置（Poser 的设置与快捷键）**一律不动**（2026-10-12）：它们会被下面的
    #   `.txt` 规则当成"插件日志"扫走，从而把用户改过的键位一起搬走。
    if is_user_config(relative):
        return None
    lowered = name.lower()
    disabled = (lowered.endswith(disabled_suffix.lower()) or "disabled" in lowered)
    if lowered.endswith(".dll") or disabled:
        return "plugin_payload"
    if suffix.lower() in {".txt", ".log"}:
        return "plugin_log"
    return None


def payload_detail(is_disabled: bool) -> str:
    """plugin payload 的说明（停用的副本要单独说，否则用户以为还原干净了）。"""
    if is_disabled:
        return msg("gameclean.plugin_payload_disabled")
    return msg("gameclean.plugin_payload_injected")


# ─────────────────────── ReShade 痕迹的内容级判定 ───────────────────────


def reshade_marker_needs_content_check(name: str) -> bool:
    """`.dll` 才要内容级判定（`ReShade.ini` 这种文件名本身就是铁证）。"""
    return name.lower().endswith(".dll")


def reshade_marker_allowed(*, name: str, looks_like_payload: bool) -> bool:
    """这条 ReShade 痕迹**该不该**进清单。

    为什么需要内容级判定（2026-10-01 修）：`d3d12.dll` 这类文件**只凭文件名**判定太宽
    —— 终末地是 DX12 游戏，游戏自带或他方放的正版 d3d12.dll 会被当成"ReShade 痕迹"移走，
    而它不在补回名单里。
    """
    if reshade_marker_needs_content_check(name):
        return bool(looks_like_payload)
    return True


# ─────────────────────── 备份文件（`.bak` 变体） ───────────────────────


def backup_variant_patterns(base: str) -> tuple[str, ...]:
    """`<名字>` 在游戏目录里**遗留的备份变体**（`<名字>.bak*` 等）；带路径的返回空。

    ⚠️ 只认**已知注入相关名字**的备份变体：游戏自己带的、用户自己放的 `.bak` 一律不碰。
    """
    if not base or has_path_separator(base):
        return ()
    return tuple(base + suffix for suffix in BACKUP_VARIANT_SUFFIXES)


# ─────────────────────── 备份清单的 kind 与排序 ───────────────────────


def backup_kind(directory_name: str, manifest_kind: str) -> str:
    """这份备份是哪一类：清单里写了就用它，没写就按目录名推断（兼容旧备份）。

    ⚠️ `kind` 是**区分备份用途**的唯一判据（2026-10-04 加）：`restore()` 默认要挑
    "净化备份（clean）"，不能挑到 `quarantine_injector` 留下的 `ngx-conflict-*`
    —— 那份里是 OptiScaler 的文件，把它"还原"回游戏目录正是我们要避免的事。
    """
    if manifest_kind:
        return manifest_kind
    return NGX_CONFLICT_KIND if directory_name.startswith(NGX_CONFLICT_PREFIX) else "clean"


def is_restorable_kind(kind: str) -> bool:
    """这个 kind 能不能当"还原源"（`clean` / `libs` 能；`ngx_conflict` 不能）。"""
    return kind in RESTORABLE_KINDS


def restorable_first(row: dict[str, Any]) -> bool:
    """排序键：能还原的备份排前面（同 kind 内保持"名字降序 = 时间新在前"）。

    ★ 2026-10-06：`libs`（Streamline 运行库替换前的原版）**也是"能一键还原"的备份**，
    与 `clean` 同权；只有 `ngx_conflict`（装的是"要移走的东西"）才不许被当成还原源。
    """
    return not is_restorable_kind(str(row.get("kind") or ""))
