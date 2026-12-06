# SPDX-License-Identifier: AGPL-3.0-only
"""依赖的「按需激活 + 去重 + 内外优先级」（用户 2026-10-02 要求）。

用户原话：「加个去重，在设置里加个**内部 RabbitFX 优先，默认开**，开的话如果还有外部
RabbitFX 就把**外部的屏蔽掉**，没开就把**内部屏蔽掉、就算外部优先**，如果**外部有多个，
按最后安装的优先**。」

同时钉住 2026-10-02 修掉的那个断点：**决定"要不要下载依赖"和"要不要激活依赖"必须用
同一套判据** —— 以前激活侧只读 sidecar 的 `requires`（库里几乎没人写），而下载侧会扫 ini
文本，于是依赖"下得来、进不去"。
"""
from __future__ import annotations
import pytest

import tempfile
import time
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import activation, core

# 模拟"佩丽卡 OL 装"：**没有 sidecar**，只在 ini 文本里引用 RabbitFX
SKIN_INI = (
    "namespace = Demo\n"
    "[TextureOverrideSkin]\n"
    "hash = 12345678\n"
    "Resource\\RabbitFX\\FXMap = ref Resource-mask\n"
    "run = CommandList\\RabbitFX\\SetTextures\n"
)
DEP_INI = "namespace = RabbitFX\n[Constants]\nglobal persist $censor = 0\n"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class _Env_DependencyActivationTests:
    def __init__(self) -> None:
        self._cleanups = []
        self.tmp = tempfile.TemporaryDirectory(prefix="mc-depact-")
        self.root = Path(self.tmp.name)
        self.lib = self.root / "library"

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self.tmp.cleanup()

    def _skin(self) -> Path:
        target = self.lib / "佩丽卡" / "佩丽卡-OL装"
        _write(target / "0.ini", SKIN_INI)
        return target

    def _internal_rabbitfx(self, name: str = "RabbitFX") -> Path:
        target = self.lib / "_deps" / name
        _write(target / "RabbitFX.ini", DEP_INI)
        return target

    def _external_rabbitfx(self, folder: str, inner: str = "RabbitFX -ENDMI-") -> Path:
        """外部依赖 = 用户手动导入库的（名字常带前缀、里层还套一层）。"""
        target = self.lib / folder / inner
        _write(target / "RabbitFX.ini", DEP_INI)
        return target

    def _resolve(self, prefer_internal: bool = True):
        mods = core.scan_library(self.lib, self.lib)
        # ⚠️ 这里显式**关掉**"跳过已知有害依赖"：本文件测的是去重/内外优先级/引用判据，
        # 那些逻辑与 `KNOWN_BAD_DEPENDENCIES` 无关，而 fixture 的名字里都带 rabbitfx ——
        # 默认开启的那道闸会把它们全挡住。闸本身的测试见文件末尾两条。
        return activation.resolve_active_set(
            mods,
            [m.id for m in mods],
            prefer_internal_dependencies=prefer_internal,
            skip_known_bad_dependencies=False,
        )


@pytest.fixture()
def env_dependency_activation():
    env = _Env_DependencyActivationTests()
    yield env
    env._teardown()


def test_ini_reference_activates_internal_dependency(env_dependency_activation) -> None:
    """核心修复：ini 里引用了 RabbitFX（sidecar 里没写）也必须把它激活。"""
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    active, report = env_dependency_activation._resolve()
    assert ("RabbitFX" in [m.name for m in active]), report.to_dict()
    assert (list(report.dependency_choices) == ["rabbitfx"])
    assert (report.missing_dependencies == [])


