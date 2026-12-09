# SPDX-License-Identifier: AGPL-3.0-only
r"""staging（给游戏加载的那份副本）：够不够、有没有被旧版本改坏。

⚠️ **为什么要抽查完整性**（2026-10-02 外部反馈的教训）：0.9.2 之前那个 bug 会把 staging 里
Mod ini 的 **shader 汇编 `endif`** 删掉（`[ShaderRegex*.Pattern.Replace]` 段，实测
`RabbitFX.ini` 删 62 行、湿润效果修复删 11 行、旗袍 `CutoutMask.ini` 删 4 行）⇒ 汇编不闭合
⇒ 驱动着色器编译器崩（`nvgpucomp64`）或模型干脆不出。

⚠️ **用户的 Mod 库是红线**：库里的原件要是也坏了，这里**只报不动**。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def stage_and_prepare(ports: _ports.Ports, config: Any,
                      log: Callable[[str], None] | None = None) -> Any:
    r"""把选中的 Mod 重新 stage 进 `Mods\`（两条路共用这一处，别各写一份）。

    ⚠️ 空列表的语义是「全部激活」：`effective_selected_mods` 为空时**绝不能**调它，
    否则会把整个 library stage 进 Mods，并把用户自己放进去的 Mod 全部清掉
    （2026-09-27 实测：这个调用点导致"用控制器启动就崩、手动启动正常"）。
    """
    components = ports.components
    return components.stage_and_prepare(
        config,
        selected_ids=config.effective_selected_mods,
        hotkey_takeover=components.resolve_hotkey_takeover(
            config, config.controller_dir, log=log),
        allow_same_character=bool(getattr(config, "allow_same_character_mods", False)),
        prefer_internal_dependencies=bool(getattr(config, "prefer_internal_dependencies", True)),
    )


def broken_inis(ports: _ports.Ports, mods_dir: Path) -> list[dict[str, Any]]:
    r"""staging 里有没有"被旧版误删了汇编 `endif`"的 ini（我们自己的产物，可以放心重建）。"""
    files = ports.files
    broken: list[dict[str, Any]] = []
    if not files.is_dir(mods_dir):
        return broken
    for child in files.glob(mods_dir, "MC_*"):
        if not child.is_dir() or child.name == "MC_Controller":
            continue
        for item in ports.components.find_unbalanced_asm_inis(child, limit=8):
            broken.append({"mod": child.name, **item})
            break                      # 一个 Mod 记一条就够
    return broken


def library_sources_broken(ports: _ports.Ports, config: Any,
                           broken: list[dict[str, Any]]) -> list[dict[str, Any]]:
    r"""把 staging 里那些坏 ini 映射回**库里的源文件**，看库里的原件是不是也坏了。

    ⚠️ **为什么必须先看这一步**：staging 是**从库复制出来的**。如果库里的原件也被改坏
    （不是我们干的 —— 我们从来只改 staging 副本；可能是别的工具或手动编辑），那"重新生成
    staging"只会把坏文件再复制一遍，**看起来修好了、其实没有**，下次自检又来一遍。
    而**用户的 Mod 库是红线：任何情况都不动**（除非他自己点「移出 Mod 库」）——
    所以这种情况只能**如实报告 + 让他重新下载那些 Mod**，绝不自动改库。
    """
    files = ports.files
    components = ports.components
    bad: list[dict[str, Any]] = []
    try:
        mods = components.scan_library(config)
    except Exception:  # noqa: BLE001
        return bad
    by_dir = {f"MC_{components.safe_name(m.group)}_{components.safe_name(m.name)}": m for m in mods}
    for item in broken:
        mod = by_dir.get(str(item.get("mod") or ""))
        if mod is None:
            continue
        try:
            rel = files.relative_to(item["path"], config.staging_mods_path / str(item["mod"]))
        except (KeyError, ValueError):
            continue
        detail = components.ini_asm_if_unbalanced(mod.path / rel)
        if detail:
            bad.append({"mod": mod.name, "file": str(rel).replace("\\", "/"), **detail})
    return bad


def check_staging(ports: _ports.Ports, config: Any, report: Report,
                  log: Callable[[str], None] | None = None) -> None:
    r"""选中的 Mod 必须有对应的 MC_ staging 目录；**已有的 staging 还要抽查完整性**。

    而**已经生成过的 staging 会一直带着伤**：用户升级到新版后若不重新「一键启动」，
    游戏读到的仍是坏的，他会以为"新版没用"。所以这里主动发现 + **按库里的原件自动重新生成**。
    """
    files = ports.files
    if not config.effective_selected_mods:
        report.add("staging", True, "没有选中任何 Mod（跳过）")
        return
    mods_dir = config.staging_mods_path
    existing = ([d for d in files.glob(mods_dir, "MC_*")
                 if d.is_dir() and d.name not in {"MC_Controller"}]
                if files.is_dir(mods_dir) else [])
    broken = broken_inis(ports, mods_dir) if existing else []
    if existing and not broken:
        report.add("staging", True, f"{len(existing)} 个 MC_ Mod 已 staging")
        return

    # 先确认库里的原件是好的 —— 库要是也坏了，重建 staging 只是把坏文件再复制一遍
    if broken:
        lib_broken = library_sources_broken(ports, config, broken)
        if lib_broken:
            items = "、".join(f"{i['mod']}（{i['file']}，缺 {i['missing']} 个 endif）"
                              for i in lib_broken[:3])
            report.add(
                "staging", False,
                f"你的 **Mod 库里**有 {len(lib_broken)} 个文件被改坏了：{items} —— 这是**库里的原件**"
                f"受损（不是本程序改的：我们只改给游戏加载的那份副本），重新生成也修不好。"
                f"请重新下载这些 Mod；**我们不会动你的 Mod 库**。",
                manual=True,
            )
            if log:
                log(f"staging 完整性: 库里的原件受损，未自动处理（不动用户库）：{items}")
            return

    try:
        result = stage_and_prepare(ports, config, log=log)
        if broken:
            names = "、".join(item["mod"].replace("MC_", "", 1) for item in broken[:3])
            more = f" 等 {len(broken)} 个" if len(broken) > 3 else ""
            report.add(
                "staging", True,
                f"发现 staging 里有 {len(broken)} 个 Mod 的 ini 被**旧版本**改坏"
                f"（shader 汇编里少了 `endif`，会让游戏崩或模型不显示）：{names}{more}"
                f" —— 已按你库里的原件重新生成（库里的文件一直没动过）",
                fixed=True,
            )
            report.action("按库里原件重新生成被旧版改坏的 staging")
            if log:
                log(f"staging 完整性: 旧版误删 endif 的 Mod 已重新生成：{names}{more}")
        else:
            report.add("staging", True, f"已重新 staging {result.get('patch_count', 0)} 个 Mod", fixed=True)
            report.action("重新 staging 选中的 Mod")
    except Exception as exc:  # noqa: BLE001
        report.add("staging", False, f"staging 失败: {exc}", manual=True)
