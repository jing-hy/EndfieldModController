# SPDX-License-Identifier: AGPL-3.0-only
"""**来源规则**：随包资产从哪里来、多根之间怎么合并、哪一组算"没有来源"。

判据集中在这里，是因为它们各自都踩过坑（按条目合并 / 每一组都得有来源 / 退役条目
在展开前就要剔掉）。接口层只负责"这个目录有没有 manifest.json、清单里写了什么"。
"""
from __future__ import annotations

from typing import Any, Iterator

from ...assets import constants as _kd

from . import ports as _ports


def iter_assets(ports: _ports.Ports, config: Any) -> Iterator[tuple[str, Any, str, dict[str, Any]]]:
    """依次产出 (组名, **该条目所在的**资产目录, 文件名, 清单条目)。

    ★★ **按条目合并多个候选根**（2026-10-06 定案）：见 `assets/roots.py` 的 `asset_roots()` ——
    只取"第一个命中的根"时，用户机器上那句旧的 `<数据根>\\assets\\` 会一直命中，
    **exe 内嵌的新清单永远轮不到** ⇒ "只换 exe"的升级拿不到任何新增/替换的随包资产
    （实测：某个 addon 的条目不在旧清单里 ⇒ 开着开关也永远展不出来；
    NR 引擎换代还变成"停用了旧的、又按旧清单把旧的装回来"）。
    合并口径：**优先级高的根先出**，同名条目取先出现的那个（数据根里用户自放的仍优先）。
    ⚠️ 每个条目都带上**它自己所在的 root** —— 解压/校验要按那个目录去找 `.xz` 分卷，
    不能拿"第一个命中的根"去凑。
    """
    for group in _kd.ASSET_GROUPS:
        roots = ports.roots.asset_roots(config, group)
        if not roots:
            continue
        emitted: set[str] = set()
        for root in roots:
            for name, entry in (ports.roots.read_manifest(root).get("files") or {}).items():
                key = str(name)
                if key in emitted or not isinstance(entry, dict):
                    continue
                emitted.add(key)
                yield group, root, key, dict(entry)


def manifest_entries(ports: _ports.Ports, config: Any) -> list[tuple[str, Any, str, dict[str, Any]]]:
    # Lite 不含 ReShade：随包资产（dlss5 / nvngx 两组）本版本一个都不展开、也不报。
    if ports.environment.is_lite():
        return []
    return list(iter_assets(ports, config))


def missing_asset_groups(ports: _ports.Ports, config: Any) -> list[str]:
    """哪些资产组**一个可用来源都没有**（数据根 / exe 所在目录 / exe 内嵌 / 仓库，全都没命中）。

    **为什么要这个判据**（2026-10-12，来自一份真实诊断包 `diagnostics-20261012-001019`）：
    只下了单文件 exe 的机器上，`assets\\dlss5\\`（三个 addon + manifest）是**打进 exe 的**，
    而 `assets\\nvngx\\`（约 125 MB 分卷）与 `assets\\dlss5\\shaders|textures` **只在
    `assets-bundle.zip` 里**。于是清单非空 ⇒ 原来那句「`if not found` 才去拉资产包」**永远不触发**，
    缺的那部分谁也补不上。那台机器的表现是：

    * 面板「未安装 NR 运行时」—— `nvngx_dlssnr.dll` 落不下来（自检：`随包/本地都没有含该架构的运行库（已找到的候选：无）`）；
    * ReShade 报 `Failed to compile … DLSS5_Feed.fx: could not open included file 'ReShade.fxh'`
      —— 6 个 ReShade 标准头与 `Textures\\` 同样只在资产包里。

    ⇒ 判据必须是"**每一组都得有来源**"，缺哪一组就说明资产不完整，要拉一次 `assets-bundle.zip`。
    """
    return [group for group in _kd.ASSET_GROUPS if not ports.roots.asset_roots(config, group)]


def is_dlssnr_entry(item: tuple[str, Any, str, dict[str, Any]]) -> bool:
    """这条资产是不是"DLSS5 神经渲染运行库"（含各变体）？

    判据：它最终要落成的名字就是 `nvngx_dlssnr.dll`（`install_as` 优先，其次自身名）。
    """
    _group, _root, name, entry = item
    return str(entry.get("install_as") or name) == _kd.DLSSNR_TARGET


def is_retired(name: str) -> bool:
    """这条清单条目是不是**已退役**的旧 NR 引擎（含中文/拼音等历史命名）。"""
    lowered = str(name).lower()
    retired_names = {item.lower() for item in _kd.RETIRED_NR_ADDONS}
    return lowered in retired_names or (
        "renodx-dlss5-4.7" in lowered and lowered.endswith(".addon64"))


def filter_retired(items: list[tuple[str, Any, str, dict[str, Any]]],
                   *, log: _ports.Logger = None) -> list[tuple[str, Any, str, dict[str, Any]]]:
    """从清单里剔掉已退役的旧 NR 引擎（**展开之前**就剔，别让它落盘）。

    ⚠️⚠️ 为什么必须剔（2026-10-07 实测抓到）：
       数据根那份 `assets\\dlss5\\manifest.json` 可能是**旧的**（上面还列着
       `renodx-dlss5-4.7_汉化.addon64`），而合并口径是"数据根优先" ⇒ 旧条目依然生效
       ⇒ **展开时又把退役引擎铺回根目录** ⇒ 与新版**同名**（都叫 "DLSS 5 Neural Rendering"）
       ⇒ ReShade 报 `Failed to register add-on … already registered! (error 1114)`
       ⇒ **NR 实际没生效**（本机实测：`vtable::Hook(Failed to find …EvaluateFeature_C)`）。
       这是上游明确警告过的「Never install two neural add-ons … it does nothing at all」。
    """
    kept = [item for item in items if not is_retired(item[2])]
    if len(kept) != len(items):
        _ports.emit(log,
                    "随包清单里剔除了已退役的旧 NR 引擎（两个同名 neural addon 会导致两个都不工作）："
                    + "、".join(sorted(item[2] for item in items if is_retired(item[2]))))
    return kept
