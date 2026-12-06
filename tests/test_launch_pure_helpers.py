# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动拆包后抽出来的**纯函数**的行为测试。

拆包（2026-12-06）时把"判定/文本改写"从"读文件、写文件、读 os.environ"里剥了出来：
纯函数给什么输入就产什么输出，壳只负责 IO。这样这些规则终于可以单测，
而不必先造出一棵游戏目录。

覆盖：
  * `sync_enhancer_text` / `sync_style_text` —— 缺段补段、缺键补键、不覆盖用户偏好；
  * `merge_disabled_addons_text` —— 合并而不是覆盖，且移除 LoadFromDllMain；
  * `launch_env_from` —— 只认传入的 base，不读真实环境；
  * `extract_global_keys` / `needs_streamline_repair` —— 纯判定。
"""
from __future__ import annotations

from endfieldmodcontroller.config import AppConfig
from endfieldmodcontroller.launch import (
    addons,
    efmi_globals,
    importers,
    reshade_runtime,
    sequence,
)


# ─────────────────────────────── enhancer ────────────────────────────────
def test_enhancer_adds_missing_section():
    """目标里整段都没有（初始化重建 ini 后的常态）⇒ 必须补段，否则同步等于没做。"""
    src = "[endfield-enhancer]\nCameraEFMICompatibility=1\nLanguage=1\n"
    dst = "[GENERAL]\nEffectSearchPaths=.\\Shaders\n"
    out, changed = reshade_runtime.sync_enhancer_text(
        src, dst, keys=("CameraEFMICompatibility", "Language"))
    assert changed == 2, changed
    assert "[endfield-enhancer]" in out
    assert "CameraEFMICompatibility=1" in out and "Language=1" in out


def test_enhancer_overwrites_functional_key_but_keeps_user_shortcut():
    """功能必需项要被同步成源里的值；用户自己改过的快捷键不许被改回去。"""
    src = "[endfield-enhancer]\nCameraEFMICompatibility=1\nShortcutFirstPerson=112\n"
    dst = "[endfield-enhancer]\nCameraEFMICompatibility=0\nShortcutFirstPerson=113\n"
    out, changed = reshade_runtime.sync_enhancer_text(
        src, dst,
        keys=("CameraEFMICompatibility", "ShortcutFirstPerson"),
        preserve_user_values=("ShortcutFirstPerson",),
    )
    assert "CameraEFMICompatibility=1" in out, "功能必需项没同步过去"
    assert "ShortcutFirstPerson=113" in out, "用户绑的 F2 被改回默认了"
    assert changed == 1, changed


def test_enhancer_no_source_values_is_noop():
    """源里没有这些键 ⇒ 原样返回、改动数 0（调用方据此免写盘）。"""
    src = "[endfield-enhancer]\nUnrelated=1\n"
    dst = "[GENERAL]\nX=1\n"
    out, changed = reshade_runtime.sync_enhancer_text(src, dst, keys=("Language",))
    assert (out, changed) == (dst, 0)


# ──────────────────────────────── style ──────────────────────────────────
def test_style_fills_empty_and_missing_but_keeps_user_font():
    """只补"空或缺失"的字体键；用户自己挑过的非空字体不许被覆盖。"""
    src = "[STYLE]\nFont=NotoSansSC\nFontSize=18\nEditorFont=Consolas\n"
    dst = "[STYLE]\nFont=\nFontSize=18\n"
    out, changed = reshade_runtime.sync_style_text(src, dst)
    assert "Font=NotoSansSC" in out, "空的 Font 没补上（中文会画成方块）"
    assert "FontSize=18" in out and changed == 2, changed


def test_style_adds_section_when_missing():
    src = "[STYLE]\nFont=NotoSansSC\n"
    dst = "[GENERAL]\nA=1\n"
    out, changed = reshade_runtime.sync_style_text(src, dst)
    assert "[STYLE]" in out and "Font=NotoSansSC" in out and changed == 1


# ────────────────────────── disabled addons 合并 ──────────────────────────
def test_merge_disabled_addons_keeps_user_entries():
    """用户已经禁用了别的 addon ⇒ 合并进去，不许整行覆盖掉。"""
    existing = "[ADDON]\nDisabledAddons=other.addon64\nLoadFromDllMain=1\n"
    out = addons.merge_disabled_addons_text(existing, "renodx-dlss.addon64")
    assert "other.addon64" in out, "用户原有的禁用项被删了"
    assert "renodx-dlss.addon64" in out
    assert "LoadFromDllMain" not in out, "LoadFromDllMain 应当被移除"
    # 幂等：再合一次不重复
    again = addons.merge_disabled_addons_text(out, "renodx-dlss.addon64")
    assert again.count("renodx-dlss.addon64") == 1


def test_merge_disabled_addons_builds_minimal_ini_when_absent():
    out = addons.merge_disabled_addons_text(None, "renodx-dlss.addon64")
    assert out == "[ADDON]\nDisabledAddons=renodx-dlss.addon64\n"


# ───────────────────────────── 启动环境 ──────────────────────────────────
def test_launch_env_from_uses_given_base_only(tmp_path):
    """只认传入的 base：真实 os.environ 里有什么都进不来。"""
    cfg = AppConfig(runtime_dir=str(tmp_path / "runtime"),
                    staging_mods_dir=str(tmp_path / "runtime" / "EFMI" / "Mods"))
    env = sequence.launch_env_from({"PATH": "C:\\Windows"}, cfg)
    assert env["PATH"] == "C:\\Windows"
    assert env["RESHADE_DISABLE_LOADING_CHECK"] == "1"
    assert env["ENDFIELDMODCONTROLLER_USER_INI"].endswith("d3dx_user.ini")
    assert "RESHADE_BASE_PATH_OVERRIDE" in env


def test_launch_env_from_existing_reshade_drops_overrides(tmp_path):
    """游戏目录已有 ReShade ⇒ 不覆盖它的基准路径（两个 ReShade 抢 hook）。"""
    cfg = AppConfig(runtime_dir=str(tmp_path / "runtime"),
                    staging_mods_dir=str(tmp_path / "runtime" / "EFMI" / "Mods"))
    base = {"RESHADE_BASE_PATH_OVERRIDE": "game", "RESHADE_DISABLE_LOADING_CHECK": "0"}
    env = sequence.launch_env_from(base, cfg, existing_reshade=True)
    assert "RESHADE_BASE_PATH_OVERRIDE" not in env
    assert "RESHADE_DISABLE_LOADING_CHECK" not in env


# ───────────────────────────── 纯判定 ────────────────────────────────────
def test_extract_global_keys_from_text():
    keys = efmi_globals.extract_global_keys([
        "global $active = 1\n[Key1]\n",
        "  global $Active\nGLOBAL $other\n",
    ])
    assert keys == {"$active", "$other"}, keys


def test_needs_streamline_repair_only_when_broken():
    assert importers.needs_streamline_repair(True) is True
    assert importers.needs_streamline_repair(False) is False
    assert importers.needs_streamline_repair(None) is False
