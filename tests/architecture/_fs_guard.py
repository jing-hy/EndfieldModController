# SPDX-License-Identifier: AGPL-3.0-only
"""用例层「不直接碰文件系统」的共用判据（#56 在崩溃取证域落地，#65 推广到各域）。

为什么单独抽一个文件：每个域都有自己的 `test_<域>_module_layout.py`，判据必须**同一条**，
否则各域各写一份 AST 扫描，改一处漏一处 —— 正是这个红线要防的事。

判据：`usecases/<域>/**/*.py` 里不许出现
    `x.write_text(...)` / `x.read_text(...)` / `Path(...).mkdir()` / `x.iterdir()` /
    `x.glob(...)` / `x.unlink()` / `shutil.copy2(...)` 这类调用，
**除非**接收者是 `ports.*`（端口是领域自己声明、接口层实现的「怎么动手」）。
字符串的 `"a".replace("b", "c")` 不算 —— 参数是字符串字面量的一律跳过。
"""
from __future__ import annotations

import ast
from pathlib import Path

#: 用例层不许直接调用的方法名 —— **读写、建目录、列目录、打包复制，以及只读探测**
#: （`is_file` / `is_dir` / `exists` / `stat`）都算「怎么动手」。
#: 只读探测看似无害，但它同样是"领域自己伸到文件系统里"：换个存储形态（压缩包、
#: 远端清单、内存夹具）就得改领域代码，而这正是端口要挡住的事。
FORBIDDEN_FS_CALLS = frozenset({
    "write_text", "write_bytes", "read_text", "read_bytes",
    "mkdir", "iterdir", "glob", "rglob", "unlink", "rmdir",
    "open", "make_archive", "rmtree", "copy2", "copyfile", "copytree",
    "rename", "replace",
    "is_file", "is_dir", "exists", "stat",
})


def _is_string_replace(node: ast.Call) -> bool:
    """`"a".replace("b", "c")` 是字符串操作，不是 `os.replace` 那条搬运路径。"""
    return (node.func.attr == "replace" and bool(node.args)
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str))


def find_direct_fs_calls(directory: Path) -> list[str]:
    """返回该目录下直接碰文件系统的调用点（`文件名:行号 表达式`），按位置排序。"""
    offenders: list[str] = []
    for path in sorted(Path(directory).glob("*.py")):
        if path.name == "__init__.py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:  # 语法坏由全量语法检查兜，这里只判边界
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            name = node.func.attr
            if name not in FORBIDDEN_FS_CALLS:
                continue
            owner = ast.unparse(node.func.value)
            if owner.startswith("ports"):
                continue
            if _is_string_replace(node):
                continue
            offenders.append("%s:%d %s" % (path.name, node.lineno, ast.unparse(node)[:70]))
    return offenders


def assert_no_direct_fs_calls(directory: Path, label: str) -> None:
    """用例层只经端口碰文件系统 —— 直连读写 = 第二份实现（改一处漏一处）。"""
    offenders = find_direct_fs_calls(directory)
    assert not offenders, (
        "%s 的用例层绕过端口直接碰文件系统（应当加到该域 ports.py 并由 adapters 实现）：\n  "
        % label + "\n  ".join(offenders))
