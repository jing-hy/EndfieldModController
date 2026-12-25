# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 底座与生效 ini 的同步（enhancer / style 两段）。"""
from __future__ import annotations
import os
import shutil
from pathlib import Path
from typing import Any, Callable

from .. import edition
from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import state as _state

FILL_IF_ABSENT_KEYS: tuple[str, ...] = ("CameraFirstPerson",)


ENHANCER_SYNC_KEYS: tuple[str, ...] = (
    "CameraEFMICompatibility",
    # ⚠️ **`CameraFirstPerson` 故意不在这里**（2026-10-05 用户明确要求：
    #    「**你不要复写我的第一人称开启状态配置**」）。
    #    它确实是"相机 hook 能不能装上"的关键（值为 `0` 时 enhancer
    #    不会去装 hook ⇒ 永远等不到 `Camera controls installed.`），
    #    但**开不开第一人称是用户自己的偏好**，不该由一键启动替他决定。
    #    ⇒ 不在这里覆盖；只有它**整个键都不存在**时才由
    #    `FILL_IF_ABSENT_KEYS` 补一次默认（见下）。
    "CameraFirstPersonDialogue",
    "CameraFirstPersonMovement",
    "CameraMeshHeadHiding",
    "CameraSmoothPerspectiveTransition",
    "ShortcutFirstPerson",
    "Language",
)
PRESERVE_USER_VALUES: tuple[str, ...] = ("ShortcutFirstPerson",)


def _section_values(text: str, section: str) -> dict[str, str]:
    """把 ini 文本里某个 `[section]` 的键值读成 dict（纯函数，不碰磁盘）。"""
    values: dict[str, str] = {}
    inside = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            inside = stripped == section
            continue
        if inside and "=" in stripped:
            key, _, value = stripped.partition("=")
            values[key.strip()] = value.strip()
    return values


def sync_enhancer_text(
    source_text: str,
    target_text: str,
    keys: tuple[str, ...] = ENHANCER_SYNC_KEYS,
    preserve_user_values: tuple[str, ...] = PRESERVE_USER_VALUES,
) -> tuple[str, int]:
    """纯函数：把源 ini 的 `[endfield-enhancer]` 关键项同步进目标文本。

    返回 `(新文本, 改动项数)`；没改动时原样返回输入文本（调用方据此免写盘）。
    """
    good = _section_values(source_text, "[endfield-enhancer]")
    wanted = {key: good[key] for key in keys if key in good}
    fill_absent = {key: good[key] for key in FILL_IF_ABSENT_KEYS if key in good}
    if not wanted and not fill_absent:
        return target_text, 0
    combined = {**wanted, **fill_absent}

    out: list[str] = []
    inside = False
    section_seen = False
    present: set[str] = set()
    insert_at: int | None = None          # 段内最后一行之后的位置（用来补缺失的键）
    changed = 0
    for line in target_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            if inside and insert_at is None:
                insert_at = len(out)
            inside = stripped == "[endfield-enhancer]"
            if inside:
                section_seen = True
            out.append(line)
            continue
        if inside and "=" in stripped:
            key = stripped.partition("=")[0].strip()
            present.add(key)
            if key in wanted:
                current = stripped.partition("=")[2].strip()
                # ⚠️⚠️ **用户自己绑的快捷键不许被我们改回去**（2026-10-05：反馈者报
                # 「管理器会覆写它的快捷键」）。判据：目标里**已有非 0 值 ⇒ 原样保留**；
                # 只有"缺失或 0"才算没设过、补默认（`0` 在 enhancer 里是"没有绑定快捷键"）。
                # 不在此列的是**功能必需项**与用户明确要的中文 `Language` —— 照旧覆盖。
                if key in preserve_user_values and current not in ("", "0"):
                    out.append(line)
                    continue
                if wanted[key] != current:
                    out.append(f"{key}={wanted[key]}")
                    changed += 1
                    continue
        out.append(line)
    if inside and insert_at is None:
        insert_at = len(out)

    missing = [key for key in combined if key not in present]
    if not section_seen:
        # 整段都不在（初始化重建 ini 后的常态）⇒ 补段，否则这些键在生效那份里根本不存在
        out.extend(["", "[endfield-enhancer]"] + [f"{key}={combined[key]}" for key in combined])
        changed += len(combined)
    elif missing:
        position = insert_at if insert_at is not None else len(out)
        out[position:position] = [f"{key}={combined[key]}" for key in missing]
        changed += len(missing)
    if not changed:
        return target_text, 0
    return "\r\n".join(ln.replace("\r", "") for ln in out) + "\r\n", changed


