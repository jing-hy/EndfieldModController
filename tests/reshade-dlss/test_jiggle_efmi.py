# SPDX-License-Identifier: AGPL-3.0-only
"""触摸形变 Mod（EndfieldJiggle）**并进通用 Mod 管线**之后的回归（2026-12-12，卡 #40）。

用户拍板：EndfieldJiggle 本质上就是一个 XXMI/EFMI 框架下的 **Mod 目录** —— 本程序
**不再提供它的独立下载**，由用户自己到上游下载、拖进 Mod 库；识别与注入整个并进
通用 Mod 管线（库扫描识别 → 勾选 → staging 铺进 EFMI Mods → 游戏内生效）。

本文件只钉"还有的那部分"（领域判据在 `tests/library/test_touch_mod.py`）：

① 它仍然是**库里的普通辅助 Mod**（识别成 assist + 其它辅助、不锁键、不进面板）；
② `core` 的门面入口还在，且**没有一个字节的下载**（联网函数被打桩成"调用就炸"）；
③ 自检是**只读识别**：库里有就报状态，没有就说"可选 Mod，自己去上游下载"；
④ 已经删掉的能力**不许长回来**（独立下载入口 / 更新到最新版 / 组件更新段 / 离线包段）。
"""
from __future__ import annotations
import pytest

import json
import tempfile
from pathlib import Path
from unittest import mock

from endfieldmodcontroller import activation, core, dependencies, initialize, integrity
from endfieldmodcontroller import api as api_mod

MOD_FILES = {
    "EndfieldJiggle.ini": "namespace = EndfieldJiggleEFMI\n",
    "Passes.ini": "namespace = EndfieldJiggleEFMI\n",
    "Outfits.ini": "namespace = EndfieldJiggleEFMI\n",
    "shaders/step_cs.hlsl": "// step\n",
    "shaders/input_controller.hlsl": "// input\n",
    "shaders/motion_model.hlsl": "// motion\n",
    "shaders/step_cs.cs_5_0.8000.bin": "bin",
}


