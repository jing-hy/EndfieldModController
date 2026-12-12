# SPDX-License-Identifier: AGPL-3.0-only
"""一键更新的**预估项数必须等于实际要处理的项数**（进度条分母 = 实际项数）。

2026-10-03 用户实测反馈：「一键更新完成：实际 14 项，预估 9 项（预估公式待校准）」
—— 进度条跑完后 `N/N` 会自己对齐，但**过程中分母偏小**，进度会虚高。

排查手法（可复用）：跑一次 `start_full_update(dry_run=True)` 拿到**真实的项清单**，
再与 `_estimate_update_total()` 逐项对齐。当时两条链是：

    实际项 = 随包资产（nvngx×2 + dlss5 addon×3）
           + 内置运行时 4（XXMI / XXMI-Libs / EFMI / Poser）
           + dlss5 组件 3（reshade_base / dlss5_feed / immersse）
           + 外部第三方组件 2（乳摇 / Poser；触摸形变 Mod 2026-12-12 起不再由本程序下载）
    公式 = 上面全部正确，**多出来的是 `len(依赖清单) or 1`**
           —— 依赖清单为空时 `0 or 1` 凭空加了 1 项（2026-10-03 已修）。

⚠️ **往批量流程里加一项时，这个文件必须一起改**（2026-10-13 接入 EndfieldJiggle 时
就是如此：`start_full_update` 多 append 了一条结果 ⇒ 分母必须跟着 +1，否则分母又变小、
进度又虚高）。第三方那几项统一走下面的 `EXTERNAL_COMPONENTS`，加组件只改这一处。

⚠️ 不要用 `EndfieldModControllerApi.__new__` 绕过构造：`config` 是 property，
绕过 `__init__` 后拿到的是函数对象。这里用真实实例 + mock 模块级读函数。
"""
from __future__ import annotations
import pytest

from pathlib import Path
from unittest import mock

from endfieldmodcontroller import api as api_mod
from endfieldmodcontroller import dlss5_fetcher

# `start_full_update` 里"总是 append 一条结果"的第三方组件：乳摇 / Poser。
# ⚠️ 它与 `api.start_full_update` 里那两条 `results.append(SimpleNamespace(key=...))` 一一对应
#    （触摸形变 Mod 2026-12-12 起不再由本程序下载，已从这条链上摘掉）。
EXTERNAL_COMPONENTS = 2

CONFIG = None


def _builtin_on(inst) -> None:
    """强制"用内置运行时"开关（公式里那 4 项只在这个开关打开时才算）。"""
    try:
        inst.config.use_builtin_runtime = True   # type: ignore[misc]
    except Exception:  # noqa: BLE001 - property 只读时退化为"按当前值算"
        pass


class _Env_EstimateUpdateTotalTests:
    def __init__(self) -> None:
        self._cleanups = []
        import json
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        (root / "runtime").mkdir(parents=True, exist_ok=True)
        (root / "library").mkdir(parents=True, exist_ok=True)
        cfg = root / "config.json"
        cfg.write_text(json.dumps({"data_root": "", "runtime_dir": "runtime",
                                   "library_dir": "library"}, ensure_ascii=False),
                       encoding="utf-8")
        self.inst = api_mod.EndfieldModControllerApi(str(cfg))

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self._tmp.cleanup()


@pytest.fixture()
def env_estimate_update_total():
    env = _Env_EstimateUpdateTotalTests()
    yield env
    env._teardown()


def test_empty_inputs_do_not_inflate(env_estimate_update_total) -> None:
    """⭐ 核心回归：清单/资产为空时公式不许虚增（原来 `0 or 1` 会各加 1）。"""
    _builtin_on(env_estimate_update_total.inst)
    with mock.patch.object(api_mod.runtime_assets, "manifest_entries", return_value=[]), \
         mock.patch.object(api_mod.dependencies, "load_manifest", return_value={}):
        got = env_estimate_update_total.inst._estimate_update_total()
    builtin = 4 if getattr(env_estimate_update_total.inst.config, "use_builtin_runtime", True) else 0
    expect = builtin + len(dlss5_fetcher.COMPONENTS) + EXTERNAL_COMPONENTS
    assert (got == expect), f"空输入被虚增：{got} != {expect}"


