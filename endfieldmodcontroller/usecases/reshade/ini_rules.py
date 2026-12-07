# SPDX-License-Identifier: AGPL-3.0-only
"""INI 文本规则（**纯函数**：给一段文本，说它是什么 / 改完长什么样）。

ReShade 相关的两处 `ini` 都在这里：

* `ReShade.ini` 的 `[STYLE] Font=`（面板中文别变方块）与
  `[endfield-enhancer] CameraFirstPerson`（第一人称开没开）；
* 全局 `%ProgramData%\\ReShade\\ReShadeApps.ini` 的 `Apps=` 行（哪些游戏走全局注入）。

纯函数才放这里：读写盘、备份、选字体文件都是"怎么动手"，在上层。
"""
from __future__ import annotations

import re

_FONT_RE = re.compile(r"^(\s*)Font\s*=\s*(.*)$", re.IGNORECASE)


def parse_apps(text: str) -> list[str]:
    """把 `Apps=a;b,c` 解析成路径列表（逗号也当分隔符 —— 两种写法都出现过）。"""
    apps: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.lower().startswith("apps="):
            continue
        value = stripped[5:].strip()
        if not value:
            continue
        for part in value.replace(",", ";").split(";"):
            part = part.strip()
            if part:
                apps.append(part)
    return apps


def render_apps(apps: list[str]) -> str:
    """把路径列表写回成一行 `Apps=...`（`\\r\\n` 结尾，与 ReShade 自己的写法一致）。

    ⚠️ 空列表**不能**写成 `Apps=` —— 某些全局安装把它当"所有应用都注入"，
    所以调用方会给一个绝不匹配的占位路径（原实现就是这么兜底的）。
    """
    return "Apps=" + ";".join(apps) + chr(13) + chr(10)


def set_style_font(text: str, font: str) -> tuple[str, bool, str]:
    """把 `[STYLE] Font=` 指向 `font`。

    返回 `(新文本, 是否改动, 不改的原因)`：

    * 用户**已经设过**字体（非空）⇒ 原样返回 + 不说改动（"尊重用户的选择"）；
    * 空值 ⇒ 就地替换；
    * 整段没有 `[STYLE]` ⇒ 追加一段。

    初值与拆包前逐字一致：`[STYLE]` 段没写 `Font` 时，在**该段最后一行之后**插入。
    """
    section = ""
    out: list[str] = []
    insert_at: int | None = None
    changed = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if section == "style" and insert_at is None:
                insert_at = len(out)
            section = stripped[1:-1].strip().lower()
            out.append(line)
            continue
        if section == "style":
            match = _FONT_RE.match(line)
            if match and match.group(2).strip():
                return text, False, "ReShade 已配置自定义字体，未改动"
            if match:
                out.append(f"{match.group(1)}Font={font}")
                changed = True
                continue
        out.append(line)
    if not changed:
        if insert_at is None:
            out.extend(["", "[STYLE]", f"Font={font}"])
        else:
            out.insert(insert_at, f"Font={font}")
    return "\n".join(out) + "\n", True, ""


def camera_firstperson(text: str) -> bool:
    """`[endfield-enhancer] CameraFirstPerson=1` 吗（读不到/没这一项 = 不用第一人称）。"""
    in_section = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_section = stripped.lower() == "[endfield-enhancer]"
            continue
        if not in_section or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        if key.strip().lower() == "camerafirstperson":
            return value.strip().strip('"').strip() == "1"
    return False


def strip_disable_suffix(name: str, suffix: str) -> str:
    """从"被停用的文件名"里还原出原始文件名。

    `foo.dll.endfieldmodcontroller.disabled` → `foo.dll`；
    也容忍"唯一名"后缀（`…disabled-1`，见 `fsutil.unique_sibling` 的使用处）。
    """
    index = name.find(suffix)
    if index == -1:
        return name
    return name[:index]