def write_mod_dir(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for rel, text in MOD_FILES.items():
        path = target / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


class _Env_TouchModPipelineTests:
    def __init__(self) -> None:
        self._cleanups = []
        self._tmp = tempfile.TemporaryDirectory(prefix="mc-touch-pipeline-")
        root = Path(self._tmp.name)
        (root / "runtime").mkdir(parents=True, exist_ok=True)
        (root / "library").mkdir(parents=True, exist_ok=True)
        cfg = root / "config.json"
        cfg.write_text(json.dumps({"data_root": "", "runtime_dir": "runtime",
                                   "library_dir": "library"}, ensure_ascii=False),
                       encoding="utf-8")
        self.api = api_mod.EndfieldModControllerApi(str(cfg))
        self.config = self.api.config
        self.library = Path(self.config.library_path)
        self.staging = Path(self.config.staging_mods_path)

    def _teardown(self) -> None:
        for _callback in reversed(self._cleanups):
            _callback()
        self._tmp.cleanup()


@pytest.fixture()
def env_touch_pipeline():
    env = _Env_TouchModPipelineTests()
    yield env
    env._teardown()


def test_recognized_as_assist_mod(env_touch_pipeline) -> None:
    """库里放一份（缺 sidecar）⇒ 扫库必须认成"辅助 Mod / 其它辅助"，且不锁它的键。"""
    target = env_touch_pipeline.library / "EndfieldJiggleEFMI"
    write_mod_dir(target)
    assert (core.is_touch_mod(target, (target.name,)))
    kind, group = core.infer_kind_and_group((target.name,), {}, target)
    assert (kind == "assist")
    assert (group == core.ASSIST_GROUP_OTHER)
    # 它自己处理输入 ⇒ 不锁键、也不把 Key* 塞进 ReShade 面板
    assert (core.looks_like_ui_mod(target, ("其它辅助", "EndfieldJiggle（触摸形变）"), {}))
    mods = core.scan_library(env_touch_pipeline.library, env_touch_pipeline.staging)
    assert ([m for m in mods if m.kind == "assist"]), "库里那份必须被识别成辅助 Mod"
    assert (mods[0].to_dict()["is_touch"])


def test_ensure_normalizes_sidecar_without_any_network(env_touch_pipeline) -> None:
    """`ensure_touch_mod_in_library` 只做归一（补 kind/子类/显示名/版本），**绝不联网**。"""
    target = env_touch_pipeline.library / "EndfieldJiggleEFMI-v0.2.2"
    write_mod_dir(target)
    with mock.patch("endfieldmodcontroller.github.releases_latest",
                    side_effect=AssertionError("识别/归一不该联网")), \
            mock.patch("endfieldmodcontroller.updates.check_updates",
                       side_effect=AssertionError("识别/归一不该联网")):
        result = core.ensure_touch_mod_in_library(env_touch_pipeline.config)
    assert (result["ok"]), result
    assert (result["in_library"])
    meta = json.loads((target / "mod.meta.json").read_text(encoding="utf-8"))
    assert (meta["kind"] == "assist")
    assert (meta["group"] == "其它辅助")
    assert (meta["name"] == "EndfieldJiggle（触摸形变）")
    assert (meta["version"] == "0.2.2"), "版本号从目录名读（不联网、不猜）"


def test_ensure_adopts_legacy_payload_into_library(env_touch_pipeline) -> None:
    """老版本留下的本地载荷 ⇒ 无网络搬进库（先复制成功再移除来源）。"""
    legacy = Path(env_touch_pipeline.config.jiggle_efmi_path) / "_payload" / "EndfieldJiggleEFMI"
    write_mod_dir(legacy)
    with mock.patch("endfieldmodcontroller.github.releases_latest",
                    side_effect=AssertionError("本地收编不该联网")):
        result = core.ensure_touch_mod_in_library(env_touch_pipeline.config)
    assert (result["ok"]), result
    assert (result.get("adopted"))
    target = env_touch_pipeline.library / "EndfieldJiggleEFMI"
    assert ((target / "EndfieldJiggle.ini").is_file())
    assert (not legacy.exists()), "收进库之后要把来源移走（两份同 namespace 会打架）"


def test_status_reports_absence_as_optional_mod(env_touch_pipeline) -> None:
    """库里没有 ⇒ 状态如实说"可选 Mod，去上游下载"，**不报错、不 manual**。"""
    state = core.touch_mod_status(env_touch_pipeline.config)
    assert (state["in_library"] is False)
    assert ("上游" in state["message"])
    assert (not (env_touch_pipeline.library / "EndfieldJiggleEFMI").exists())


def test_selfcheck_is_read_only(env_touch_pipeline) -> None:
    """自检只读识别：没装既不拦启动、**也不会把它装进库**。"""
    report = initialize.Report()
    initialize._check_jiggle_efmi(env_touch_pipeline.config, report, None)                  # noqa: SLF001
    row = [c for c in report.to_dict()["checks"] if c["key"] == "jiggle_efmi"][0]
    assert (row["ok"]), "可选 Mod 没装上不该拦启动"
    assert (not row["manual"])
    assert (not (env_touch_pipeline.library / "EndfieldJiggleEFMI").exists()), \
        "自检不许自己下载/安装它"


def test_selfcheck_reports_version_when_present(env_touch_pipeline) -> None:
    target = env_touch_pipeline.library / "EndfieldJiggleEFMI-v0.2.2"
    write_mod_dir(target)
    report = initialize.Report()
    initialize._check_jiggle_efmi(env_touch_pipeline.config, report, None)                  # noqa: SLF001
    row = [c for c in report.to_dict()["checks"] if c["key"] == "jiggle_efmi"][0]
    assert (row["ok"])
    assert ("0.2.2" in row["message"]), row["message"]


def test_old_dir_name_is_still_controller_owned(env_touch_pipeline) -> None:
    """旧版铺在 Mods 顶层的那份不能被当成"用户手放的 Mod"收编/搬走（三份白名单）。"""
    assert ("EndfieldJiggleEFMI" in activation.CONTROLLER_OWNED_NAMES)
    assert ("EndfieldJiggleEFMI" in initialize.MOD_CONFLICT_IGNORE_NAMES)


def test_no_download_entry_point_is_left(env_touch_pipeline) -> None:
    """本程序不再提供它的独立下载/更新：相关入口与方法一个都不许长回来。"""
    assert (not hasattr(env_touch_pipeline.api, "jiggle_update"))
    assert (not hasattr(env_touch_pipeline.api, "jiggle_efmi_install"))
    assert (not hasattr(env_touch_pipeline.api, "jiggle_efmi_uninstall"))
    # 只剩"看状态"和"去上游下载"两个入口
    assert (callable(getattr(env_touch_pipeline.api, "jiggle_efmi_status", None)))
    assert (callable(getattr(env_touch_pipeline.api, "open_jiggle_efmi_upstream", None)))
    state = env_touch_pipeline.api.jiggle_efmi_status()
    assert ("in_library" in state)


def test_not_a_downloadable_component_anymore(env_touch_pipeline) -> None:
    """它已经不是依赖/组件/离线包条目 ⇒ 三处清单里都不该再有它。"""
    manifest = dependencies.load_manifest(env_touch_pipeline.config.dependency_manifest_path)
    assert "jiggle_efmi" not in manifest
    result = env_touch_pipeline.api.pending_component_updates()
    assert ("jiggle_efmi" not in (result.get("installed") or {}))


def test_integrity_no_longer_checks_it(env_touch_pipeline) -> None:
    report = integrity.check_integrity(env_touch_pipeline.config)
    assert (not [c for c in report["checks"] if c["key"] == "jiggle_efmi"])
