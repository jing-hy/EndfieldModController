# SPDX-License-Identifier: AGPL-3.0-only
"""落点安全判据：**只允许装到 Mod 库的 `_deps\\` 之内**（纯判断，有单测）。

2026-10-01 修：`library_root / spec.install_dir` 遇到绝对路径会**整体替换**左值
（pathlib 语义，实测 `Path("D:/library") / "C:/Users/x"` → `C:\\Users\\x`），
遇到 `..` 也会越界 —— 而下游紧接着就是 `shutil.rmtree(install_dir)`：
等于"清单里写一行绝对路径，点一次更新就递归删掉那个目录"。

三条拒绝**必须原样保留**：绝对路径 / 含 `..` / 落在库内但不在 `_deps` 之下。
"""
from __future__ import annotations

from pathlib import Path

from ...messages import msg

#: 允许写入的子目录（相对 Mod 库）。
DEPS_SUBDIR = "_deps"


def safe_install_dir(library_root: Path, raw: object) -> Path:
    """把清单里的 install_dir 限制在 Mod 库之内，返回解析后的绝对路径。

    2026-10-01 修：`library_root / spec.install_dir` 遇到绝对路径会**整体替换**左值
    （pathlib 语义，实测 `Path("D:/library") / "C:/Users/x"` → `C:\\Users\\x`），
    遇到 `..` 也会越界 —— 而下游紧接着就是 `shutil.rmtree(install_dir)`：
    等于"清单里写一行绝对路径，点一次更新就递归删掉那个目录"。
    """
    name = str(raw or "").strip()
    if not name:
        raise ValueError(msg("deps.install_dir_empty"))
    candidate = Path(name)
    if candidate.is_absolute() or candidate.drive or ".." in candidate.parts:
        raise ValueError(msg("deps.install_dir_unsafe_path", name=name))
    root = Path(library_root).resolve()
    resolved = (root / candidate).resolve()
    if resolved == root or not resolved.is_relative_to(root):
        raise ValueError(msg("deps.install_dir_outside_library", name=name))
    # **只允许装到库的 `_deps\\` 子目录里**（用户 2026-10-01 硬规则：「任何情况（除用户手动
    # 点击移出库外）都不要动用户的 mod 库」）。下游紧接着就是 `shutil.rmtree(install_dir)`：
    # 若清单里写一个普通 Mod 目录名（例如 `陈/夏日`），上面那条"必须在库内"根本挡不住，
    # 这一行就等于把用户放进库里的 Mod 删掉。依赖清单本来就是全部装 `_deps\\` 下
    # （见 dependencies.json），所以把可写范围收紧到那里既安全又不影响功能。
    deps_root = (root / DEPS_SUBDIR).resolve()
    if not resolved.is_relative_to(deps_root):
        raise ValueError(msg("deps.install_dir_not_under_deps", name=name))
    return resolved


def install_dir_looks_valid(ports, install_dir, required_file: str = "") -> bool:
    """上一次装的那份还在位吗（给了 `required_file` 就要求那个文件在）。

    「在不在」是**文件系统事实**，一律问 `ports.files`（#65：用例层只经端口碰文件系统）——
    判断（要不要装）留在这里，怎么看由接口层决定。
    """
    target = Path(install_dir)
    if not ports.files.is_dir(target):
        return False
    if required_file:
        return ports.files.is_file(target / required_file)
    return True