def _sync_enhancer_section(source: Path, target: Path,
                           keys: tuple[str, ...] = ENHANCER_SYNC_KEYS,
                           preserve_user_values: tuple[str, ...] = PRESERVE_USER_VALUES) -> int:
    """把源 ini 里 `[endfield-enhancer]` 段的关键项同步进目标 ini，返回改了几项。

    为什么需要它：`core.py` 给游戏进程设了 `RESHADE_BASE_PATH_OVERRIDE` = `runtime\\reshade`，
    **ReShade 读的是那一份** `ReShade.ini`；而初始化只维护 `dlss5\\ReShade.ini`。
    两份内容会分叉 —— addon 首次运行会把**出厂值（全 0）**写进它读的那份，于是
    「与 EFMI 共存必需的 `CameraEFMICompatibility`」「F1 快捷键 `ShortcutFirstPerson`」
    「界面语言 `Language`」在生效的那份里都是默认值，用户看到的就是
    「第一人称又是英文 / 面板里点按钮没反应」（2026-10-03、2026-10-04 两次反馈）。

    `Language` 是**故意**纳入同步的（2026-10-03 改变主意）：addon 每次游戏启动都会把它读的
    那份写成出厂值，逐字保留"用户偏好"的结果就是「一键启动同步成中文 → 游戏一跑又变英文」，
    而用户明确要中文 ⇒ 每次一键启动都写回中文。

    ⚠️ 本函数是**壳**：判定与文本改写全在纯函数 `sync_enhancer_text` 里，这里只做
    "读两文件 → 判大小 → 必要时备份并原子写"。
    """
    # ⚠️ 同 prepare_reshade_runtime 的硬闸：超过 1 MB 的 ini 一律当损坏，别去读它
    # （3 GB 的版本一读就把内存吃爆 —— 2026-10-03 事故）
    try:
        if target.is_file() and target.stat().st_size > 1_048_576:
            return 0
    except OSError:
        return 0
    if not source.is_file() or not target.is_file():
        return 0
    new_text, changed = sync_enhancer_text(
        source.read_text(encoding="utf-8", errors="replace"),
        target.read_text(encoding="utf-8", errors="replace"),
        keys, preserve_user_values,
    )
    if not changed:
        return 0
    backup = target.with_name(target.name + ".bak-before-enhancer-sync")
    if not backup.exists():
        try:
            shutil.copy2(target, backup)
        except OSError:
            pass
    target.write_text(new_text, encoding="utf-8", newline="")
    return changed

STYLE_SYNC_KEYS: tuple[str, ...] = ("Font", "FontSize", "EditorFont", "EditorFontSize")


def sync_style_text(
    source_text: str,
    target_text: str,
    keys: tuple[str, ...] = STYLE_SYNC_KEYS,
) -> tuple[str, int]:
    """纯函数：把源 ini 的 `[STYLE]` 字体项同步进目标文本，返回 `(新文本, 改动项数)`。

    规则：**只补"目标里为空或缺失"的键**，不覆盖用户自己在 ReShade 里挑过的字体。
    """
    good = _section_values(source_text, "[STYLE]")
    wanted = {key: good[key] for key in keys if good.get(key)}
    if not wanted:
        return target_text, 0

    out: list[str] = []
    inside = False
    section_seen = False
    present: set[str] = set()
    insert_at: int | None = None
    changed = 0
    for line in target_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            if inside and insert_at is None:
                insert_at = len(out)
            inside = stripped == "[STYLE]"
            if inside:
                section_seen = True
            out.append(line)
            continue
        if inside and "=" in stripped:
            key = stripped.partition("=")[0].strip()
            present.add(key)
            value = stripped.partition("=")[2].strip()
            # ⚠️ 只在**目标为空**时才补（不要覆盖用户在 ReShade 里自己挑过的字体）
            if key in wanted and not value:
                out.append(f"{key}={wanted[key]}")
                changed += 1
                continue
        out.append(line)
    if inside and insert_at is None:
        insert_at = len(out)

    # 目标里**压根没有**这些键时也要补（但要避免覆盖用户已设的非空值 —— 上面那一步已经处理过）
    missing = [key for key in wanted if key not in present]
    if missing:
        if not section_seen:
            out.extend(["", "[STYLE]"] + [f"{key}={wanted[key]}" for key in missing])
        else:
            position = insert_at if insert_at is not None else len(out)
            out[position:position] = [f"{key}={wanted[key]}" for key in missing]
        changed += len(missing)
    if not changed:
        return target_text, 0
    return "\r\n".join(ln.replace("\r", "") for ln in out) + "\r\n", changed


