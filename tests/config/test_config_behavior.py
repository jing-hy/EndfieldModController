# SPDX-License-Identifier: AGPL-3.0-only
"""配置的行为守护（2026-12-08 拆包）：只跑真实入口，不看源码形态。

结构侧的守护（文件↔模块、分层红线、端口实现、导出快照）在
`tests/architecture/test_config_module_layout.py`；这里只钉「用户会感知到的契约」：

1. **模型契约**：字段数量/顺序、asdict 与 to_dict 一致、私有字段不落盘；
2. **脏标记**：用户改动置脏、加载结束非脏（否则设置即时生效会永久失效）；
3. **保存失败语义**：写不进去返回 False 而不是抛；但没有路径时必须显式报错；
4. **既有打桩点**：`config.builtin_xxmi_launcher` / `config.auto_detect_secondary_motion`
   打桩必须生效（三个测试文件按名打桩，失效就会读写本仓库真实的内置 XXMI）；
5. **一参私有兼容**：`config._apply_secondary_motion_policy(cfg)` 仍按老签名可用
   （`tests/game/test_game_original.py` 直接这么调）。
"""
from __future__ import annotations

import dataclasses
import subprocess

import pytest

from endfieldmodcontroller import config, secondary_motion, sbm_sources
from endfieldmodcontroller.config import AppConfig


def test_dataclass_fields_and_asdict_contract():
    cfg = AppConfig()
    data = cfg.to_dict()
    assert data == {k: v for k, v in dataclasses.asdict(cfg).items() if not k.startswith("_")}
    assert "_config_path" not in data and "_relocated" not in data
    assert len(dataclasses.fields(AppConfig)) == 91, "字段数量变了：新增/删除字段请同轮更新守护"


def test_field_order_is_stable_against_head():
    try:
        old = subprocess.run(["git", "show", "HEAD:endfieldmodcontroller/config.py"],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("没有 git 或没有历史版本")

    def names(src: str) -> list[str]:
        import ast

        for node in ast.parse(src).body:
            if isinstance(node, ast.ClassDef) and node.name == "AppConfig":
                return [st.target.id for st in node.body
                        if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name)]
        return []

    if not names(old):
        pytest.skip("历史版本里没有 AppConfig")
    # 新增字段**只许追加在末尾**（老的键顺序一变，config.json 的读回语义与差异对比都会乱）。
    previous = names(old)
    assert [f.name for f in dataclasses.fields(AppConfig)][:len(previous)] == previous, \
        "字段顺序变了：新字段只能追加在 AppConfig 末尾"


def test_dirty_flag_tracks_user_changes_only(tmp_path):
    cfg = AppConfig()
    cfg.save(tmp_path / "config.json")
    assert cfg.has_unsaved_changes() is False
    cfg.language = "en"
    assert cfg.has_unsaved_changes() is True
    loaded = AppConfig.load(tmp_path / "config.json")
    assert loaded.has_unsaved_changes() is False, "加载结束后必须是非脏（否则设置的即时生效会失效）"


def test_save_failure_does_not_raise(tmp_path):
    target = tmp_path / "occupied"
    target.write_text("not a dir", encoding="utf-8")
    cfg = AppConfig()
    cfg._config_path = str(target / "config.json")
    assert config._safe_save(cfg, target / "config.json") is False
    with pytest.raises(ValueError):
        AppConfig().save()          # 没有任何路径 ⇒ 必须响，不许静默丢配置


def test_builtin_xxmi_launcher_patch_is_effective(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "builtin_xxmi_launcher", lambda root: None)
    cfg = AppConfig(runtime_dir=str(tmp_path / "runtime"), xxmi_launcher="")
    assert cfg.xxmi_launcher_path is None


def test_auto_detect_secondary_motion_patch_is_effective(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "auto_detect_secondary_motion", lambda: "")
    cfg = AppConfig(runtime_dir=str(tmp_path / "runtime"), secondary_motion_dir="")
    assert cfg.secondary_motion_root is None


def test_legacy_one_argument_migration_signature(tmp_path):
    """一参私有兼容 + 本卡新语义：`secondary_motion_dll` **退役**（一次性清空并打标记）。

    卡 #37 之后乳摇只剩「控制器直接注入」一条路，部署落点固定是
    `<游戏目录>/plugin/sbm.dll`，不再需要"往哪放"的开关 ⇒ 第一次加载清空历史值。
    """
    cfg = AppConfig(runtime_dir=str(tmp_path / "runtime"), secondary_motion_dll="D:/mine/sbm.dll")
    (tmp_path / "assets" / "secondary_motion" / "plugin").mkdir(parents=True)
    (tmp_path / "assets" / "secondary_motion" / "plugin" / "sbm.dll").write_bytes(b"SBM")
    cfg._config_path = str(tmp_path / "config.json")
    assert config._apply_secondary_motion_policy(cfg) is True
    assert cfg.secondary_motion_dll == ""
    assert cfg.secondary_motion_dll_policy_applied is True
    # 幂等：第二次调用不再改任何东西
    assert config._apply_secondary_motion_policy(cfg) is False


def test_secondary_motion_keeps_old_private_names():
    assert secondary_motion.PLUGIN_NAME is sbm_sources.PLUGIN_NAME
    assert callable(secondary_motion._assets_root)
    assert callable(secondary_motion._source_candidates)
    assert secondary_motion._pick([], "plugin", "sbm.dll") is None


def test_default_dependency_manifest_falls_back_to_bundled_copy(tmp_path, monkeypatch):
    """发布版数据根没有 dependencies.json 时，默认清单走 exe 内随包那份。"""
    bundled = tmp_path / "bundle"
    bundled.mkdir()
    (bundled / "dependencies.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(config, "resource_root", lambda: bundled)
    from endfieldmodcontroller import config_roots
    monkeypatch.setattr(config_roots, "resource_root", lambda: bundled)
    cfg = AppConfig(dependency_manifest="dependencies.json")
    cfg._config_path = str(tmp_path / "config.json")
    assert cfg.dependency_manifest_path == bundled / "dependencies.json"
    # 数据根自己有一份时仍优先用它（可被用户/旧版本覆盖）
    own = tmp_path / "dependencies.json"
    own.write_text("{}", encoding="utf-8")
    assert cfg.dependency_manifest_path == own
