# SPDX-License-Identifier: AGPL-3.0-only
"""桥接类型不能过期（2026-12-11 引入 TypeScript 基座时定）。

前端调后端的 100 多个方法名全靠字符串；方法改名/删掉时，前端要等运行时才炸
（`api[e] is not a function`）。`frontend/src/lib/bridge/types.gen.ts` 由后端接口层生成，
这里钉住"生成物与后端一致"：改了后端接口却没重新生成 ⇒ 本用例红。

真源是 `endfieldmodcontroller/api/mixins/*.py` 的公开方法（AST 解析，不 import 后端）。
生成命令：`python scripts/gen_bridge_types.py`。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_generator():
    path = ROOT / "scripts" / "gen_bridge_types.py"
    spec = importlib.util.spec_from_file_location("gen_bridge_types", path)
    assert spec and spec.loader, f"加载不了 {path}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generated_bridge_types_are_up_to_date() -> None:
    generator = _load_generator()
    expected = generator.render(generator.collect())
    actual = generator.OUT.read_text(encoding="utf-8")
    assert actual == expected, (
        "前端桥接类型过期了：先跑 `python scripts/gen_bridge_types.py` 再提交",
    )


def test_bridge_method_names_are_non_empty_and_unique() -> None:
    generator = _load_generator()
    groups = generator.collect()
    names = [name for methods in groups.values() for name in methods]
    assert len(names) == len(set(names)), "同一个方法名出现在两个 mixin 里（接口层会互相遮蔽）"
    assert len(names) >= 150, f"只解析到 {len(names)} 个方法，接口层路径或形状变了？"