def test_comment_mention_is_not_a_dependency_reference(env_dependency_activation) -> None:
    """**只在注释里提到依赖 ≠ 依赖它**（2026-10-02 现场定案）。

        庄方宜旗袍的 ini 里有一句注释「Draw-local isolation from optional RabbitFX
        bindings」—— 它其实是在声明"**本 Mod 不依赖** RabbitFX"，而早期判据扫的是 ini
        **全文** ⇒ 误把 RabbitFX 激活进 staging ⇒ 游戏启动几十秒后崩在着色器编译器。
        用户移走 RabbitFX 之后：「**现在可以进入了，确认生效**」。
        """
    target = env_dependency_activation.lib / "庄方宜" / "旗袍"
    _write(
        target / "mod.ini",
        "namespace = demo\n"
            "[TextureOverrideBody]\n"
            "hash = 12345678\n"
            "; Draw-local isolation from optional RabbitFX bindings.\n",
    )
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX v24_3d366")
    active, report = env_dependency_activation._resolve()
    assert ("RabbitFX -ENDMI-" not in [m.name for m in active]), "注释里提到 RabbitFX 不该被当成依赖引用"
    assert (list(report.dependency_choices) == [])


def test_known_bad_dependency_is_activated_by_default(env_dependency_activation) -> None:
    """**默认不再屏蔽** RabbitFX（2026-10-02 用户要求：「**你把 RabbitFX 加回去，然后让我测试**」）。

        为什么反转：当初给它定罪的判据是"一进 staging，游戏启动几十秒后必崩在 `nvgpucomp64`"
        —— 而那个现场是**我们自己的 bug** 造的（`sanitize_ini_control_flow` 把
        `[ShaderRegex*.Pattern.Replace]` 里要塞进 shader 的汇编 `endif` 当 ini 控制流删掉，
        实测 `RabbitFX.ini` 删了 62 行；0.9.2 已修，回测 350 文件逐字节一致）。
        判据仍留在 `core.KNOWN_BAD_DEPENDENCIES` 里，只是不再自动屏蔽。
        """
    env_dependency_activation._skin()                                   # 佩丽卡：正文里真的引用 RabbitFX
    env_dependency_activation._internal_rabbitfx()                      # 内部一份
    mods = core.scan_library(env_dependency_activation.lib, env_dependency_activation.lib)
    chosen, blocked = activation.plan_dependencies(mods, ["rabbitfx"])   # 用默认值
    assert ("rabbitfx" in chosen), "默认就不再屏蔽，应当照常按需激活"
    assert (blocked == [])


def test_known_bad_dependency_is_skipped_when_gate_explicitly_on(env_dependency_activation) -> None:
    """闸门**显式打开**时仍按老规矩跳过 —— 机制没丢，随时能复活。

        ⚠️ `core.KNOWN_BAD_DEPENDENCIES` 现在是**空的**：RabbitFX 已于 2026-10-02 由用户实测洗清、
        条目被移除（原话「**是带着 RabbitFX 的，进去渲染啥的都没啥问题**」）。所以这里自己往表里
        塞一条，测的是"**那道闸门的机制本身还活着**"，而不是"RabbitFX 还被禁着"。
        """
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX v24_3d366")
    mods = core.scan_library(env_dependency_activation.lib, env_dependency_activation.lib)
    with mock.patch.dict(core.KNOWN_BAD_DEPENDENCIES, {"rabbitfx": "测试用（演示闸门仍然可用）"}):
        chosen, blocked = activation.plan_dependencies(mods, ["rabbitfx"], skip_known_bad=True)
    assert (chosen == {}), "闸门开着时一份都不该选中"
    names = [item["name"] for item in blocked]
    reasons = " ".join(item["reason"] for item in blocked)
    assert (any("RabbitFX" in n for n in names)), f"该把两份都记进 blocked: {names}"
    assert ("已知会导致游戏崩溃" in reasons)      # 日志里能说清"为什么少了依赖"
    # 判据仍然"发现"了它（只是被闸门挡了）
    assert ("RabbitFX" in core.collect_required_dependency_names(mods))


def test_known_bad_can_be_opted_out(env_dependency_activation) -> None:
    """显式关掉那道闸后，行为回到普通的"按需激活 + 去重"（便于将来放开）。"""
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    mods = core.scan_library(env_dependency_activation.lib, env_dependency_activation.lib)
    chosen, blocked = activation.plan_dependencies(
        mods, ["rabbitfx"], prefer_internal=True, skip_known_bad=False
    )
    assert ("rabbitfx" in chosen), "关掉闸以后应当照旧激活"
    assert (blocked == [])


