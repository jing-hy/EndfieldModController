# SPDX-License-Identifier: AGPL-3.0-only
"""整洁架构的三条红线 + 「端口由领域定、接口实现、组合根注入」（2026-12-06 定）。

这不是风格检查，是**分层被踩穿就会红**的守护（`emc-feature-dev` §1）：

1. **领域不摸 OS**：`usecases/` 里不出现 `import os / subprocess / winreg / urllib`；
   ——否则"这次要不要做"的判断从此离不开本机环境，单测就再也写不成纯函数。
2. **依赖只能朝一个方向**：`usecases/` 不 import `launch / adapters / api`；
   `adapters/` 不 import `usecases`。反过来的那一行 = 领域被接口牵着走。
3. **编排唯一**：`launch/sequence.py` 只剩组合根 —— 不 import `procs / spawn / fs`，
   也不直接碰 `os`；顺序只写在 `usecases/bootstrap.py`。
4. **端口由领域声明、接口实现**：`usecases/ports.py` 的每个 Protocol 的方法，
   `adapters/launch_ports.py` 的对应 `*Adapter` 必须全部实现（少一个运行时就是
   AttributeError，而且是在启动链路中途才炸）。
5. **组合根真的注入了**：`build_ports()` 造出来的对象对每个端口方法都存在。

⚠️ 判据只看**真实文件与 AST**，不看结构树。
"""
from __future__ import annotations

import ast
from pathlib import Path

PKG = Path(__file__).resolve().parents[2] / "endfieldmodcontroller"
USECASES = PKG / "usecases"
ADAPTERS = PKG / "adapters"
SEQUENCE = PKG / "launch" / "sequence.py"

#: 领域层不许碰的模块（顶层名）。
FORBIDDEN_OS_MODULES = {"os", "subprocess", "winreg", "urllib"}
#: 用例层不许反向依赖的层（相对 import 的首段）。
FORBIDDEN_UPWARD = {"launch", "adapters", "api"}

#: 例外（2026-12-13）：「本次生效的 EFMI 是谁」只能有一份判据，它在
#: `usecases/config/staging.py`（配置域）。启动适配器需要它给 EFMI 打"提前加载"补丁，
#: 又不能反向依赖用例层 —— 所以它经 `adapters/config_ports.py` 拿一组**配置端口**，
#: 由用例层自己判。这不是"接口驱动用例"：适配器没有 import 任何用例逻辑，
#: 只是把端口实现交给领域（`config.py` 的组合根同样做法）。
#: ⚠️ 只许这一处，且只许 `config_ports`（配置域端口）；别的适配器再走这条路就说明
#: 判据该下沉到端口协议里。
_USECASE_PORT_IMPORTS_ALLOWED = {
    "adapters/launch_ports.py": {"config"},
}


def _py_files(directory: Path) -> list[Path]:
    return sorted(p for p in directory.rglob("*.py") if "__pycache__" not in p.parts)


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"))


def _imported_modules(tree: ast.Module) -> set[str]:
    """本文件 import 的**顶层模块名**（`import os` / `import os.path` / `from os import x` 都算 os）。"""
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def _relative_imports(tree: ast.Module) -> set[str]:
    """相对 import 的首段（`from ..launch import x` ⇒ launch）。"""
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1 and node.module:
            found.add(node.module.split(".")[0])
    return found


# ───────────────────────── ① 领域不摸 OS ─────────────────────────


def test_usecases_do_not_touch_os():
    """`usecases/` 里出现 `os / subprocess / winreg / urllib` = 领域被本机环境绑住了。"""
    offenders: list[str] = []
    for path in _py_files(USECASES):
        bad = _imported_modules(_tree(path)) & FORBIDDEN_OS_MODULES
        if bad:
            offenders.append(f"{path.relative_to(PKG).as_posix()}: {sorted(bad)}")
    assert not offenders, (
        "用例层出现了 OS 依赖（应当由端口提供能力）：\n  " + "\n  ".join(offenders))


# ───────────────────────── ② 依赖方向 ─────────────────────────

def test_usecases_do_not_import_upper_layers():
    """`usecases/` 不许 import `launch / adapters / api`（只能依赖自己声明的端口）。"""
    offenders: list[str] = []
    for path in _py_files(USECASES):
        bad = _relative_imports(_tree(path)) & FORBIDDEN_UPWARD
        if bad:
            offenders.append(f"{path.relative_to(PKG).as_posix()}: {sorted(bad)}")
    assert not offenders, (
        "用例层反向依赖了外层（改用端口 Protocol）：\n  " + "\n  ".join(offenders))


def _usecases_imports(tree: ast.Module) -> set[str]:
    """这条路径 import 了 usecases 的哪些**子模块**（`from ..usecases.config import x` ⇒ config）。"""
    found: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.level < 1:
            continue
        parts = (node.module or "").split(".")
        if len(parts) > 1 and parts[0] == "usecases":
            found.add(parts[1])
    return found


