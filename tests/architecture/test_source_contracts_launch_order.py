# SPDX-License-Identifier: AGPL-3.0-only
r"""一键启动里"先做 A 再做 B"的顺序契约（从 tests/reshade-dlss/test_jiggle_efmi.py 拆出来）。

为什么住在 architecture/：它是**源码顺序契约** —— 要保证的是"触摸 Mod 识别进库"这一步排在
`stage_and_prepare` 之前（否则用户还是会看到"必须手动移进 Mods"）。真跑一遍 launch 会起
进程、注入游戏，单测里做不到；用 AST 看调用顺序是这里唯一可靠的判据。

⚠️ 守护对象是**真正写顺序的那一份实现**（`usecases/bootstrap.launch`）：
`launcher.launch` 已经缩成组合根（只注入端口并转调），扫它等于什么都没钉住。
"""
from __future__ import annotations

import ast
import inspect
import re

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


def test_touch_mod_enters_the_library_before_staging():
    """触摸 Mod（EndfieldJiggle）必须在建 staging 之前被识别进库（否则启动后又提示"手动移进 Mods"）。"""
    order = _call_order(bootstrap_uc.launch)
    assert "ensure_touch_mod_in_library" in order, "一键启动不再保证触摸 Mod 被识别进库"
    assert "stage_and_prepare" in order, "一键启动不再建 staging"
    assert order.index("ensure_touch_mod_in_library") < order.index("stage_and_prepare"), (
        "触摸 Mod 必须在 stage 之前进库，当前顺序：" + " → ".join(order))


def test_secondary_motion_injection_starts_after_xxmi_spawn():
    """乳摇（sbm.dll）由控制器直接注入（2026-12-12 卡 #37）：必须在**拉起 XXMI 之后**才开始
    后台等待游戏进程与 IL2CPP —— 早于 spawn 就等于在等一个还没起来的进程。

    它必须与 `start_process_monitor` 同一处（不新增第三个启动点），且**在 spawn 之后**。
    """
    source = inspect.getsource(bootstrap_uc.launch)
    assert "start_secondary_motion_injection" in source, "一键启动不再启动乳摇注入"
    spawn_at = source.index("ports.processes.spawn(")
    assert source.count("start_secondary_motion_injection") == 2, (
        "乳摇注入必须在两处启动：拉起 XXMI 之后 + XXMI 已在运行直接 return 之前")
    # 拉起 XXMI **之后**（spawn 调用之后）必须有一次启动 —— 早于它就是在等还没起来的进程
    after_spawn = source[spawn_at:].count("start_secondary_motion_injection")
    assert after_spawn >= 1, "乳摇注入必须在拉起 XXMI 之后启动"
    # 而且必须**紧跟在 `start_process_monitor` 之后**（同一处，不新增第三个启动点）；
    # 两者之间允许注释与空行，但不许夹着别的调用。
    pairs = re.findall(
        r"start_process_monitor\(config, game_dir, 1800\.0\)\n"
        r"(?:\s*(?:#[^\n]*)?\n)*"
        r"\s*ports\.observe\.start_secondary_motion_injection\(", source)
    assert len(pairs) == 2, (
        "乳摇注入没紧跟 start_process_monitor（两处都要），实际匹配 %d 处" % len(pairs))
