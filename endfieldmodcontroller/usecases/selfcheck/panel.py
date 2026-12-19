# SPDX-License-Identifier: AGPL-3.0-only
r"""游戏内 Mod 面板的两项体检：**按键链路**与**协议语法**。

两者都是"点了没反应"的根因，而且都不会让程序自己报错：

* 按键链路 —— 面板不是发合成输入，而是在游戏进程内让 EFMI 的
  `GetAsyncKeyState` 轮询读到"按下"；EFMI 哪天换了读键方式，所有按钮一起失效；
* 协议语法 —— 3DMigoto 对变量名大小写敏感，写错了那行会被**静默丢弃**，
  而"提交确实执行了"（同段里本来就小写的变量照常自增）会把排查带偏。
"""
from __future__ import annotations

from typing import Any, Callable

from . import ports as _ports
from .report import Report


def check_panel_hotkey_conflicts(ports: _ports.Ports, config: Any, report: Report,
                                 log: Callable[[str], None] | None = None) -> None:
    r"""游戏内 Mod 面板的**按键链路**体检。

    面板 2026-10-02 换了形态（用户：「让面板走 mod 的按键」「不要用开关或滑块，都是一个键」）：
    它不再锁 Mod 热键、也不再发合成输入，而是**在游戏进程内让 EFMI 的
    `GetAsyncKeyState` 轮询读到"按下"**（`reshade_addon/src/vkey_inject.h`）。
    这条链路有一个**能提前查、而且一坏就全坏**的前提，所以放在自检里：

    ① **EFMI 的 `d3d11.dll` 必须导入 `GetAsyncKeyState`** —— 直接读它的 PE 导入表。
       没有这个入口 = 面板所有按钮都会"点了没反应"（真 EFMI 实测有且只有这一个键盘入口）。

    ② **保留的旧判据**：ReShade / 其它 addon 有没有绑 `F13..F24`。
       旧合成协议键（`Ctrl+Alt+Shift+F13..F24`）已经退役、面板不再发送，
       `controller.ini` 里那批 `[KeyMC_*]` 段仍原样保留 —— 判据不删，继续报，
       免得将来谁又用起来时重演 2026-10-01 那次撞车（F6 = DLSS5 的 NR 开关、
       F7 = 第一人称切换，那些 addon 只轮询主键、不看修饰键）。
    """
    staged = config.staging_mods_path / "MC_Controller" / "controller.ini"
    efmi_dll = config.staging_mods_path.parent / "d3d11.dll"

    # ① 面板按键通路（新判据）
    injection: bool | None
    if ports.files.is_file(efmi_dll):
        injection = ports.pe.has_import(efmi_dll, "GetAsyncKeyState")
    else:
        injection = None
    if injection is True:
        note_ok = "面板按键通路 OK（EFMI 的 d3d11.dll 有 GetAsyncKeyState 读键入口）"
    elif injection is False:
        note_ok = ("面板按键通路**断了**：EFMI 的 d3d11.dll 里没有 GetAsyncKeyState 入口 —— "
                   "面板按钮会点了没反应（EFMI 大概换了读键方式，请把这条反馈给我们）")
    elif ports.files.is_file(efmi_dll):
        note_ok = f"面板按键通路：读不了 {efmi_dll.name} 的导入表，无法确认"
    else:
        note_ok = "面板按键通路：还没装 EFMI（面板要靠它在游戏里读键）"

    # ② 旧协议键位的撞车兜底（判据保留）
    ini = config.dlss5_ini_path
    conflicts: list[str] = []
    if ports.files.is_file(ini):
        try:
            text = ports.files.read_text(ini, encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith(";") or line.startswith("[") or "=" not in line:
                continue
            name, _, value = line.partition("=")
            name = name.strip()
            low_name = name.lower()
            if not (low_name.startswith("key") or low_name.endswith("key") or "shortcut" in low_name):
                continue
            first = value.split(",")[0].strip()
            if not first.isdigit():
                continue
            code = int(first)
            if 124 <= code <= 135:                 # VK_F13..VK_F24
                conflicts.append(f"{name}=F{code - 111}")
    legacy: list[str] = []
    if ports.files.is_file(staged):
        try:
            current = ports.files.read_text(staged, encoding="utf-8", errors="replace")
        except OSError:
            current = ""
        if current and "VK_F13" not in current:
            legacy.append(str(staged))

    if conflicts:
        # 备份后清空冲突的 F13..F24 快捷键（仅清命中项，不改其它用户键位）
        conflict_names = {c.split("=", 1)[0] for c in conflicts}
        cleared = 0
        if ports.files.is_file(ini):
            try:
                raw_text = ports.files.read_text(ini, encoding="utf-8", errors="replace")
                new_lines: list[str] = []
                for line in raw_text.splitlines():
                    stripped = line.strip()
                    if "=" in stripped and not stripped.startswith((";", "#", "[")):
                        k, _sep, v = stripped.partition("=")
                        first_tok = v.split(",", 1)[0].strip()
                        if k.strip() in conflict_names and first_tok.isdigit() and 124 <= int(first_tok) <= 135:
                            new_lines.append(f"{k.strip()}=")
                            cleared += 1
                            continue
                    new_lines.append(line)
                if cleared:
                    bak = ini.with_name(ini.name + ".bak-before-panel-key")
                    idx = 2
                    while ports.files.is_file(bak):
                        bak = ini.with_name(f"{ini.name}.bak-before-panel-key-{idx}")
                        idx += 1
                    ports.files.copy(ini, bak)
                    ports.files.write_text(ini, "\n".join(new_lines) + "\n", encoding="utf-8")
            except OSError:
                cleared = 0
        if cleared:
            report.add(
                "panel:hotkey_conflicts", True,
                f"{note_ok}；已备份并清空占用了面板保留键位 F13..F24 的 {cleared} 项快捷键：" + "、".join(conflicts),
                fixed=True,
            )
            report.action(f"清空 {cleared} 项与面板保留键位 F13..F24 冲突的快捷键")
            return
        report.add(
            "panel:hotkey_conflicts", False,
            f"{note_ok}；另外，这些快捷键占用了旧协议键位 F13..F24：" + "、".join(conflicts)
            + " —— 协议键已退役（面板不再发它们），但 `controller.ini` 里的 `[KeyMC_*]` 段还在，"
              "将来谁再启用就会互相触发。要彻底干净就把这几项改到别的键"
              "（在 `runtime\\dlss5\\ReShade.ini` 的 `[INPUT]` / 各 addon 段里）。",
            manual=True,
        )
        return
    if legacy:
        report.add(
            "panel:hotkey_conflicts", True,
            f"{note_ok}；控制器的合成键位还是旧版（`F1..F12`）—— 下次「一键启动」会自动重写成 `F13..F24`。",
        )
        return
    if injection is False:
        report.add("panel:hotkey_conflicts", False, note_ok, manual=True)
        return
    report.add("panel:hotkey_conflicts", True, note_ok)


def check_panel_protocol_lint(ports: _ports.Ports, config: Any, report: Report,
                              log: Callable[[str], None] | None = None) -> None:
    r"""面板协议的**语法**体检：读生成 controller.ini 时一起产出的 `controller.lint.txt`。

    2026-10-02 那一版踩的坑：跨命名空间引用写成了大写（`$\\mods\\MC_...\\0.ini\\coat`），
    3DMigoto 按小写登记变量名 ⇒ 那行赋值被**静默丢弃**。诡异之处在于"提交确实执行了"
    （同段里本就小写的 `$mc_action_seen` 正常自增），光看这个会误判成链路通了 ——
    所以生成时就用 3DMigoto 的源码规则体检一遍，并在这里报出来。
    """
    lint_file = config.staging_mods_path / "MC_Controller" / "controller.lint.txt"
    if not ports.files.is_file(lint_file):
        report.add("panel:protocol_lint", True,
                   "还没有 controller.lint.txt（先跑一次「一键启动」/「热重载」）")
        return
    try:
        text = ports.files.read_text(lint_file, encoding="utf-8", errors="replace").strip()
    except OSError as exc:
        report.add("panel:protocol_lint", False, f"读不到 controller.lint.txt（{exc}）", manual=True)
        return
    if not text or text.startswith("OK"):
        report.add("panel:protocol_lint", True, "面板协议体检通过（没有会被 3DMigoto 静默跳过的行）")
        return
    lines = [line for line in text.splitlines() if line.strip()]
    report.add(
        "panel:protocol_lint", False,
        f"面板协议有 {len(lines)} 处会被 3DMigoto **静默跳过**的行（面板点了会没反应）："
        + "；".join(lines[:3])
        + f"（完整清单见 {lint_file}）",
        manual=True,
    )


def check_hotkey_panel(ports: _ports.Ports, config: Any, report: Report,
                       log: Callable[[str], None] | None = None) -> None:
    r"""「整合 Mod 快捷键」打开时，统一面板必须真的躺在 ReShade 会读的目录里。

    用户 2026-10-01 的需求原话：「**开了要锁 mod 快捷键，注入 reshade**」—— 这两件事
    必须绑在一起。所以这里不只检查，还**自动补齐**（能自动做的就别让用户手动）；
    而面板根本用不了时（没开 ReShade 注入 / 底座缺失 / addon 文件丢了），启动链路
    会拒绝锁键，这里如实报出来，而不是假装一切正常。
    """
    backend = str(getattr(config, "panel_backend", "overlay") or "overlay").strip().lower()
    if backend == "off":
        report.add("hotkey_panel", True, "统一面板已关闭（panel_backend=off）")
        return
    if backend == "overlay":
        # 外部覆盖层：面板资产是前端产物，热键在窗口就绪后才注册 —— 启动自检只判静态资产，
        # 注册结果由 app.py 写进运行日志（失败会退到备用组合，仍失败则只能从主窗口打开）。
        if not bool(getattr(config, "panel_enabled", True)):
            # 2026-11-29：面板现在是"两版都能开关的一等功能"，关掉属于用户选择，不是故障。
            # 但此时锁键**不会**生效（替代入口不存在），如实说明，别让人以为键被锁了。
            report.add(
                "hotkey_panel",
                True,
                "统一面板已关闭（启动页「统一面板」开关关着）—— 此时不会锁 Mod 快捷键",
            )
            return
        html = ports.components.overlay_html_path()
        if ports.files.is_file(html):
            report.add("hotkey_panel", True, "统一面板（外部覆盖层）已就绪，游戏内按热键呼出")
        else:
            report.add(
                "hotkey_panel",
                False,
                f"统一面板没构建：缺 {html} → 重新构建前端产物（index 与 overlay 两次构建）",
                manual=True,
            )
        return

    status = ports.components.panel_status(config)
    if not getattr(config, "hotkey_takeover", False):
        if status["addon_present"]:
            report.add("hotkey_panel", True, "统一面板已就位（「整合 Mod 快捷键」未开启，Mod 自带按键照常生效）")
        else:
            report.add("hotkey_panel", True, "「整合 Mod 快捷键」未开启：不注入面板，Mod 自带按键直接生效")
        return

    if not status["possible"]:
        report.add(
            "hotkey_panel",
            False,
            f"「整合 Mod 快捷键」开着但面板用不了（{status['reason']}）→ 已保持 Mod 热键不被锁死",
            manual=True,
        )
        return

    result = ports.components.deploy_panel(config, config.controller_dir, log=log)
    for warning in result.get("warnings", []):
        report.add("hotkey_panel", False, f"面板部署: {warning}", manual=True)
    refreshed = ports.components.panel_status(config)
    if refreshed["ready"]:
        report.add(
            "hotkey_panel",
            True,
            "统一面板已注入 ReShade（游戏内按 Home 打开；Mod 自带按键已交给控制器接管）",
            fixed=True,
        )
    else:
        report.add("hotkey_panel", False, "统一面板缺失：面板或动作清单没写进 ReShade 目录", manual=True)