def test_adapters_do_not_import_usecases():
    """`adapters/` 不许 import `usecases`（接口不驱动用例；Protocol 是结构化的，不需要认识它）。

    例外只有一处、而且只认"配置域"（见 `_USECASE_PORT_IMPORTS_ALLOWED`）：
    `launch_ports` 需要"本次生效的 EFMI 是谁"，那条判据在 `usecases/config/staging.py`；
    它同时经 `adapters/config_ports` 拿端口实现，不自己再写第二份判断。
    """
    offenders: list[str] = []
    for path in _py_files(ADAPTERS):
        allowed = _USECASE_PORT_IMPORTS_ALLOWED.get(path.relative_to(PKG).as_posix(), set())
        bad = _usecases_imports(_tree(path)) - allowed
        if bad:
            offenders.append(f"{path.relative_to(PKG).as_posix()}: {sorted(bad)}")
    assert not offenders, (
        "适配器反向依赖了用例层：\n  " + "\n  ".join(offenders))

# ───────────────────────── ②-b 崩溃取证的依赖方向 ─────────────────────────

PKG_CRASH_UC = PKG / "usecases" / "crash"


def test_crash_usecases_only_touch_crash_constants():
    """`usecases/crash/` 只许 import `crash.constants`（纯数据），其余一律走端口。

    与 `tests/test_crash_module_layout.py` 的分工：那边钉文件布局与端口实现，
    这里把「依赖方向」并进统一的 arch 测试，三条红线仍集中在一处看。
    """
    offenders: list[str] = []
    for path in _py_files(PKG_CRASH_UC):
        for node in ast.walk(_tree(path)):
            if not isinstance(node, ast.ImportFrom) or node.level < 1:
                continue
            module = node.module or ""
            names = {alias.name for alias in node.names}
            if module == "crash" and names <= {"constants"}:
                continue
            if module.startswith("crash"):
                offenders.append("%s -> %s" % (path.relative_to(PKG).as_posix(), module))
    assert not offenders, (
        "用例层 import 了接口层实现：\n  " + "\n  ".join(offenders))


# ───────────────────────── ③ 编排唯一 / 组合根够薄 ─────────────────────────

def test_sequence_is_only_a_composition_root():
    """`launch/sequence.py` 不许再直接调 `procs / spawn / fs`，也不许直接碰 `os`。"""
    tree = _tree(SEQUENCE)
    siblings: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module is None:
            siblings.update(alias.name for alias in node.names)
    bad = siblings & {"procs", "spawn", "fs"}
    assert not bad, f"组合根又直接调接口层原语了（顺序请写进 usecases/bootstrap.py）：{sorted(bad)}"
    assert "os" not in _imported_modules(tree), "组合根不该直接 import os"


# ───────────────────────── ④ 端口实现完整 ─────────────────────────

def _protocol_classes() -> dict[str, type]:
    from endfieldmodcontroller.usecases import ports as ports_module

    found: dict[str, type] = {}
    for name, value in vars(ports_module).items():
        if isinstance(value, type) and getattr(value, "_is_protocol", False):
            found[name] = value
    return found


def _methods(cls: type) -> set[str]:
    return {name for name, value in vars(cls).items()
            if not name.startswith("_") and callable(value)}


def test_every_port_method_is_implemented():
    """`ports.py` 声明的方法，`launch_ports.py` 的 `<Protocol>Adapter` 必须全部实现。"""
    from endfieldmodcontroller.adapters import launch_ports as adapters_module

    missing: list[str] = []
    checked = 0
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:            # `Ports` 只有属性注解，不是能力端口
            continue
        adapter = getattr(adapters_module, f"{name}Adapter", None)
        assert adapter is not None, f"没有 {name}Adapter 实现 {name} 端口"
        missing.extend(f"{name}.{item}" for item in sorted(wanted - _methods(adapter)))
        checked += 1
    assert checked >= 4, f"端口识别得太少（{checked} 个），检查 _is_protocol 判据"
    assert not missing, "端口方法没实现（运行时 AttributeError）：\n  " + "\n  ".join(missing)


def test_port_methods_hold_no_business_rules():
    """适配器方法体要**薄**：只允许"转发 + 形状适配"，不许出现编排痕迹。

    判据：方法体里不出现 `raise LaunchError` / `if ... auto_` 这类"决定做不做"的东西。
    这里只钉最容易回流的一类：**适配器里不许 import 用例层的异常并抛**。
    """
    tree = _tree(ADAPTERS / "launch_ports.py")
    names = [node.id for node in ast.walk(tree) if isinstance(node, ast.Name)]
    assert "LaunchError" not in names, "适配器不该抛领域异常（那是编排的判断）"


# ───────────────────────── ⑤ 组合根真的注入了 ─────────────────────────

def test_composition_root_injects_a_full_port_set():
    """`launch.sequence` 用的那组端口，必须对每个协议方法都存在。"""
    from endfieldmodcontroller.adapters.launch_ports import build_ports

    ports = build_ports()
    missing: list[str] = []
    for name, protocol in _protocol_classes().items():
        wanted = _methods(protocol)
        if not wanted:
            continue
        actual = getattr(ports, name.lower(), None)
        assert actual is not None, f"注入的端口集里没有 {name.lower()}"
        missing.extend(f"{name}.{item}" for item in sorted(wanted) if not hasattr(actual, item))
    assert not missing, "注入的端口缺方法：\n  " + "\n  ".join(missing)