def test_counts_match_each_part(env_estimate_update_total) -> None:
    """各项齐全时，公式 = 资产 + 内置 + dlss5 组件 + 依赖 + 第三方组件。"""
    _builtin_on(env_estimate_update_total.inst)
    with mock.patch.object(api_mod.runtime_assets, "manifest_entries",
                           return_value=[1, 2, 3, 4, 5]), \
         mock.patch.object(api_mod.dependencies, "load_manifest",
                           return_value={"a": {}, "b": {}}):
        got = env_estimate_update_total.inst._estimate_update_total()
    builtin = 4 if getattr(env_estimate_update_total.inst.config, "use_builtin_runtime", True) else 0
    expect = 5 + builtin + len(dlss5_fetcher.COMPONENTS) + 2 + EXTERNAL_COMPONENTS
    assert (got == expect)


def test_reader_exceptions_count_as_zero(env_estimate_update_total) -> None:
    """读清单/资产抛异常时按 0 处理 —— 宁可少算，也不要凭空虚报一项。"""
    _builtin_on(env_estimate_update_total.inst)
    with mock.patch.object(api_mod.runtime_assets, "manifest_entries",
                           side_effect=OSError("boom")), \
         mock.patch.object(api_mod.dependencies, "load_manifest",
                           side_effect=OSError("boom")):
        got = env_estimate_update_total.inst._estimate_update_total()
    builtin = 4 if getattr(env_estimate_update_total.inst.config, "use_builtin_runtime", True) else 0
    assert (got == builtin + len(dlss5_fetcher.COMPONENTS) + EXTERNAL_COMPONENTS)


def test_no_builtin_runtime_drops_the_four(env_estimate_update_total) -> None:
    """不用内置运行时时，那 4 项不该算进去。"""
    with mock.patch.object(api_mod.runtime_assets, "manifest_entries", return_value=[]), \
         mock.patch.object(api_mod.dependencies, "load_manifest", return_value={}), \
         mock.patch.object(type(env_estimate_update_total.inst.config), "use_builtin_runtime",
                           new_callable=mock.PropertyMock, return_value=False):
        got = env_estimate_update_total.inst._estimate_update_total()
    assert (got == len(dlss5_fetcher.COMPONENTS) + EXTERNAL_COMPONENTS)


def test_never_below_one(env_estimate_update_total) -> None:
    """极端情况下分母至少是 1（进度条不能除以 0）。"""
    with mock.patch.object(api_mod.runtime_assets, "manifest_entries", return_value=[]), \
         mock.patch.object(api_mod.dependencies, "load_manifest", return_value={}), \
         mock.patch.object(dlss5_fetcher, "COMPONENTS", ()):
        assert (env_estimate_update_total.inst._estimate_update_total() >= 1)


def test_matches_real_dry_run_shape(env_estimate_update_total) -> None:
    """与真实数据的对照：公式 = 各部分实际条数之和（用真实 config 读到的值）。"""
    real_assets = len(api_mod.runtime_assets.manifest_entries(env_estimate_update_total.inst.config))
    real_deps = len(api_mod.dependencies.load_manifest(
        env_estimate_update_total.inst.config.dependency_manifest_path))
    builtin = 4 if getattr(env_estimate_update_total.inst.config, "use_builtin_runtime", True) else 0
    expect = (real_assets + builtin + len(dlss5_fetcher.COMPONENTS) + real_deps
              + EXTERNAL_COMPONENTS)
    assert (env_estimate_update_total.inst._estimate_update_total() == expect)
