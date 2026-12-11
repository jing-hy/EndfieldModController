#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""把后端接口层的公开方法名生成成前端可用的 TypeScript 字面量类型。

为什么要有它：前端 120 多个桥接调用点全靠字符串方法名，方法改名 / 删掉时
前端要等运行时才炸（`api[e] is not a function`）。这里把后端接口层当**唯一真源**，
生成 `API_METHODS` 联合类型；前端 call() 只接受这些方法名，改名就编译期红。

真源取法：AST 解析 `endfieldmodcontroller/api/mixins/*.py` 里各 mixin 类的非下划线方法
（纯文本解析，不 import 后端，避免副作用）。

用法：python scripts/gen_bridge_types.py            # 写文件
      python scripts/gen_bridge_types.py --check    # 只校验是否过期（漂移守护用）
"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIXINS = ROOT / "endfieldmodcontroller" / "api" / "mixins"
OUT = ROOT / "frontend" / "src" / "lib" / "bridge" / "types.gen.ts"


def _public_methods(path: Path) -> list[str]:
    """取一个 mixin 文件里所有公开方法名（非下划线开头、非 dunder）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names: list[str] = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if not isinstance(item, ast.FunctionDef):
                continue
            name = item.name
            if name.startswith("_"):
                continue
            names.append(name)
    return names


def collect() -> dict[str, list[str]]:
    """{ 分组(文件名) : [方法名…] }，组内有序、组间按文件名排序。"""
    groups: dict[str, list[str]] = {}
    for path in sorted(MIXINS.glob("*.py")):
        if path.name == "__init__.py":
            continue
        methods = sorted(set(_public_methods(path)))
        if methods:
            groups[path.stem] = methods
    return groups


def render(groups: dict[str, list[str]]) -> str:
    all_methods = sorted({m for methods in groups.values() for m in methods})
    lines = [
        "// SPDX-License-Identifier: AGPL-3.0-only",
        "// ⚠️ 自动生成，勿手改：由 scripts/gen_bridge_types.py 从后端接口层生成。",
        "// 改了后端接口层就跑一次脚本；忘了跑会被 tests/architecture/test_bridge_types.py 拦下。",
        "",
        f"/** 后端接口层的公开方法名（共 {len(all_methods)} 个）。 */",
        "export const API_METHODS = [",
    ]
    lines += [f'  "{m}",' for m in all_methods]
    lines += ["] as const;", "", "/** 合法桥接方法名。 */", "export type ApiMethod = (typeof API_METHODS)[number];", ""]
    lines += ["/** 按接口层分组（排查时看哪个 mixin 负责）。 */", "export const API_METHODS_BY_GROUP = {"]
    for group, methods in groups.items():
        lines.append(f'  "{group}": [')
        lines += [f'    "{m}",' for m in methods]
        lines.append("  ],")
    lines += ["} as const;", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="生成前端桥接类型")
    parser.add_argument("--check", action="store_true", help="只校验是否过期，不写文件")
    args = parser.parse_args()

    groups = collect()
    if not groups:
        print(f"没在 {MIXINS} 里找到任何接口方法，路径或结构变了？", file=sys.stderr)
        return 2
    text = render(groups)
    total = len({m for methods in groups.values() for m in methods})

    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != text:
            print(f"{OUT} 已过期：先跑 python scripts/gen_bridge_types.py", file=sys.stderr)
            return 1
        print(f"桥接类型是最新的（{total} 个方法）")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"已生成 {OUT}（{len(groups)} 组 / {total} 个方法）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())