def _sync_style_section(source: Path, target: Path,
                        keys: tuple[str, ...] = STYLE_SYNC_KEYS) -> int:
    """把源 ini 里 `[STYLE]` 段的字体相关项同步进目标 ini（**缺段补段、缺键补键**）。

    为什么需要：生效那份 `[STYLE] Font=` 为空时，第一人称的中文会因缺少中文字体而
    显示不出来（addon 自己会在日志里报 "Chinese font missing"）。用户 2026-10-04 报的
    「中文没了」正是两层叠在一起：语言被 addon 写回默认、字体键在生效那份里也是空的。

    壳：判定与文本改写都在纯函数 `sync_style_text` 里。
    """
    try:
        if target.is_file() and target.stat().st_size > 1_048_576:
            return 0
    except OSError:
        return 0
    if not source.is_file() or not target.is_file():
        return 0
    new_text, changed = sync_style_text(
        source.read_text(encoding="utf-8", errors="replace"),
        target.read_text(encoding="utf-8", errors="replace"),
        keys,
    )
    if not changed:
        return 0
    backup = target.with_name(target.name + ".bak-before-style-sync")
    if not backup.exists():
        try:
            shutil.copy2(target, backup)
        except OSError:
            pass
    target.write_text(new_text, encoding="utf-8", newline="")
    return changed

