# SPDX-License-Identifier: AGPL-3.0-only
r"""测试自身的分层守护（2026-12-06 测试规范化时定）。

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
#: 读的是**测试自己造在 tmp_path 里的样本**（不是仓库源码），不算"断言源码形态"。
#: 例如：临时 version.py 验构建脚本改号、临时结构树目录验 sync 的替换语义。
SAMPLE_READ_EXEMPT = {
    "selfupdate/test_version_beta.py",
    "tools/test_sync_structure.py",
}
#: 历史欠账：仍在断言**仓库源码**的文件（`docs/dev/测试审计.md` 逐条裁决中）。
#: **只许缩小** —— 改写成行为断言/迁进 architecture 后从这里删掉，新文件一律不许加进来。
SOURCE_ASSERT_LEGACY: set[str] = set()  # 2026-12-06 清零：30 个欠账全部改写成行为断言或迁进 architecture

#: 源码 / 文档类后缀 —— 断言这些文件的内容 = 断言"它长什么样"。
SOURCE_SUFFIXES = (".py", ".vue", ".js", ".ts", ".md", ".cpp", ".h")
#: 判定"读的是不是仓库源码"：接收者链里出现这些目录，或该文件把某个变量赋值成了仓库路径。
REPO_PATH_HINTS = ("frontend", "endfieldmodcontroller", "web/dist")


def _docstring_ids(tree: ast.Module) -> set[int]:
    """模块/函数/类的 docstring 常量 —— 里面写文件名是说明文字，不是"读源码"。"""
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                ids.add(id(body[0].value))
    return ids


def _repo_anchors(tree: ast.Module) -> set[str]:
    """被赋值为**仓库路径**的变量名（如 `SRC = ROOT / "frontend" / "src"`）。"""
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        text = ast.unparse(node.value)
        if any(hint in text for hint in REPO_PATH_HINTS) or "parents[2]" in text:
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
    return names


def _repo_source_reads(tree: ast.Module, anchors: set[str]) -> list[tuple[int, str]]:
    """找出"读仓库源码"的调用：接收者是仓库路径/锚点变量，且路径字面量带源码后缀。

    这样才分得清"读仓库的 .vue"（违规）与"读自己造的 tmp 样本 / 数据文件 .json"（合法）。
    """
    hits: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("read_text", "read_bytes")):
            continue
        recv = ast.unparse(node.func.value)
        is_repo = (any(hint in recv for hint in REPO_PATH_HINTS)
                   or recv.split("(")[0].split("/")[0].strip() in anchors)
        if not is_repo:
            continue
        literals = [n.value for n in ast.walk(node.func.value)
                    if isinstance(n, ast.Constant) and isinstance(n.value, str)
                    and n.value.endswith(SOURCE_SUFFIXES) and "\n" not in n.value]
        if literals:
            hits.append((node.lineno, recv))
    return hits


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
        if (_group(path) == SOURCE_ASSERT_GROUP or rel in SOURCE_ASSERT_LEGACY
                or rel in SAMPLE_READ_EXEMPT):
            continue
        text = path.read_text(encoding="utf-8")
        if "read_text(" not in text and "read_bytes(" not in text:
            continue
        tree = _tree(path)
        anchors = _repo_anchors(tree)
        for lineno, recv in _repo_source_reads(tree, anchors):
            offenders.append(f"{path.relative_to(TESTS).as_posix()}:{lineno} 读 {recv[:70]}")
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
