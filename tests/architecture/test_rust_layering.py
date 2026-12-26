# SPDX-License-Identifier: AGPL-3.0-only
"""Rust 桌面壳（src-tauri）的整洁架构三条红线守护。

1. 领域层（`domain/`）不依赖文件系统 / 进程 / 网络 / Win32 FFI / infra / usecases；
2. 用例层（`usecases/`）不依赖 `crate::infra` / 文件系统 / 进程 / Win32 FFI；
3. 接口适配层（`infra/`）不反向依赖 `crate::usecases` / `crate::router`。
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src-tauri" / "src"


def _strip_comments_and_tests(text: str) -> str:
    """去掉 `#[cfg(test)] mod tests { ... }` 尾部与行注释，只检查生产代码。"""
    test_marker = text.find("#[cfg(test)]")
    if test_marker != -1:
        text = text[:test_marker]
    lines = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("//"):
            continue
        lines.append(line)
    return "\n".join(lines)


def _rs_files(subdir: str) -> list[Path]:
    folder = SRC / subdir
    if not folder.is_dir():
        return []
    return sorted(folder.rglob("*.rs"))


def _scan(subdir: str, patterns: list[tuple[str, str]]) -> list[str]:
    offenders: list[str] = []
    for path in _rs_files(subdir):
        code = _strip_comments_and_tests(path.read_text(encoding="utf-8"))
        rel = path.relative_to(SRC).as_posix()
        for label, regex in patterns:
            if re.search(regex, code):
                offenders.append(f"{rel}: {label}")
    return offenders


def test_rust_domain_has_no_os_or_outer_layer_deps():
    bad = _scan(
        "domain",
        [
            ("std::fs", r"\bstd::fs\b"),
            ("std::process", r"\bstd::process\b"),
            ("std::net", r"\bstd::net\b"),
            ('extern "system"', r'extern\s+"system"'),
            ("crate::infra", r"\bcrate::infra\b"),
            ("crate::usecases", r"\bcrate::usecases\b"),
            ("crate::router", r"\bcrate::router\b"),
        ],
    )
    assert not bad, "Rust 领域层违反零 OS / 单向依赖红线：\n  " + "\n  ".join(bad)


def test_rust_usecases_do_not_depend_on_infra_or_os():
    bad = _scan(
        "usecases",
        [
            ("std::fs", r"\bstd::fs\b"),
            ("std::process", r"\bstd::process\b"),
            ("std::net", r"\bstd::net\b"),
            ('extern "system"', r'extern\s+"system"'),
            ("crate::infra", r"\bcrate::infra\b"),
            ("crate::router", r"\bcrate::router\b"),
        ],
    )
    assert not bad, "Rust 用例层违反依赖倒置红线（只能依赖 domain 与端口 trait）：\n  " + "\n  ".join(bad)


def test_rust_infra_does_not_drive_usecases_or_router():
    bad = _scan(
        "infra",
        [
            ("crate::usecases", r"\bcrate::usecases\b"),
            ("crate::router", r"\bcrate::router\b"),
        ],
    )
    assert not bad, "Rust 接口层反向依赖了用例或路由层：\n  " + "\n  ".join(bad)
