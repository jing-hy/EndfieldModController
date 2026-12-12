#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""把后端接口层的公开方法【名与签名】生成成前端可用的 TypeScript 类型。

为什么要有它：前端 120 多个桥接调用点全靠字符串方法名，方法改名 / 删掉时
前端要等运行时才炸（api[e] is not a function）。这里把后端接口层当【唯一真源】：
  ① 方法名联合类型（API_METHODS / ApiMethod / API_METHODS_BY_GROUP）—— 写错名字编译期红；
  ② 每个方法的参数与返回（ApiSignatureMap / ApiArgs / ApiResult）—— 参数传错、把返回值当 any 用，编译期红。

真源取法：AST 解析 endfieldmodcontroller/api/mixins/*.py 里各 mixin 类的非下划线方法
（纯文本解析，不 import 后端，避免副作用）。

【保守原则】算不清就退成 unknown / 标成可选 —— 宁可少给类型，也不许让现有页面编译不过
（issue #56 第 2 条只要求"能推断的都有类型"，不是"全部严格"）。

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

#: Python 标量注解 → TS 类型（认不出的一律 unknown，不猜）
SCALARS = {
    "str": "string",
    "int": "number",
    "float": "number",
    "bool": "boolean",
    "None": "undefined",
    "Any": "unknown",
    "object": "unknown",
    "list": "unknown[]",
    "dict": "Record<string, unknown>",
    "set": "unknown[]",
    "tuple": "unknown[]",
}


def _name_of(node: ast.AST) -> str:
    """取注解里被引用的最后一个名字（str / Any / list / dict / Optional …）。"""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        # 前向引用（"Foo"）：按文本再走一次
        try:
            return _name_of(ast.parse(node.value, mode="eval").body)
        except SyntaxError:
            return ""
    return ""


def _ts_type(node: ast.expr | None) -> str:
    """Python 注解 → TS 类型；认不出来一律 unknown（不许报错、不许猜）。"""
    if node is None:
        return "unknown"
    if isinstance(node, ast.Subscript) and _name_of(node.value) in {"Optional", "Union"}:
        items = list(getattr(node.slice, "elts", [node.slice]))
        inner = [item for item in items if _name_of(item) != "None"]
        mapped = list(dict.fromkeys(_ts_type(item) for item in inner)) or ["unknown"]
        text = " | ".join(mapped)
        # Optional[X] 本身就隐含 None（没写进参数表），Union[X, None] 才是显式那个
        if _name_of(node.value) == "Optional" or any(_name_of(item) == "None" for item in items):
            if "undefined" not in text:
                text += " | undefined"
        return text
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        left = _ts_type(node.left)
        right = _ts_type(node.right)
        return left if left == right else f"{left} | {right}"
    if isinstance(node, ast.Subscript):
        head = _name_of(node.value)
        args = list(getattr(node.slice, "elts", [node.slice]))
        if head == "dict":
            keys = _ts_type(args[0]) if args else "string"
            values = _ts_type(args[1]) if len(args) > 1 else "unknown"
            return f"Record<string, {values}>" if keys == "string" else "Record<string, unknown>"
        if head in {"list", "set", "Sequence", "Iterable"}:
            return f"{_ts_type(args[0]) if args else 'unknown'}[]"
        if head == "tuple":
            return "unknown[]"
        return "unknown"
    if isinstance(node, ast.Constant) and node.value is None:
        return "undefined"
    return SCALARS.get(_name_of(node), "unknown")


def _params(func: ast.FunctionDef) -> list[tuple[str, str, bool]]:
    """[(名字, TS 类型, 是否可省)]，跳过 self；*args / **kwargs 一律退成可选。"""
    args = func.args
    rendered: list[tuple[str, str, bool]] = []
    total = len(args.args)
    defaulted = len(args.defaults)
    for index, arg in enumerate(args.args):
        if arg.arg == "self":
            continue
        rendered.append((arg.arg, _ts_type(arg.annotation), index >= total - defaulted))
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        rendered.append((arg.arg, _ts_type(arg.annotation), default is not None))
    if args.vararg is not None:
        rendered.append((f"...{args.vararg.arg}", f"{_ts_type(args.vararg.annotation)}[]", True))
    if args.kwarg is not None:
        rendered.append((f"...{args.kwarg.arg}", "Record<string, unknown>", True))
    return rendered


def _signature(func: ast.FunctionDef) -> dict:
    """一条方法的参数表与返回；可选参数之后的必选参数一并放宽（TS 元组规则）。"""
    items = _params(func)
    optional_after = False
    args: list[str] = []
    for name, ts_type, optional in items:
        optional_after = optional_after or optional
        args.append(f"{name}?: {ts_type}" if optional_after else f"{name}: {ts_type}")
    return {"args": args, "result": _ts_type(func.returns)}


def _collect_file(path: Path) -> dict[str, dict]:
    """{ 方法名 : 签名 }；同名重载取参数最多的那条（config 的 getter / setter 就是这样）。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: dict[str, dict] = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if not isinstance(item, ast.FunctionDef) or item.name.startswith("_"):
                continue
            signature = _signature(item)
            current = found.get(item.name)
            if current is None or len(signature["args"]) > len(current["args"]):
                found[item.name] = signature
    return found


def collect() -> dict[str, dict[str, dict]]:
    """{ 分组(文件名) : { 方法名 : {args, result} } }，组内有序、组间按文件名排序。"""
    groups: dict[str, dict[str, dict]] = {}
    for path in sorted(MIXINS.glob("*.py")):
        if path.name == "__init__.py":
            continue
        methods = _collect_file(path)
        if methods:
            groups[path.stem] = {name: methods[name] for name in sorted(methods)}
    return groups


def method_names(groups: dict[str, dict[str, dict]]) -> list[str]:
    """全部方法名（跨组去重、排序）。"""
    return sorted({name for methods in groups.values() for name in methods})


def render(groups: dict[str, dict[str, dict]]) -> str:
    """生成 types.gen.ts 全文（名 + 分组 + 签名表 + 两个索引类型）。"""
    names = method_names(groups)
    lines = [
        "// SPDX-License-Identifier: AGPL-3.0-only",
        "// ⚠️ 自动生成，勿手改：由 scripts/gen_bridge_types.py 从后端接口层生成。",
        "// 改了后端接口层就跑一次脚本；忘了跑会被 tests/architecture/test_bridge_types_sync.py 拦下。",
        "",
        f"/** 后端接口层的公开方法名（共 {len(names)} 个）。 */",
        "export const API_METHODS = [",
    ]
    lines += [f'  "{name}",' for name in names]
    lines += ["] as const;", "", "/** 合法桥接方法名。 */", "export type ApiMethod = (typeof API_METHODS)[number];", ""]
    lines += ["/** 按接口层分组（排查时看哪个 mixin 负责）。 */", "export const API_METHODS_BY_GROUP = {"]
    for group, methods in groups.items():
        lines.append(f'  "{group}": [')
        lines += [f'    "{name}",' for name in methods]
        lines.append("  ],")
    lines += ["} as const;", ""]
    lines += [
        "/**",
        " * 每个方法的实际参数与返回（由后端方法的类型注解映射而来）。",
        " *",
        " * 只做保守映射：后端写 dict[str, Any] 就是 Record<string, unknown>，",
        " * 写 Any / 没写注解就是 unknown —— 算不清的地方不编，也不收紧现有调用点。",
        " */",
        "export interface ApiSignatureMap {",
    ]
    for group, methods in groups.items():
        lines.append(f"  // ── {group} ──")
        for name, signature in methods.items():
            args = ", ".join(signature["args"])
            lines.append(f'  "{name}": {{ args: [{args}]; result: {signature["result"]} }};')
    lines += ["}", ""]
    lines += [
        "/** 方法 K 的参数表（call() 的实参按它检查）。 */",
        'export type ApiArgs<K extends ApiMethod> = ApiSignatureMap[K]["args"];',
        "",
        "/** 方法 K 的返回（call() 的返回值按它推断）。 */",
        'export type ApiResult<K extends ApiMethod> = ApiSignatureMap[K]["result"];',
        "",
    ]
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
    total = len(method_names(groups))
    signed = sum(len(methods) for methods in groups.values())

    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        if current != text:
            print(f"{OUT} 已过期：先跑 python scripts/gen_bridge_types.py", file=sys.stderr)
            return 1
        print(f"桥接类型是最新的（{total} 个方法 / {signed} 条签名）")
        return 0

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"已生成 {OUT}（{len(groups)} 组 / {total} 个方法 / {signed} 条签名）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
