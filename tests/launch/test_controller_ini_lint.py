# SPDX-License-Identifier: AGPL-3.0-only
"""生成的 `controller.ini` 必须通过 3DMigoto 语义体检（零"静默失败行"）。

**为什么要有这条测试**（2026-10-01 真实事故，整轮排查的根因）：
我为了诊断往 `controller.ini` 里加探针，后来又削掉一部分 —— **删了变量的声明、却漏删了赋值行**。
按 3DMigoto 源码（`CommandListOperand::parse`），左值变量的解析顺序是
「浮点 → ini param → **变量**」，**查不到变量 ⇒ 整行被当成非法命令**；而这类非法行
**足够让整个 `[CommandList]` / `[Present]` 段落的解析出问题** ⇒
`Commit` 段不再执行（`mc_last_wire` 不更新）、`[Present]` 读到的 `$controller_action` 恒为 0、
所有绑在 `run = CommandListMC_*` 上的按键全部失效 —— **而 ini 表面看完全正常**。

`py_compile`、常规单测、人工 review 都抓不到这种"ini 语法对、但 3DMigoto 不认"的问题，
所以这里把它做成**生成即体检**的硬卡点。
"""
from __future__ import annotations
import pytest

import tempfile
from pathlib import Path

from endfieldmodcontroller import ini_lint

MOD_INI = """[Constants]
global persist $cape = 0

[TextureOverrideDemo]
hash = deadbeef

[KeySwap_0]
key = vk_right
type = cycle
$cape = 0,1,
"""


class _Env_ControllerIniLintTests:
    def __init__(self) -> None:
        self._cleanups = []
        pass

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        pass


@pytest.fixture()
def env_controller_ini_lint():
    env = _Env_ControllerIniLintTests()
    yield env
    env._teardown()


def test_generated_ini_has_no_silently_dropped_lines(env_controller_ini_lint) -> None:
    from endfieldmodcontroller import core as mc_core

    with tempfile.TemporaryDirectory(prefix="mc-ini-lint-") as tmp:
        root = Path(tmp)
        mod_dir = root / "DemoMod"
        mod_dir.mkdir(parents=True)
        (mod_dir / "mod.ini").write_text(MOD_INI, encoding="utf-8")
        controller = root / "MC_Controller"

        staged = mc_core._make_mod_info(mod_dir, mod_dir, "演示", "character", {}, root)
        mc_core.generate_controller_mod([staged], controller)

        ini = controller / "controller.ini"
        assert (ini.is_file())
        found = ini_lint.lint_file(ini)
        assert (found == []), ("生成的 controller.ini 里有会被 3DMigoto 静默丢弃 / 破坏段落的行：\n  "
                        + "\n  ".join(found))


def test_linter_actually_catches_the_regression(env_controller_ini_lint) -> None:
    """反向验证：体检器必须能抓住"赋值给未声明变量"（否则它是摆设）。"""
    bad = """[Constants]
global persist $known = 0

[CommandListMC_Commit]
$undefined_var = $known
"""
    found = ini_lint.lint_text(bad)
    assert (any("undefined_var" in item for item in found)), found


def test_linter_allows_expressions_and_namespaced_targets(env_controller_ini_lint) -> None:
    """不许误报：右值表达式、跨命名空间左值都是合法的（初版误报了 25 处）。

        大小写**按原样**（`SomeMod` 不是笔误）—— ini 层变量名大小写敏感，3DMigoto 的
        `d3dx_user.ini` 里那些小写只是**持久化层**的写法，不能反推成"引用要写小写"。
        """
    ok = """[Constants]
global persist $mc_input = 0
global persist $mc_last_wire = 0

[CommandListMC_Digit0]
$mc_input = $mc_input * 10

[CommandListMC_Commit]
$mc_last_wire = $mc_input

[Present]
$\\mods\\SomeMod\\0.ini\\coat = 0
"""
    assert (ini_lint.lint_text(ok) == [])
