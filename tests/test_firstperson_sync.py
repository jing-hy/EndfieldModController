# SPDX-License-Identifier: AGPL-3.0-only
r"""第一人称开关：**缺键补默认、有值一律不动**（2026-11-21 反馈者现场）。

现场：生效那份 `runtime\reshade\ReShade.ini` 的 `[endfield-enhancer]` 段里**没有**
`CameraFirstPerson` 这一行（其它项都在），而 `runtime\dlss5\ReShade.log` 里也**没有**
`Camera controls installed.` —— enhancer 把"键缺失"当 0 处理 ⇒ 不装相机 hook ⇒
用户按 F1 也毫无反应，最后反馈成「第一人称不生效，F12 和 Home 键均无响应」
（这两个键本来也不是第一人称的键）。

同时 2026-10-05 用户明确要求「**你不要复写我的第一人称开启状态配置**」⇒
**已有值（0 或 1）一律不动**，只在键根本不存在时补模板默认。
"""
from __future__ import annotations

from pathlib import Path

from endfieldmodcontroller import launcher


def _ini(path: Path, enhancer_lines: list[str] | None) -> Path:
    parts = ["[GENERAL]", "PreprocessorDefinitions=", ""]
    if enhancer_lines is not None:
        parts += ["[endfield-enhancer]", *enhancer_lines, ""]
    parts += ["[STYLE]", "Font="]
    path.write_text("\r\n".join(parts) + "\r\n", encoding="utf-8", newline="")
    return path


def test_missing_camera_first_person_gets_the_default(tmp_path):
    source = _ini(tmp_path / "src.ini",
                  ["CameraFirstPerson=1", "CameraEFMICompatibility=1", "ShortcutFirstPerson=112"])
    target = _ini(tmp_path / "dst.ini", ["CameraEFMICompatibility=1"])

    changed = launcher._sync_enhancer_section(source, target)

    text = target.read_text(encoding="utf-8")
    assert "CameraFirstPerson=1" in text, "键缺失 ⇒ 补模板默认，否则永远不装相机 hook"
    assert changed >= 1


def test_existing_camera_first_person_is_never_overwritten(tmp_path):
    source = _ini(tmp_path / "src.ini", ["CameraFirstPerson=1", "CameraEFMICompatibility=1"])
    for value in ("0", "1"):
        target = _ini(tmp_path / f"dst{value}.ini", [f"CameraFirstPerson={value}"])
        launcher._sync_enhancer_section(source, target)
        assert f"CameraFirstPerson={value}" in target.read_text(encoding="utf-8"), \
            "用户按 F1 关掉（0）也是用户的选择，不许被一键启动改回去"
