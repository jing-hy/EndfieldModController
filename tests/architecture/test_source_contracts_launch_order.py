# SPDX-License-Identifier: AGPL-3.0-only
r"""一键启动里"先做 A 再做 B"的顺序契约（从 tests/reshade-dlss/test_jiggle_efmi.py 拆出来）。

为什么住在 architecture/：它是**源码顺序契约** —— 要保证的是"Jiggle 进库"这一步排在
`stage_and_prepare` 之前（否则用户还是会看到"必须手动移进 Mods"）。真跑一遍 launch 会起
进程、注入游戏，单测里做不到；用 AST 看调用顺序是这里唯一可靠的判据。

⚠️ 守护对象是**真正写顺序的那一份实现**（`usecases/bootstrap.launch`）：
`launcher.launch` 已经缩成组合根（只注入端口并转调），扫它等于什么都没钉住。
"""
from __future__ import annotations

import ast
import inspect

from endfieldmodcontroller.usecases import bootstrap as bootstrap_uc


def _call_order(func) -> list[str]:
    """按出现顺序列出函数体里调用的名字（含属性调用的最后一段）。"""
    tree = ast.parse(inspect.getsource(func))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Name):
                names.append((node.lineno, target.id))
            elif isinstance(target, ast.Attribute):
                names.append((node.lineno, target.attr))
    return [name for _line, name in sorted(names)]


def test_jiggle_enters_the_library_before_staging():
    """Jiggle 必须在建 staging 之前进库（否则启动后又提示"手动移进 Mods"）。"""
    order = _call_order(bootstrap_uc.launch)
    assert "ensure_jiggle_in_library" in order, "一键启动不再保证 Jiggle 进库"
    assert "stage_and_prepare" in order, "一键启动不再建 staging"
    assert order.index("ensure_jiggle_in_library") < order.index("stage_and_prepare"), (
        "Jiggle 必须在 stage 之前进库，当前顺序：" + " → ".join(order))
