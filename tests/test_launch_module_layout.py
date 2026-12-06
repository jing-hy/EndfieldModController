# SPDX-License-Identifier: AGPL-3.0-only
"""一键启动（`launch/`）拆包后的**结构守护**（2026-12-06 拆包时定）。

拆包拿到的三条性质，靠这个测试一直钉住，防止悄悄长回去：

1. **一个文件一个模块、单文件有上限** —— 以前 `launcher.py` 4553 行、88 个定义，
   结构树上的"模块"只是行号区间，评审与单测都落不到文件上；
2. **依赖图无环 + 分层方向** —— entry（sequence）→ feature（注入/addon/ReShade）→
   primitive（进程/拉起/文件/状态/异常）。低层 import 高层就说明分层被踩穿了；
3. **门面导出与实现同步** —— `launcher.X` 是给 61 个调用方与 400+ 处测试用的兼容面，
   漏导出一个名字，运行时就是 AttributeError。

⚠️ 判据只看**真实文件与 AST**，不看结构树；结构树那边由 normify 的 validate 兜。
"""
from __future__ import annotations

import ast
from pathlib import Path

from endfieldmodcontroller import launcher

PKG = Path(__file__).resolve().parents[1] / "endfieldmodcontroller" / "launch"

#: 文件 → 层号（0 = 入口，越大越底层）。调用者层号必须 ≤ 被调者层号。
LAYERS = {
    "sequence": 0,
    "importers": 1,
    "safe_mode": 1,
    "addons": 1,
    "reshade_runtime": 1,
    "dlss5_targets": 1,
    "efmi_layout": 1,
    "efmi_globals": 1,
    "xxmi_config": 1,
    "procs": 2,
    "spawn": 2,
    "signing": 2,
    "fs": 2,
    "state": 2,
    "errors": 2,
}

MAX_LINES = 700


def _modules() -> dict[str, Path]:
    return {p.stem: p for p in sorted(PKG.glob("*.py")) if p.stem != "__init__"}


def _imports(path: Path) -> set[str]:
    """本文件对**同包兄弟模块**的 import（`from . import x as _x`）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            found.update(alias.name for alias in node.names)
    return found


def test_every_file_is_a_module():
    """结构树里那 15 个模块必须**都**是真实文件（拆包前有 10 个挤在一个文件里）。"""
    assert set(_modules()) == set(LAYERS), (
        f"launch/ 的文件与分层表对不上：多出 {set(_modules()) - set(LAYERS)}，"
        f"缺少 {set(LAYERS) - set(_modules())}")


def test_no_file_grows_back_into_a_monolith():
    """单文件行数上限 —— 超过就说明又有人在往一个文件里堆功能。"""
    too_big = {p.stem: len(p.read_text(encoding="utf-8").splitlines())
               for p in _modules().values()
               if len(p.read_text(encoding="utf-8").splitlines()) > MAX_LINES}
    assert not too_big, f"这些文件超过 {MAX_LINES} 行，应当继续拆分：{too_big}"


def test_dependency_graph_is_acyclic():
    """模块 import 图必须无环（有环就只能靠函数内延迟 import 绕，那等于没分层）。"""
    mods = _modules()
    graph = {name: _imports(path) for name, path in mods.items()}
    cycles: list[str] = []

    def walk(node: str, path: list[str], seen: set[str]) -> None:
        for nxt in graph.get(node, ()):  # type: ignore[union-attr]
            if nxt in path:
                cycles.append(" → ".join(path[path.index(nxt):] + [nxt]))
                continue
            if nxt in seen:
                continue
            seen.add(nxt)
            walk(nxt, path + [nxt], seen)

    for name in graph:
        walk(name, [name], {name})
    assert not cycles, "launch/ 里出现了循环依赖：\n  " + "\n  ".join(sorted(set(cycles)))


def test_nobody_imports_the_facade_back():
    """`launch/` 内部不许反向 import 门面 `launcher`（那样门面就成了实现的一部分）。"""
    offenders = [p.name for p in _modules().values()
                 if "launcher" in p.read_text(encoding="utf-8")
                 and "import launcher" in p.read_text(encoding="utf-8")]
    assert not offenders, f"这些实现文件反向引用了门面：{offenders}"


def test_layers_never_point_upward():
    """低层 import 高层 = 分层被踩穿（primitive 不该知道 sequence 的存在）。"""
    violations = []
    for name, path in _modules().items():
        for other in _imports(path):
            if LAYERS.get(name, 9) > LAYERS.get(other, 9):
                violations.append(f"{name}(L{LAYERS[name]}) → {other}(L{LAYERS[other]})")
    assert not violations, "分层方向被踩穿：\n  " + "\n  ".join(violations)


def test_facade_exports_every_implementation_name():
    """门面必须把每个实现名的**同一个对象**都导出来（调用方按 `launcher.X` 用）。"""
    exported = set(getattr(launcher, "__all__", []))
    missing = []
    for name, path in _modules().items():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name not in exported:
                    missing.append(f"{name}.{node.name}")
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, ast.Name) and target.id not in exported:
                        missing.append(f"{name}.{target.id}")
    assert not missing, f"门面漏导出（运行时 AttributeError）：{missing}"


def test_facade_objects_are_the_implementation_objects():
    """门面导出的是**同一个对象**（不是复制品），否则 patch 与状态共享都会失真。"""
    from endfieldmodcontroller.launch import addons, state
    assert launcher._append_log is state._append_log
    assert launcher.set_component_addons is addons.set_component_addons
