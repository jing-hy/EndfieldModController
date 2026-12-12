# SPDX-License-Identifier: AGPL-3.0-only
"""界面文案门禁：`scripts/check_copy.py` 的判据与反向验证。

判据只在那个脚本里有一份，这里只负责"接进测试链"和"证明它真会红"。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_check_copy():
    spec = importlib.util.spec_from_file_location("check_copy", ROOT / "scripts" / "check_copy.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


CHECK = _load_check_copy()


def _project(tmp_path: Path, *, page: str, dict_entries: str) -> Path:
    """造一棵最小的 frontend/src：一个页面 + 一份词典。"""
    src = tmp_path / "frontend" / "src"
    (src / "pages").mkdir(parents=True)
    (src / "lib" / "i18n" / "en").mkdir(parents=True)
    (src / "pages" / "Page.vue").write_text(
        '<template>\n' + page + '\n</template>\n', encoding="utf-8"
    )
    (src / "lib" / "i18n" / "en" / "zz.js").write_text(
        "export default {\n" + dict_entries + "\n};\n", encoding="utf-8"
    )
    return tmp_path


CLEAN_PAGE = '<div>{{ t("设置") }}</div>'
CLEAN_DICT = '  "设置": "Settings",'


def test_clean_project_has_no_hard_problem(tmp_path):
    root = _project(tmp_path, page=CLEAN_PAGE, dict_entries=CLEAN_DICT)
    hard, _warn, _stats = CHECK.check(root)
    assert hard == []


def test_bare_chinese_in_template_is_flagged(tmp_path):
    """模板里直接写中文（不经过 t()）必须报 —— 这是最常回潮的一种。"""
    root = _project(tmp_path, page="<div>设置</div>", dict_entries=CLEAN_DICT)
    hard, _warn, _stats = CHECK.check(root)
    assert any("文本节点" in item for item in hard)


def test_bare_chinese_in_static_attribute_is_flagged(tmp_path):
    root = _project(tmp_path, page='<button aria-label="更多操作"></button>', dict_entries=CLEAN_DICT)
    hard, _warn, _stats = CHECK.check(root)
    assert any("aria-label" in item for item in hard)


def test_missing_english_is_flagged(tmp_path):
    """源码用了中文键、词典里没有 ⇒ 切英文会露出中文，必须报。"""
    root = _project(tmp_path, page='<div>{{ t("没翻译") }}</div>', dict_entries=CLEAN_DICT)
    hard, _warn, _stats = CHECK.check(root)
    assert any("缺英文" in item and "没翻译" in item for item in hard)


def test_unused_dictionary_entry_is_only_a_warning(tmp_path):
    """僵尸条目只提醒不拦：改文案不该被旧条目卡住构建。"""
    root = _project(tmp_path, page=CLEAN_PAGE, dict_entries=CLEAN_DICT + '\n  "早就不用了": "Gone",')
    hard, warn, _stats = CHECK.check(root)
    assert hard == []
    assert any("僵尸" in item and "早就不用了" in item for item in warn)
