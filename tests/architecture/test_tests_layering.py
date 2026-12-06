# SPDX-License-Identifier: AGPL-3.0-only
"""测试自身的分层守护（2026-12-06 测试规范化时定）。

`CONTRIBUTING.md` §二「测试规范」里的六条，凡是能机械判定的都在这里钉住：

1. **只有 `tests/architecture/` 允许断言源码形态**（`.py` / `.vue` / `.js` / `.ts` 的字符串）；
   其余组只断言行为与产物（生成的 ini / zip / json / 日志）。
   ——否则重构一改名就整片变红，而它又证明不了任何用户可见行为。
2. **非守护组不 import 接口层**（`endfieldmodcontroller.adapters`）：领域测试注入假端口
   （`tests/support/fakes.py`），接口层的薄转发由 `architecture/` 里那几条守卫。
3. **不许有 unittest 风格残留**：`import unittest` / `self.assert*` / `if __name__ == "__main__"`
   （`from unittest import mock` 是合法导入，不在禁止之列）。
4. **测试文件名全局唯一**：pytest 用 prepend 模式（`tests/` 不是包），同名文件会互相覆盖 ——
   这是"少跑了几个用例却不报错"的经典假绿。

⚠️ 本文件自己只看 AST/文件，不 import 任何被测代码。
"""
from __future__ import annotations

import ast
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]

#: 允许断言源码形态的组（只有这一个）。
SOURCE_ASSERT_GROUP = "architecture"
#: 历史欠账：这些文件仍在断言源码/文档形态（`docs/dev/测试审计.md` 逐条裁决中）。
#: **只许缩小** —— 改写/迁移后从这里删掉，新文件一律不许加进来。
SOURCE_ASSERT_LEGACY = {
    "components/test_asset_manifest_merge.py",
    "components/test_component_registry.py",
    "components/test_component_toggle_log_labels.py",
    "config/test_switch_persist_roundtrip.py",
    "crash/test_crash_cause.py",
    "downloads/test_progress_completion_aligned.py",
    "frontend/test_frontend_components.py",
    "frontend/test_frontend_loading_state.py",
    "frontend/test_frontend_menu_actions.py",
    "frontend/test_frontend_settings_dialog.py",
    "frontend/test_frontend_store_keepalive.py",
    "frontend/test_frontend_store_update_all.py",
    "frontend/test_frontend_tour_targets.py",
    "frontend/test_language_switch.py",
    "frontend/test_theme_base_accent.py",
    "frontend/test_update_badge_frontend.py",
    "launch/test_hot_reload_semantics.py",
    "launch/test_injecttrace.py",
    "launch/test_launch_dedup.py",
    "launch/test_overlay_window_move.py",
    "misc/test_ui_automation.py",
    "reshade-dlss/test_jiggle_efmi.py",
    "reshade-dlss/test_reshade_disabled_master_switch.py",
    "selfupdate/test_version_beta.py",
    "store/test_store_detail_image_slow_load.py",
    "store/test_store_detail_images.py",
    "store/test_store_refresh_and_lightbox.py",
    "store/test_store_scroll_and_speed_format.py",
    "store/test_store_scroll_restore.py",
    "tools/test_sync_structure.py",
}
#: 源码 / 文档类后缀 —— 断言这些文件的内容 = 断言"它长什么样"。
SOURCE_SUFFIXES = (".py", ".vue", ".js", ".ts", ".md")


def _test_files() -> list[Path]:
    return sorted(p for p in TESTS.rglob("test_*.py") if "__pycache__" not in p.parts)


def _group(path: Path) -> str:
    """测试文件所属的组目录名（直接放在 tests/ 下的记 `-`）。"""
    rel = path.relative_to(TESTS)
    return rel.parts[0] if len(rel.parts) > 1 else "-"


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def test_only_architecture_group_asserts_on_source_text():
    """非 `architecture/` 组不许读 `.py/.vue/.js/.ts/.md` 再断言它的内容。"""
    offenders: list[str] = []
    for path in _test_files():
        rel = path.relative_to(TESTS).as_posix()
        if _group(path) == SOURCE_ASSERT_GROUP or rel in SOURCE_ASSERT_LEGACY:
            continue
        text = path.read_text(encoding="utf-8")
        if "read_text(" not in text and "read_bytes(" not in text:
            continue
        tree = _tree(path)
        source_literals = [
            node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and node.value.endswith(SOURCE_SUFFIXES) and "\n" not in node.value
        ]
        if source_literals:
            offenders.append(f"{path.relative_to(TESTS).as_posix()}: {sorted(set(source_literals))[:4]}")
    assert not offenders, (
        "这些测试在断言源码/文档形态（应只断言行为与产物，或迁到 tests/architecture/）：\n  "
        + "\n  ".join(offenders))


def test_non_guard_groups_do_not_import_adapters():
    """非 `architecture/` 组不 import 接口层 —— 领域测试用 `support/fakes.py` 注入假端口。"""
    offenders: list[str] = []
    for path in _test_files():
        if _group(path) == SOURCE_ASSERT_GROUP:
            continue
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.ImportFrom) and (node.module or "").endswith("adapters"):
                offenders.append(f"{path.relative_to(TESTS).as_posix()}: from {node.module}")
            elif isinstance(node, ast.ImportFrom) and (node.module or "") == "endfieldmodcontroller.adapters":
                offenders.append(f"{path.relative_to(TESTS).as_posix()}: from {node.module}")
    assert not offenders, "这些测试直接依赖接口层（改用 fake 端口）：\n  " + "\n  ".join(offenders)


def test_no_unittest_style_left():
    """测试里不许再有 unittest 风格（import unittest / self.assert / __main__ 自跑块）。"""
    offenders: list[str] = []
    for path in _test_files():
        if path.name == Path(__file__).name:      # 本文件自己写着这些字样（规则文本）
            continue
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(TESTS).as_posix()
        for idx, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped == "import unittest":
                offenders.append(f"{rel}:{idx} import unittest")
            elif stripped.startswith("if __name__") and "__main__" in stripped:
                offenders.append(f"{rel}:{idx} __main__ 自跑块")
            elif "self.assert" in line:
                offenders.append(f"{rel}:{idx} self.assert*")
    assert not offenders, "unittest 风格残留：\n  " + "\n  ".join(offenders)


def test_test_file_basenames_are_unique():
    """pytest 的 prepend 模式下同名测试文件会互相覆盖（少跑了却报绿）。"""
    seen: dict[str, str] = {}
    dupes: list[str] = []
    for path in _test_files():
        rel = path.relative_to(TESTS).as_posix()
        if path.name in seen:
            dupes.append(f"{seen[path.name]} ↔ {rel}")
        seen[path.name] = rel
    assert not dupes, "测试文件名重复：\n  " + "\n  ".join(dupes)
