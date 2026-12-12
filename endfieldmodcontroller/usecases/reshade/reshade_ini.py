# SPDX-License-Identifier: AGPL-3.0-only
"""ReShade 生效 ini 的两件事：面板字体、第一人称开关。

两处都读**游戏真正加载的那份** `ReShade.ini`（`runtime\\reshade\\ReShade.ini`，
由 `RESHADE_BASE_PATH_OVERRIDE` 决定），不是 `dlss5\\` 里的模板 —— 只改模板的话，
生效那份永远是空的，用户看到的就是"中文全变方块"（2026-10-04 反馈）。

判断与改写规则在 `ini_rules`（纯函数）；这里只负责"读哪一份、什么时候写、写前备份"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...messages import msg

from . import ini_rules as _rules


def firstperson_camera_wanted(ports, config: Any) -> bool:
    r"""用户**要不要用第一人称**（`[endfield-enhancer] CameraFirstPerson=1`）。

    为什么要它（2026-10-06 实测）：enhancer 的**相机 hook** 与 NR 抢同一个位置 ——
    NR 先激活（`NeuralUplift=1`）⇒ hook 装不上（`error 8`）⇒ **第一人称与相机控制都不能用**。
    所以"要不要把 NR 压到 hook 之后"取决于**这台机器用不用第一人称**。

    读不到时返回 False（= 按"不用第一人称"处理，保持启动就开，不让 NR 白等）。
    """
    path = Path(getattr(config, "reshade_runtime_path", "") or "") / "ReShade.ini"
    try:
        text = ports.files.read_text(path, encoding="utf-8", errors="replace")
    except OSError:
        return False
    return _rules.camera_firstperson(text)


def ensure_panel_font(ports, config: Any, *, log: Callable[[str], None] | None = None,
                      ini: Path | None = None) -> dict[str, Any]:
    r"""让 ReShade 用一个**带中文字形**的字体，否则面板里的中文全是方块。

    ReShade 默认字体是内置的 `ProggyClean`（纯 ASCII）。ReShade 6.8 用的 ImGui 1.92 是
    **动态字体**：字体文件里有字就能画出来，不需要预先声明字形范围 —— 所以只要把
    `ReShade.ini` 的 `[STYLE] Font=` 指向系统里的中文字体（`C:\\Windows\\Fonts\\msyh.ttc`），
    面板的中文含义就能正常显示（写前备份，且**只在原来为空时**才写，绝不覆盖用户的选择）。

    `ini`（2026-10-04 加）：要改哪一份。默认 `dlss5\\ReShade.ini`，但**游戏真正读的是
    `runtime\\reshade\\ReShade.ini`**（`RESHADE_BASE_PATH_OVERRIDE`）—— 只改前者的话，
    生效那份的 `[STYLE] Font=` 永远是空的，用户看到的就是「中文没了（方块）」。
    launcher 的 `sync_effective_reshade_ini()` 会把生效那份传进来。
    """
    # Lite 不写任何 ReShade 文件（ReShade.ini 也算）—— 改字体等于写它，直接不碰。
    if ports.environment.is_lite():
        return {"changed": False, "reason": msg("common.lite_no_reshade")}
    if not getattr(config, "reshade_panel_font", True):
        return {"changed": False, "reason": msg("reshade.font_switch_off")}
    ini_path = Path(ini) if ini is not None else config.dlss5_ini_path
    if not ports.files.is_file(ini_path):
        return {"changed": False, "reason": msg("reshade.ini_missing", path=ini_path)}

    font_dir = ports.environment.system_font_dir()
    chosen: Path | None = None
    for name in ports.environment.font_names():
        candidate = font_dir / name
        if ports.files.is_file(candidate):
            chosen = candidate
            break
    if chosen is None:
        return {"changed": False, "reason": msg("reshade.no_cjk_font")}

    try:
        text = ports.files.read_text(ini_path, encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        return {"changed": False, "reason": msg("reshade.ini_read_failed", error=exc)}

    new_text, changed, reason = _rules.set_style_font(text, str(chosen))
    if not changed:
        return {"changed": False, "reason": reason}

    try:
        backup = ini_path.with_name(ini_path.name + ".bak-before-panel-font")
        if not ports.files.exists(backup):
            ports.files.copy(ini_path, backup)
        ports.files.write_text(ini_path, new_text, encoding="utf-8", newline="\r\n")
        if log is not None:
            log(f"统一面板字体: ReShade 字体已指向 {chosen.name}（备份 {backup.name}）")
    except OSError as exc:
        return {"changed": False, "reason": msg("reshade.ini_write_failed", error=exc)}
    return {"changed": True, "font": str(chosen), "reason": ""}
