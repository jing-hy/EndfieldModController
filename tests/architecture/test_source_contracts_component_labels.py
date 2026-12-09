# SPDX-License-Identifier: AGPL-3.0-only
"""开关日志的文案必须**逐组件写全**（2026-10-07）。

**为什么值得钉住**：原写法是
    f"{'DLSS5' if component == 'dlss5' else '第一人称'} 插件{'启用' if enabled else '停用'}"
⇒ **新加的组件被打印成「第一人称」**（三元表达式只认 dlss5 一种）。

代价是实测过的：现场日志那一段的真实语义是
    09:58:34  DLSS5 插件启用（移动 0）
    09:58:34  DLSS5 插件停用（移动 3）      ← 开 DLSS4 ⇒ 互斥关 DLSS5
    09:58:34  第一人称 插件停用（移动 1）    ← 这条其实是 **DLSS4 被启用**
    09:58:34  DLSS5 插件启用（移动 3）      ← 又开 DLSS5 ⇒ 互斥关 DLSS4
按字面读会得出"第一人称被停用"，**把判断带偏**（我自己就在这上面绕了一圈）。
⇒ 日志是排查的第一手材料，**名字错了等于判据被污染**。

2026-12-09（卡 #23）：组件名表与那行日志文案已下沉到用例层
（usecases/session/components.py 的 COMPONENT_LABELS / addon_message），
判据不变，断言点跟着搬到新位置 —— 同时仍要求接口层不许写回三元表达式。
"""
from __future__ import annotations

import inspect
import re
from pathlib import Path

from endfieldmodcontroller import api as api_module
from endfieldmodcontroller.usecases.session import components as uc_components

ROOT = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"


def _sources() -> str:
    """接口层（api/mixins）+ 会话用例层：这三元表达式在哪儿都不许有。"""
    parts = []
    for directory in (ROOT / "api" / "mixins", ROOT / "usecases" / "session"):
        parts += [p.read_text(encoding="utf-8") for p in sorted(directory.glob("*.py"))]
    return "\n".join(parts)


SOURCE = _sources()


def _code_lines(text: str) -> list[str]:
    """只保留代码行（去掉整行注释），避免"注释里引用旧写法"把判据弄红。"""
    out = []
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        out.append(line)
    return out


def test_no_hardcoded_else_branch_in_code():
    """★ 代码里不许再有"否则就是第一人称"的三元表达式（注释里引用旧写法不算）。"""
    code = "\n".join(_code_lines(SOURCE))
    assert "'DLSS5' if component == 'dlss5' else '第一人称'" not in code, \
        "那个把非 dlss5 组件一律写成「第一人称」的三元表达式又回到代码里了"


def test_label_table_covers_every_component():
    """★★ 必须有一张把每个组件名分开的表（日志里分不清谁是谁 = 用自己的日志把自己带偏）。"""
    labels = uc_components.COMPONENT_LABELS
    assert set(labels) >= {"dlss5", "firstperson"}, f"表里缺组件：{labels}"
    values = list(labels.values())
    assert len(set(values)) == len(values), f"名字有重复，日志里仍分不清：{labels}"
    for key, label in labels.items():
        assert label.strip(), f"{key} 的名字是空的"
    # 每个组件的配置键也要分开登记（白名单从表派生，避免再写死漏改 mfg）
    assert set(uc_components.ADDON_CONFIG_KEYS) >= set(labels), (
        "ADDON_CONFIG_KEYS 没覆盖 COMPONENT_LABELS 的全部组件：" + str(uc_components.ADDON_CONFIG_KEYS))


def test_toggle_log_uses_the_label_table():
    """开关日志那一行必须走**映射表**，而不是又写回三元表达式。"""
    message = inspect.getsource(uc_components.addon_message)
    assert "addon_label(" in message, "开关日志没用组件名映射"
    label_fn = inspect.getsource(uc_components.addon_label)
    assert "COMPONENT_LABELS" in label_fn, "组件名不是从表里取的"
    # 接口层那一行只许调 addon_message，不许自己拼组件名
    src = inspect.getsource(api_module.EndfieldModControllerApi.set_component_addon)
    assert "addon_message(" in src, "接口层没走 addon_message（组件名会再次写死）"
    assert "DLSS4 多帧生成" not in src and "DLSS5 神经渲染" not in src, (
        "接口层又写死组件名了（该由用例层的表给）")
