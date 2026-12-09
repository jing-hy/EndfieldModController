# SPDX-License-Identifier: AGPL-3.0-only
"""INI 原语（接口层）：**给一段文本，说改完之后长什么样**。

ReShade 的 `ReShade.ini` / preset 都是"行式 ini"，而且有几个**极其脆**的既有格式：

* `preset` 只能**就地增补**，整体重写会砸掉 ReShade 自己写的那 17 KB（500+ technique 排序
  与各效果的变量表），连"已启用"状态一起丢；
* technique 全名是 `<Technique>@<effect 相对路径>`，路径写错 ReShade 就认不出；
* 段可以整段缺失（`[endfield-enhancer]` / `[INSTALL]`），缺失时要插在最前面。

这些都是"怎么动手"的细节，所以放接口层；**要不要改、改完怎么报**在
`usecases/selfcheck/`。

⚠️ 本模块不 import 用例层，也不 import 门面；只 import 纯数据 `constants` 与自己。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from . import files as _files
from .constants import (
    BUILTIN_RESHADE_INI_BASE,
    DLSS5_MV_PROVIDER_LAUNCHPAD,
    ENHANCER_SECTION,
    FIRSTPERSON_DEFAULT_SECTION,
    FIRSTPERSON_LANGUAGE_ZH,
    NR_KEY,
    NR_SECTION,
)


def set_key(text: str, section: str, key: str, value: str) -> tuple[str, bool]:
    """在 `[section]` 段内把 `key` 设为 `value`（存在就替换、不存在就插到段首）。

    返回 `(新文本, 是否有改动)`；无改动时原样返回输入（调用方据此决定要不要写盘）。
    段不存在时把整段追加到文件末尾。**只在目标段内动手**，不会碰同名的其它段。
    """
    lines = [line.rstrip("\r") for line in text.split("\n")]
    header = f"[{section}]"
    start: int | None = None
    for index, line in enumerate(lines):
        if line.strip().lower() == header.lower():
            start = index
            break
    pattern = re.compile(rf"^\s*{re.escape(key)}\s*=", re.I)
    if start is None:
        while lines and not lines[-1].strip():
            lines.pop()
        lines.extend(["", header, f"{key}={value}", ""])
        return "\n".join(lines), True
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].lstrip().startswith("["):
            end = index
            break
    for index in range(start + 1, end):
        if pattern.match(lines[index]):
            if lines[index].strip() == f"{key}={value}":
                return text, False
            lines[index] = f"{key}={value}"
            return "\n".join(lines), True
    lines.insert(start + 1, f"{key}={value}")
    return "\n".join(lines), True


def merge_line(body: str, key: str, required: list[str], *, front: bool = False) -> str:
    """把 `required` 并入 preset 里 `key=` 那一行（逗号分隔、去重、保序）。

    ⚠️ **绝不要整体重写 preset**：ReShade 自己写出来的那份有 17 KB —— 含 500 多个
    technique 的排序，以及每个效果的变量表（`[MartysMods_LAUNCHPAD.fx]` 之类）。
    整体重写会把它们全砸掉，**连 technique 的"已启用"状态一起丢**，于是下次启动
    Launchpad 又变回 DISABLED（2026-09-29 反复踩这个坑）。所以只能"就地增补"。
    """
    lines = [line.rstrip("\r") for line in body.split("\n")]
    for index, line in enumerate(lines):
        if line.lstrip().startswith("[") or "=" not in line:
            continue
        if line.split("=", 1)[0].strip() != key:
            continue
        items = [item.strip() for item in line.split("=", 1)[1].split(",") if item.strip()]

        def _bare(name: str) -> str:
            return name.split("@", 1)[0] if "@" in name else name

        # ⚠️⚠️ **同名 technique 但 effect 路径不同 ⇒ 换成调用方给的那个**（2026-10-07 修）。
        #    根因：下面按 `_bare()`（`@` 前面那段）去重，而
        #      `MartysMods_Launchpad@MartysMods_LAUNCHPAD.fx`        ← 旧写法，少了目录
        #      `MartysMods_Launchpad@iMMERSE\MartysMods_LAUNCHPAD.fx` ← ReShade 真正认的全名
        #    两者的 `_bare` 相同 ⇒ 旧的短名字永远被当作"已经存在"⇒ **修了等于没修**。
        #    这就是"自检报 fixed=True、文件却纹丝不动"的原因；而 ReShade 认不出短名字，
        #    插件日志里就是 `provider MartysMods_Launchpad is installed but DISABLED`。
        for wanted in required:
            wanted_bare = _bare(wanted)
            for position, item in enumerate(items):
                if _bare(item) == wanted_bare and item != wanted:
                    items[position] = wanted
                    break

        have = {_bare(item) for item in items}

        if front:
            # ⚠️⚠️ **`front` 必须一次性插到最前面**（2026-10-04 修）。
            # 原来对 `required` 逐个 `items.insert(0, name)` —— 这会把列表**反序**：
            # 调用方传 `[launchpad, feed]` 想要"launchpad（provider）在前"，
            # 实际写出来是 **feed 在前**。而 `DLSS5_Feed.fx` 的说明书明确要求
            # provider 排在它**上面**，写反了 addon 就会报
            # `motion-vector provider MartysMods_Launchpad is installed but DISABLED:
            #  enable it above DLSS 5 Feed.` —— 那次"顺序修正"实际从未生效
            #（只有"整行不存在"的追加分支是对的，而真实 preset 里这两行总是存在）。
            missing = [name for name in required if _bare(name) not in have]
            items[:0] = missing
            for name in missing:
                have.add(_bare(name))
        else:
            for name in required:
                bare = _bare(name)
                if bare not in have:
                    items.append(name)
                    have.add(bare)
        lines[index] = f"{key}=" + ",".join(items)
        return "\n".join(lines)
    # 没有这一行就追加
    while lines and not lines[-1].strip():
        lines.pop()
    lines.append(f"{key}=" + ",".join(required))
    return "\n".join(lines)


def effect_relative_path(shaders_root: Path, file_name: str) -> str:
    r"""在 shaders 目录里找到这个 effect，返回**相对路径**（如 `iMMERSE\MartysMods_LAUNCHPAD.fx`）。

    为什么必须带路径（2026-10-07 用户实测「注入进去了，但是 reshade 还是报错 / DLSS5 和
    第一人称没加载」）：ReShade 的 technique 全名就是 `<Technique>@<effect 相对路径>`。
    `DLSS5_Feed.fx` 落在 shaders **根目录**，写文件名就对；而
    `MartysMods_LAUNCHPAD.fx` 在 **`iMMERSE\` 子目录**里 —— 只写文件名时 ReShade
    **认不出这个 technique**，于是插件日志里出现

        [feed] motion-vector provider MartysMods_Launchpad is installed but DISABLED:
               enable it above DLSS 5 Feed.
        NR-VERDICT v3 state=UNAVAILABLE

    （没有运动矢量 ⇒ 神经渲染建不起来 ⇒ 面板上"成功NR帧 0"）。
    ⚠️ 而我们的自检**一直报 OK**：它只查 preset 文本里那两行在不在，而两份都写着 `=1` ——
    从不检查 ReShade 认不认这个名字。所以这里**按磁盘实际位置算路径**，不写死目录名
    （shader 包升级换了子目录时也能自己跟对）。
    """
    if not shaders_root.is_dir():
        return file_name
    for candidate in sorted(shaders_root.rglob(file_name)):
        if candidate.is_file():
            return candidate.relative_to(shaders_root).as_posix().replace("/", "\\")
    return file_name


def ensure_mv_provider(text: str) -> tuple[str, bool]:
    r"""确保 `[GENERAL]` 的 `PreprocessorDefinitions` 里有 `DLSS5_MV_PROVIDER=1`（Launchpad）。

    不加这一项，DLSS5_Feed 的运动矢量全为零 ⇒ **只对静止画面有效、动态画面等于没效果**
    （用户 2026-09-29 报「dlss5 还是没生成帧」）。选 1 是因为随包就带了
    `iMMERSE\MartysMods_LAUNCHPAD.fx`，它提供 `Deferred::MotionVectorsTex`；
    而默认的 0（texMotionVectors）需要另装 qUINT/DRME 之类的 provider，我们没带。
    """
    want = f"DLSS5_MV_PROVIDER={DLSS5_MV_PROVIDER_LAUNCHPAD}"
    lines = [line.rstrip("\r") for line in text.split("\n")]
    header_seen = False
    for index, line in enumerate(lines):
        if line.strip().lower() == "[general]":
            header_seen = True
            continue
        if header_seen and line.lstrip().startswith("["):
            break
        if header_seen and re.match(r"^\s*PreprocessorDefinitions\s*=", line, re.I):
            value = line.split("=", 1)[1]
            parts = [p.strip() for p in value.split(",") if p.strip()]
            if any(p.upper().startswith("DLSS5_MV_PROVIDER=") for p in parts):
                return text, False
            parts.append(want)
            lines[index] = "PreprocessorDefinitions=" + ",".join(parts)
            return "\n".join(lines), True
    if not header_seen:
        return text, False
    # 段在但没有这一行 → 插到 [GENERAL] 后面
    for index, line in enumerate(lines):
        if line.strip().lower() == "[general]":
            lines.insert(index + 1, "PreprocessorDefinitions=" + want)
            return "\n".join(lines), True
    return text, False


def ensure_chinese_language(text: str) -> tuple[str, bool]:
    r"""把第一人称插件的界面语言设成中文（用户要求「初始化的时候就配置成中文」）。

    **只写 `[endfield-enhancer] Language` 这一处。**依据：用户手动把面板语言切成中文后，
    addon 写回的只有这一个键（实测 `modtest\runtime\dlss5\ReShade.ini` 里只有
    `[endfield-enhancer] Language=1`，`[OVERLAY]` 段连 Language 键都没有）⇒ 中文**不需要**
    动 ReShade 面板语言。因此**不要**顺手改 `[OVERLAY] Language` —— 那会让 ReShade 自己的
    面板也变中文，属于需求外的改动（我一度加过 `zh-CN`，已撤掉）。
    """
    return set_key(text, "endfield-enhancer", "Language", FIRSTPERSON_LANGUAGE_ZH)


def set_nr_uplift(text: str, want: str) -> tuple[str, bool]:
    """把生效那份 `ReShade.ini` 的 `[RenoDX.DLSS5] NeuralUplift` 设成 `want`（`"1"` / `"0"`）。"""
    return set_key(text, NR_SECTION, NR_KEY, want)


def ensure_prevent_unloading(text: str) -> tuple[str, bool]:
    """中文补丁要求 `[INSTALL] PreventUnloading=1`（缺了 ReShade 卸载时会连 addon 一起卸）。"""
    if "PreventUnloading" in text:
        return text, False
    block = "[INSTALL]" + chr(10) + "PreventUnloading=1" + chr(10) + chr(10)
    return (block + text) if text.strip() else block, True


def default_path_for(key: str, dlss5: Path) -> str:
    if key.startswith("EffectSearchPaths"):
        return str(dlss5 / "reshade-shaders" / "Shaders" / "**")
    if key.startswith("TextureSearchPaths"):
        return str(dlss5 / "reshade-shaders" / "Textures" / "**")
    if key.startswith("IntermediateCachePath"):
        return str(dlss5 / "Temp" / "ReShade")
    return str(dlss5 / "ReShadePreset.ini")


def rewrite_paths(text: str, dlss5: Path) -> str:
    """把四个路径键改写到当前 DLSS5 目录（目录被搬动过就要重写）。"""
    return re.sub(
        r"^((?:EffectSearchPaths|TextureSearchPaths|IntermediateCachePath|PresetPath)=).*$",
        lambda m: m.group(1) + default_path_for(m.group(1), dlss5),
        text,
        flags=re.M,
    )


def rebuild(config: Any, current: str) -> str:
    """用模板 + 历史备份里的 enhancer 段重建 `ReShade.ini` 正文。"""
    template = config.dlss5_path / "ReShade.ini.dlss5-template"
    if not template.is_file():
        for directory in _files.source_dirs(config):
            candidate = directory / "ReShade.ini.dlss5-template"
            if candidate.is_file():
                template = candidate
                break
            candidate = directory / "ReShade.ini"
            if candidate.is_file():
                template = candidate
                break
    # **找不到模板也要能重建** —— 用内置底稿兜底。从零环境里模板文件根本不存在，
    # 原来这里直接 `return None`，于是 ReShade.ini 永远生不出 `[GENERAL]` 段 ——
    # 那正是用户 2026-09-29 报的「dlss5 还是没启动」的根因（详见 BUILTIN_RESHADE_INI_BASE）。
    base = BUILTIN_RESHADE_INI_BASE
    if template.is_file():
        try:
            base = template.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            base = BUILTIN_RESHADE_INI_BASE

    section: str | None = None
    # 从历史备份里取 enhancer 段（候选一律由配置推导，不硬编码本机路径）
    candidates = [config.reshade_runtime_path / "ReShade.ini"]
    backups = config.runtime_path / "backups"
    if backups.is_dir():
        try:
            candidates.extend([p / "ReShade.ini" for p in backups.iterdir() if p.is_dir()])
        except OSError:
            pass
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            text = candidate.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        match = re.search(r"^\[endfield-enhancer\][^\r\n]*\r?\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
        if match:
            section = "[endfield-enhancer]\n" + match.group(1).rstrip() + "\n"
            break
    if section is None:
        # 连历史备份里都没有 `[endfield-enhancer]` 段时，至少写一个能用的最小段 ——
        # Language 直接给中文（用户要求"初始化就配成中文"），其余值交给 addon 自己补。
        section = FIRSTPERSON_DEFAULT_SECTION

    dlss5 = config.dlss5_path
    base = base.replace(r".\reshade-shaders\Shaders\**", str(dlss5 / "reshade-shaders" / "Shaders" / "**"))
    base = base.replace(r".\reshade-shaders\Textures\**", str(dlss5 / "reshade-shaders" / "Textures" / "**"))
    base = base.replace(r".\Temp\ReShade", str(dlss5 / "Temp" / "ReShade"))
    base = base.replace(r".\ReShadePreset.ini", str(dlss5 / "ReShadePreset.ini"))
    # [endfield-enhancer] 要放最上面一层（与教程一致）
    # ⚠️ **保留原文件里除"标准段"之外的所有段** —— 只用模板重建会丢掉各个 addon
    # 自己的配置段（`[RENODX-DLSS]` / `[RENODX-DLSS-preset1]` / `[RenoDX.DLSS5]` …），
    # 而那些段正是 DLSS5 能不能工作的关键：2026-09-29 实测，`[RENODX-DLSS]` 被丢之后
    # 面板显示「成功NR帧 0 / 超分 请求ON 活动OFF」，补回来才继续往下走。
    # 标准段（GENERAL/INPUT/OVERLAY/SCREENSHOT/STYLE）继续由模板提供 —— 它们含
    # `EffectSearchPaths` / `PresetPath` 这些必须指向本机绝对路径的键。
    preserved: list[str] = []
    if current:
        standard = {"general", "input", "overlay", "screenshot", "style"}
        for match in re.finditer(r"^\[([^\]]+)\][^\r\n]*\r?\n(.*?)(?=^\[|\Z)", current, re.S | re.M):
            name = match.group(1).strip()
            if name.lower() in standard or name.lower() == ENHANCER_SECTION.strip("[]").lower():
                continue
            body = match.group(2).rstrip()
            preserved.append(f"[{name}]\n" + (body + "\n" if body else ""))

    tail = base.rstrip() + "\n"
    if preserved:
        tail += "\n" + "\n".join(preserved)
    return section + "\n" + tail