def sync_effective_reshade_ini(config: AppConfig, *, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把**游戏真正读的那份** `ReShade.ini` 对齐成我们配好的样子。

    哪份是"真正读的那份"：`core.py` / `launcher` 给游戏进程设
    `RESHADE_BASE_PATH_OVERRIDE` = `runtime\\reshade` ⇒ ReShade 以它为基准目录
    （`ReShade.log` 也写在那里，2026-10-04 在反馈者的诊断包里确认过）。
    而初始化（`initialize.ensure_all`）、面板字体（`ensure_panel_font`）都只维护
    `dlss5\\ReShade.ini` —— 两份必须显式对齐。

    ⚠️ **必须在初始化之后调用**（2026-10-04 的根因就在顺序上）：
    `prepare_reshade_runtime()` 跑在 `ensure_injections()`（内部会重建 `dlss5\\ReShade.ini`）
    **之前**，那时源 ini 可能还不存在 ⇒ 同步静默空转 ⇒ 生效那份保持 addon 写的
    `Language=0`（英文），用户看到的就是「第一人称的中文没了」。
    所以这个函数是**幂等**的，并且在启动流程里**调用两次**（prepare 之后一次保证目标存在，
    初始化之后再调一次保证内容正确）。
    """
    # Lite 不写任何 ReShade 文件：安装组件那条路（api._sync_firstperson_ini_after_install）
    # 也会直接调这里，所以判据放函数里一处。
    if edition.is_lite():
        return {"ok": False, "source": str(config.dlss5_ini_path), "target": "",
                "created": False, "enhancer": 0, "style": 0, "font": "",
                "reason": msg("common.lite_no_reshade")}
    source = config.dlss5_ini_path
    target = config.reshade_runtime_path / "ReShade.ini"
    result: dict[str, Any] = {"ok": False, "source": str(source), "target": str(target),
                              "created": False, "enhancer": 0, "style": 0, "font": ""}
    if not source.is_file():
        result["reason"] = f"源 ini 还不存在（{source}）—— 初始化生成后会自动再同步一次"
        if log is not None:
            log(f"第一人称设置: {result['reason']}")
        return result
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file():
            # 生效那份不存在（首次运行 / 被清掉）：直接复制我们配好的那份过去。
            # 否则 ReShade 会自建一份**出厂值**的 ini —— 中文、字体、快捷键全丢。
            shutil.copy2(source, target)
            result.update({"ok": True, "created": True})
            if log is not None:
                log(f"第一人称设置: 生效那份 ReShade.ini 不存在 → 已用配好的那份创建（{target}）")
            return result
        result["enhancer"] = _sync_enhancer_section(source, target)
        result["style"] = _sync_style_section(source, target)
        from .. import reshade_integration

        font = reshade_integration.ensure_panel_font(config, log=None, ini=target)
        result["font"] = str(font.get("font") or "")
        result["font_reason"] = str(font.get("reason") or "")
        result["ok"] = True
        if log is not None:
            log(f"第一人称设置: 已写入生效那份 ReShade.ini（第一人称 {result['enhancer']} 项、"
                f"字体 {result['style']} 项"
                + (f"，字体指向 {result['font']}" if result["font"] else "")
                + "）")
        return result
    except OSError as exc:
        result["reason"] = f"写入失败: {exc}"
        if log is not None:
            log(f"WARN 第一人称设置: 写入生效那份 ReShade.ini 失败: {exc}")
        return result


def prepare_reshade_runtime(config: AppConfig, controller_dir: Path) -> dict[str, Any]:
    """Prepare the ReShade base directory without writing anything into the game dir.

    ⚠ 2026-10-01 修正：面板必须写到 **ReShade 自己的 base 目录**（`d3d12.dll` 所在处
    = `dlss5`；ReShade 日志写死了 `Searching for add-ons ... in '<base>'`）。旧实现
    写到 `runtime\\reshade\\Addons\\`，那份文件永远不会被加载 —— 见
    `reshade_integration` 模块头的说明。
    """
    # Lite 不写任何 ReShade 文件：别的入口（api.prepare / api.repair_integrity）也会
    # 走到这里，判据就放在函数里一处，别指望每个调用点都记得跳过。
    if edition.is_lite():
        return {"reshade_dir": "", "panel_dir": "", "addon": "", "actions_tsv": "",
                "user_ini_path": str(config.user_ini_path), "deploy": {},
                "skipped": "轻量版不含 ReShade"}
    reshade_dir = config.reshade_runtime_path
    reshade_dir.mkdir(parents=True, exist_ok=True)
    (reshade_dir / "reshade-shaders" / "Shaders").mkdir(parents=True, exist_ok=True)
    (reshade_dir / "reshade-shaders" / "Textures").mkdir(parents=True, exist_ok=True)

    # 面板的实际落点（base = dlss5，能定位到游戏目录时再补一份）
    result = reshade_integration.deploy_panel(config, Path(controller_dir))
    base = config.dlss5_path
    installed_addon = base / reshade_integration.ADDON_NAME
    if not getattr(config, "inject_reshade_ui", True):
        # 用户明确不要面板：把它挪开（可逆），但**整合 Mod 快捷键**要面板才能用 ——
        # 那种情况下 `resolve_hotkey_takeover` 会拒绝接管，不会出现"锁了键没面板"。
        for name in (reshade_integration.ADDON_NAME,) + reshade_integration.LEGACY_ADDON_NAMES:
            target = base / name
            if target.is_file():
                disabled = target.with_name(target.name + ".disabled")
                try:
                    if disabled.exists():
                        disabled.unlink()
                    target.rename(disabled)
                except OSError:
                    pass

    actions_tsv = base / "actions.tsv"
    # ⚠️ 2026-10-03 实测修正：`core.py` 会给游戏进程设 `RESHADE_BASE_PATH_OVERRIDE`
    # = `runtime\reshade`，**ReShade 就以此为基准目录**（今天 11:36 的 ReShade.log 是
    # `Searching for add-ons ... in 'D:\zmdmod\modtest\runtime\reshade\Addons'` +
    # `Failed to iterate all files ... error code 3`）。也就是说这份 ini **确实会被读**，
    # 而它里面的 `AddonPath=Addons` 指向一个**从来没人创建**的子目录 ⇒ 所有 addon 都加载不到
    # （现象：ReShade 界面在、但 DLSS5 / 第一人称 / 面板的标签全没有）。
    #
    # 所以两件事一起做：
    #   ① `AddonPath` 写成**指向真正放 addon 的目录（dlss5）的绝对路径** —— 不论基准目录是谁都找得到；
    #   ② 同时在基准目录下**建好 `Addons\` 并放一份 addon** 兜底（万一它优先看相对路径）。
    addons_dir = reshade_dir / "Addons"
    try:
        addons_dir.mkdir(parents=True, exist_ok=True)
        for name in (reshade_integration.ADDON_NAME,) + reshade_integration.LEGACY_ADDON_NAMES:
            src = base / name
            if src.is_file():
                dst = addons_dir / name
                try:
                    if dst.is_file():
                        s_st, d_st = src.stat(), dst.stat()
                        if s_st.st_size == d_st.st_size and s_st.st_mtime_ns == d_st.st_mtime_ns:
                            continue
                except OSError:
                    pass
                shutil.copy2(src, dst)
    except OSError as exc:
        _state._append_log(config, f"往 runtime\\reshade\\Addons 放面板失败（忽略）: {exc}")

    # `initialize._rebuild_ini` 会把这份当"[endfield-enhancer] 段的历史来源"之一，
    # 所以照旧写一份，保持既有行为。同步动作写在本函数末尾（必须在写 ini 之后）。
    #
    # ⚠️ 2026-10-03 实测第三个同源问题：**search path 原先写成相对基准目录的路径**。
    # 这份 ini 由 `RESHADE_BASE_PATH_OVERRIDE`（launcher 启动时设成 `runtime\reshade`）指成
    # 基准目录后被真正读取，而 `AddonPath=Addons` / `EffectSearchPaths=reshade-shaders\...`
    # 都**相对这个基准**解析 ⇒ 找的是 `runtime\reshade\` 下的东西，可 ReShade 本体
    # （`d3d12.dll`）、addon、shader **全都在 `dlss5\`**。ReShade 日志的原话：
    #     Failed to iterate all files in '...\runtime\reshade\Addons' with error code 3
    #     DLSS5_Feed.fx is not loaded (technique/textures missing)
    # ⇒ 一个 addon 都加载不到、feed shader 也找不到，DLSS5 一帧都出不来。
    #
    # 修法：一律用**相对路径**（用户 2026-10-03 明确要求「不要用绝对路径」——
    # 数据根可能整体搬走，写死盘符会失效）。相对谁？相对这个基准目录本身，
    # 所以用 `os.path.relpath` 动态算（`dlss5_dir` 是可配置的，不能写死 `..\dlss5`）。
    # ⚠️⚠️ **2026-10-03 回滚开关**：用户实测「开 DLSS5 或第一人称就崩、两个都关就能启动」，
    # 而这两项唯一共同点是**注入 d3d12.dll**（`want_base = dlss5 or firstperson`）。
    # 记忆里已定案"终末地只有 Vulkan/DX11、靠 D3D11on12 桥接"⇒ **不是 D3D11/D3D12 的固有冲突**，
    # 于是最大嫌疑落在我这轮改过的两处（这份 ini 的路径、extra_libraries 条数）。
    # 改动前用的是**绝对路径**（`AddonPath={base}`），我为了满足"不要绝对路径"改成了
    # `..\dlss5` —— 理论上等价，但实测就是崩，所以不再靠推理：
    # `reshade_use_absolute_paths = True` 时**完全回到改动前的写法**，用来一次判定是不是我改坏的。
    use_abs = bool(getattr(config, "reshade_use_absolute_paths", True))
    if use_abs:
        rel = str(base)                       # 改动前：绝对路径，不论基准目录是谁都找得到
    else:
        try:
            rel = os.path.relpath(base, reshade_dir)
        except ValueError:            # 跨盘符时 relpath 会抛 ValueError，退回用目录名
            rel = base.name
    shaders_rel = os.path.join(rel, "reshade-shaders", "Shaders")
    textures_rel = os.path.join(rel, "reshade-shaders", "Textures")
    wanted_keys = {
        "AddonPath": rel,
        "EffectSearchPaths": shaders_rel + "\\**",
        "TextureSearchPaths": textures_rel + "\\**",
        "PresetPath": os.path.join(rel, "ReShadePreset.ini"),
    }

    # ⚠️⚠️ 2026-10-03 **关键修正：合并写入，绝不整份覆盖**。
    # 旧实现是 `write_text(ini_text)` —— 只生成 `[ADDON]` + `[GENERAL]` 两段就盖掉整个文件，
    # 于是每次一键启动都会把 **`[STYLE]`（字体）、`[endfield-enhancer]`（第一人称的语言等）**
    # 这些段整段抹掉。实测证据：11:56 补好的 `[STYLE] Font=C:\WINDOWS\Fonts\msyh.ttc`，
    # 到 12:15 又变回空 —— 而"字体为空"正是第一人称中文显示不出来的原因
    # （addon 自己会报 `Chinese font missing`）。用户看到的「还是英文」就是这么来的。
    # 现在只更新上面这 4 个键，其它段和键一律原样保留。
    ini_path = reshade_dir / "ReShade.ini"
    existing: list[str] = []
    # ⚠️ **读之前先检查大小**（2026-10-03 事故）：这份 ini 正常情况下 **几 KB**，
    # 而实测出现过 **3 GB 全是空行**的版本 —— 一读就把内存吃到 23 GB、CPU 打满、
    # 界面未响应且关不掉（用户原话「现在mod管理器未响应，关不掉」）。
    # faulthandler 抓到的栈正是卡在 `ini_path.read_text(...)` 这一行。
    # 这里加一道硬闸：超过 1 MB 一律**当作损坏**、丢弃并重建，绝不去读它。
    # （重建内容就是下面 `if not existing:` 那套标准段，功能不受影响。）
    try:
        if ini_path.is_file() and ini_path.stat().st_size > 1_048_576:
            _state._append_log(
                config,
                f"WARN runtime\\reshade\\ReShade.ini 异常膨胀到 "
                f"{ini_path.stat().st_size / 1048576:.1f} MB，判定为损坏 → 丢弃重建",
            )
            try:
                ini_path.unlink()
            except OSError:
                pass
    except OSError:
        pass
    if ini_path.is_file():
        try:
            # ⚠️⚠️ **必须先把换行规范化**（2026-10-03 定案的真正根因）。
            # 症状：这份 ini 会**指数级膨胀**（6 → 11 → 20 → 40 → … 约 30 次到 3 GB），
            # 而读它时把内存吃到 23 GB、CPU 打满、界面未响应且关不掉
            #（faulthandler 抓到的栈正是卡在这一行的 read_text）。
            #
            # 机制：文件里出现过 `\r\r\n`。`splitlines()` 会把它当成**两个**行分隔 ——
            # 第一行是空的、第二行才是真内容 —— 于是凭空多出一个**空行**；
            # 那个空行被原样写回去，下次读到更多 `\r\r\n`，空行再翻倍。
            # ❗ 光对结果行做 `rstrip("\r")` **没用**：那个 `\r` 早被 splitlines 消耗掉了。
            # 正解是**在拆行之前**把 `\r\r\n`（以及裸 `\r`）规范成 `\n`。
            raw = ini_path.read_text(encoding="utf-8", errors="replace")
            raw = raw.replace("\r\n", "\n").replace("\r", "\n")
            existing = raw.splitlines()
        except OSError:
            existing = []

    if not existing:
        merged = ["[ADDON]", f"AddonPath={rel}", "", "[GENERAL]",
                  f"EffectSearchPaths={wanted_keys['EffectSearchPaths']}",
                  f"TextureSearchPaths={wanted_keys['TextureSearchPaths']}",
                  f"PresetPath={wanted_keys['PresetPath']}", ""]
    else:
        merged, section, seen = [], "", set()
        for line in existing:
            text = line.strip()
            if text.startswith("["):
                # 离开某段时，把它缺的键补上（保证 [ADDON]/[GENERAL] 一定被写好）
                if section == "[ADDON]" and "AddonPath" not in seen:
                    merged.append(f"AddonPath={rel}")
                if section == "[GENERAL]":
                    for key in ("EffectSearchPaths", "TextureSearchPaths", "PresetPath"):
                        if key not in seen:
                            merged.append(f"{key}={wanted_keys[key]}")
                section = text
                seen = set()
                merged.append(line)
                continue
            if "=" in text:
                key = text.partition("=")[0].strip()
                if key in wanted_keys:
                    merged.append(f"{key}={wanted_keys[key]}")
                    seen.add(key)
                    continue
            merged.append(line)
        # ⚠️ **文件末尾那一段也要补全**（2026-10-04 修）。
        # 上面的补键是在"遇到下一个段头"时触发的 ⇒ **最后一段**（通常是 `[GENERAL]`，
        # 后面没有别的段了）永远走不到那段代码：实测 `runtime\reshade\ReShade.ini` 里
        # `[GENERAL]` 少了 `TextureSearchPaths` / `PresetPath` —— 前者缺失意味着
        # **DLSS5 找不到纹理**，而它一直没被补上（直到文件后面出现别的段才顺带补）。
        # 现在循环结束后对"最后那一段"做同样的事，一次调用就收敛（也顺带让
        # 「反复调用 ini 不增长」这条回归重新成立 —— 以前它靠"永远补不全"侥幸通过）。
        if section == "[ADDON]" and "AddonPath" not in seen:
            merged.append(f"AddonPath={rel}")
        if section == "[GENERAL]":
            for key in ("EffectSearchPaths", "TextureSearchPaths", "PresetPath"):
                if key not in seen:
                    merged.append(f"{key}={wanted_keys[key]}")
        # 文件里压根没有这两个段时，补在末尾
        if "[ADDON]" not in [ln.strip() for ln in merged if ln.strip().startswith("[")]:
            merged += ["", "[ADDON]", f"AddonPath={rel}"]
        if "[GENERAL]" not in [ln.strip() for ln in merged if ln.strip().startswith("[")]:
            merged += ["", "[GENERAL]",
                       f"EffectSearchPaths={wanted_keys['EffectSearchPaths']}",
                       f"TextureSearchPaths={wanted_keys['TextureSearchPaths']}",
                       f"PresetPath={wanted_keys['PresetPath']}"]

    try:
        # ⚠️⚠️ **必须显式给 newline=""**（2026-10-03 定案的真正根因，就这一步）。
        # `write_text` 默认 `newline=None` ⇒ 文本模式会把 `\n` **再转一次**成 `\r\n`；
        # 而这里拼串用的是 `"\r\n".join(...)` ⇒ 两个 `\r` 叠加成 **`\r\r\n`**。
        # 后果：`splitlines()` 把 `\r\r\n` 当两个换行 ⇒ 凭空多一个空行 ⇒ 写回又多一个
        # ⇒ **空行指数级翻倍**（6 → 11 → 20 → 40 → … 约 30 次就是 3 GB），
        # 而读它时把内存吃到 23 GB、CPU 打满、界面未响应且关不掉。
        # `newline=""` 表示"不做任何换行转换"，这样拼出去的是什么就写什么。
        # 每行再剥掉裸 `\r` 作为双保险。
        ini_path.write_text(
            "\r\n".join(ln.replace("\r", "") for ln in merged) + "\r\n",
            encoding="utf-8",
            newline="",
        )
    except OSError as exc:
        _state._append_log(config, f"写入 runtime\\reshade\\ReShade.ini 失败（忽略）: {exc}")

    # ⚠️ 2026-10-03 实测同源问题：**第一人称的配置与中文字体也得同步到这份 ini**。
    # ReShade 以基准目录（= runtime\reshade）为准，所以它读的 `[endfield-enhancer]` /
    # `[STYLE]` 段是**这份**；而初始化只维护 `dlss5\ReShade.ini`。两份会分叉：
    #   * addon 首次运行把它读的那份写成**出厂值（全 0）** ⇒ `CameraEFMICompatibility=0`
    #     （与 EFMI 共存必需）、`ShortcutFirstPerson=0`（F1 没配上）、`Language=0`（英文）；
    #   * `[STYLE] Font` 为空 ⇒ addon 报 `Chinese font missing` ⇒ 中文显示成方块。
    # 2026-10-04 把这段收敛成 `sync_effective_reshade_ini()`（它会补段/补键），并且
    # **启动流程里还会在初始化之后再调一次** —— 因为这一步跑在 `initialize` 之前，
    # 那时 `dlss5\ReShade.ini` 可能还不存在（11:33 那份日志就是 `没有 …dlss5\ReShade.ini`
    # ⇒ 同步静默空转 ⇒ 生效那份留着 addon 写的 `Language=0` ⇒ 用户看到「中文没了」）。
    sync_effective_reshade_ini(config, log=lambda message: _state._append_log(config, message))

    return {
        "reshade_dir": str(reshade_dir),
        "panel_dir": str(base),
        "addon": str(installed_addon) if installed_addon.is_file() else "",
        "actions_tsv": str(actions_tsv) if actions_tsv.is_file() else "",
        "user_ini_path": str(config.user_ini_path),
        "deploy": result,
    }