def test_manual_imported_dependency_is_found_by_name_containment(env_dependency_activation) -> None:
    """用户手动导入的（`（重要前置）RabbitFX …` / 里层 `RabbitFX -ENDMI-`）也要能命中。"""
    env_dependency_activation._skin()
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX v24_3d366")
    active, report = env_dependency_activation._resolve()
    assert ("RabbitFX -ENDMI-" in [m.name for m in active]), report.to_dict()


def test_internal_wins_by_default_and_external_is_blocked(env_dependency_activation) -> None:
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX v24_3d366")
    active, report = env_dependency_activation._resolve(prefer_internal=True)
    names = [m.name for m in active]
    assert ("RabbitFX" in names)
    assert ("RabbitFX -ENDMI-" not in names), "开了内部优先，外部不该进 staging"
    assert (report.blocked_dependencies), report.to_dict()
    assert ("屏蔽外部" in report.blocked_dependencies[0]["reason"])


def test_external_wins_when_switch_is_off(env_dependency_activation) -> None:
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX v24_3d366")
    active, report = env_dependency_activation._resolve(prefer_internal=False)
    names = [m.name for m in active]
    assert ("RabbitFX -ENDMI-" in names)
    assert ("RabbitFX" not in names), "关掉内部优先后，内部那份不该进 staging"
    assert ("屏蔽内部" in report.blocked_dependencies[0]["reason"])


def test_multiple_externals_keep_the_last_installed(env_dependency_activation) -> None:
    """外部有多个 → 按"最后安装的"（目录创建时间）取一份，其余屏蔽。"""
    env_dependency_activation._skin()
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX 旧", "RabbitFX-old")
    time.sleep(0.05)        # 让"后安装的"在创建时间上真的更晚（判据就是创建时间）
    env_dependency_activation._external_rabbitfx("（重要前置）RabbitFX 新", "RabbitFX-new")
    active, report = env_dependency_activation._resolve(prefer_internal=False)
    names = [m.name for m in active]
    assert ("RabbitFX-new" in names)
    assert ("RabbitFX-old" not in names)
    assert ([m.name for m in active if m.is_dependency] == ["RabbitFX-new"])


def test_multiple_internals_keep_the_last_installed(env_dependency_activation) -> None:
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    time.sleep(0.05)
    env_dependency_activation._internal_rabbitfx("RabbitFX-copy")
    active, report = env_dependency_activation._resolve()
    deps = [m for m in active if m.is_dependency]
    assert (len(deps) == 1), [m.name for m in deps]
    assert (deps[0].name == "RabbitFX-copy"), "应取最后安装的那份"


def test_only_one_dependency_instance_ever_reaches_staging(env_dependency_activation) -> None:
    """作者红线：rabbitfx 永远只有一份进 staging（多个实例会导致游戏崩溃）。"""
    env_dependency_activation._skin()
    env_dependency_activation._internal_rabbitfx()
    env_dependency_activation._external_rabbitfx("外部A", "RabbitFX-a")
    env_dependency_activation._external_rabbitfx("外部B", "RabbitFX-b")
    for prefer in (True, False):
        active, _report = env_dependency_activation._resolve(prefer_internal=prefer)
        deps = [m for m in active if m.is_dependency]
        assert (len(deps) == 1), f"prefer_internal={prefer}: {[m.name for m in deps]}"


def test_mod_without_reference_pulls_no_dependency(env_dependency_activation) -> None:
    """没引用依赖的 Mod 不该被硬塞依赖（2026-09-27 那场闪退的根因）。"""
    target = env_dependency_activation.lib / "某角色" / "普通皮肤"
    _write(target / "0.ini", "namespace = Demo\n[TextureOverrideY]\nhash = deadbeef\n")
    env_dependency_activation._internal_rabbitfx()
    active, report = env_dependency_activation._resolve()
    assert ([m.name for m in active if m.is_dependency] == [])
    assert (report.dependencies == [])


def test_missing_dependency_is_reported(env_dependency_activation) -> None:
    """引用了但库里没有 → 如实报缺失（不假装成功）。"""
    env_dependency_activation._skin()
    active, report = env_dependency_activation._resolve()
    assert ([m.name for m in active if m.is_dependency] == [])
    assert (any("rabbitfx" in str(x).lower() for x in report.missing_dependencies)), report.to_dict()
