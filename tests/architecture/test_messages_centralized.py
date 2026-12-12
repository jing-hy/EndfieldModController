# SPDX-License-Identifier: AGPL-3.0-only
"""后端提示文案必须来自 `endfieldmodcontroller/messages/`（#64，原 #56 文案集中）。

判据只在这里有一份。**扫的是"用户可见通道"**，不是所有中文：

1. `raise XxxError("中文…")` —— 异常的 message 会原样进弹窗；
2. 字典/return 里这些键的中文值：`message` / `msg` / `reason` / `hint` / `note` /
   `error` / `detail` / `warning` / `unsupported_reason` / `title`；
3. 函数直接 `return "中文"` 或 `return f"中文…"`。

**不扫**（例外，写清楚免得以后有人"顺手收编"）：日志调用（`_append_log` / logger / print）、
docstring、协议键、ini 段名与键、命令行参数、标签数据表（`mods/constants.py` 的角色分类名、
`hotkey_hints` 的键名等 —— 那是数据不是提示）。

渐进收编：`MAX_PENDING` 是还没搬完的处数。**每搬完一批就把它调小**，最后必须是 0；
它只许变小 —— 变大说明新代码又把中文写回流程里了。
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "endfieldmodcontroller"
MESSAGES_DIR = BASE / "messages"

#: 还没搬完的处数（只许变小；0 之后这条测试就是纯回归防线）。
#:
#: 739 → 75（#64 / 2026-12-12）：接口层、界面会话、Mod 库与激活、下载与组件、诊断与崩溃、
#: 启动与覆盖层与面板都搬完了。剩下的 75 处分在 misc 工具模块（GitHub 请求、热重载、
#: Mod 备份、压缩包检查、桌面迁移、时长格式化等），下一轮按同样判据收口 ——
#: 一次批量机械替换在这些文件上会踩到多行 f-string，改坏了比留着重。
MAX_PENDING = 75

CJK = ("\u4e00", "\u9fff")
MESSAGE_KEYS = {
    "message", "msg", "reason", "hint", "note", "error",
    "detail", "warning", "unsupported_reason", "title",
}
LOG_HINTS = ("log", "logger", "print", "warning", "warn", "error", "info",
             "debug", "critical", "exception", "trace")


def _has_cjk(text: str) -> bool:
    return any(CJK[0] <= ch <= CJK[1] for ch in text)


def _docstrings(tree: ast.AST) -> set[int]:
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", None)
            if (body and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                found.add(id(body[0].value))
    return found


def _has_cjk_node(node: ast.AST) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Constant) and isinstance(child.value, str) and _has_cjk(child.value):
            return True
    return False


def _is_log_call(node: ast.Call) -> bool:
    name = getattr(node.func, "id", None) or getattr(node.func, "attr", None) or ""
    return any(hint in str(name).lower() for hint in LOG_HINTS)


def pending_sites() -> list[str]:
    """还没走 `msg()` 的提示文案出现点（文件:行）。"""
    sites: list[str] = []
    for path in sorted(BASE.rglob("*.py")):
        if "__pycache__" in path.parts or MESSAGES_DIR in path.parents:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # pragma: no cover - 语法错误由别的用例报
            continue
        docs = _docstrings(tree)
        parents: dict[int, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[id(child)] = node
        for node in ast.walk(tree):
            reason = ""
            if isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values):
                    if (isinstance(key, ast.Constant) and key.value in MESSAGE_KEYS
                            and _has_cjk_node(value)):
                        reason = f"字典键 {key.value}"
                        break
            elif isinstance(node, ast.Raise) and node.exc is not None and _has_cjk_node(node.exc):
                reason = "异常信息"
            elif isinstance(node, ast.Return) and node.value is not None:
                value = node.value
                if (isinstance(value, ast.Constant) and isinstance(value.value, str)
                        and _has_cjk(value.value)):
                    reason = "return 中文串"
                elif isinstance(value, ast.JoinedStr) and _has_cjk_node(value):
                    reason = "return f-string"
            if not reason:
                continue
            parent = parents.get(id(node))
            if isinstance(parent, ast.Call) and _is_log_call(parent):
                continue
            if isinstance(node, ast.Constant) and id(node) in docs:
                continue
            sites.append(f"{path.relative_to(ROOT).as_posix()}:{getattr(node, 'lineno', 0)}（{reason}）")
    return sites


def test_messages_package_is_pure_data():
    """文案包只许是数据：一个 import 都不要（否则分层会从这儿被撬开）。"""
    for path in sorted(MESSAGES_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                raise AssertionError(f"{path.name} 不该 import：{ast.unparse(node)}")
            if (isinstance(node, ast.ImportFrom) and path.name != "__init__.py"
                    and node.module != "__future__"):
                raise AssertionError(f"{path.name} 不该 import：{ast.unparse(node)}")


def test_no_new_hardcoded_user_copy():
    sites = pending_sites()
    assert len(sites) <= MAX_PENDING, (
        f"流程里又写了 {len(sites)} 处中文提示（上限 {MAX_PENDING}）。"
        f"新增的请挪进 endfieldmodcontroller/messages/ 并用 msg(\"键\")：\n"
        + "\n".join(sites[:20])
    )
