# SPDX-License-Identifier: AGPL-3.0-only
"""桥接类型不能过期、也不能只有方法名（2026-12-11 引入 TypeScript 基座；2026-12-12 补签名）。

前端调后端的 100 多个方法名全靠字符串；方法改名/删掉时，前端要等运行时才炸
（`api[e] is not a function`）。`frontend/src/lib/bridge/types.gen.ts` 由后端接口层生成，
这里钉住两条结构契约：

1. **生成物不过期** —— `python scripts/gen_bridge_types.py --check` 退出码 0
   （改了后端接口却没重新生成 ⇒ 本用例红）；
2. **签名覆盖全部方法** —— 每个出现在 `API_METHODS` 的方法，签名的键与参数/返回类型**必须**是
   有的（只生成名字、不生成签名 = 前端 `call()` 又退回 any，issue #56 第 2 条原地打转）。

真源是 `endfieldmodcontroller/api/mixins/*.py` 的公开方法（AST 解析，不 import 后端）。
生成命令：`python scripts/gen_bridge_types.py`。
"""
from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GENERATOR = ROOT / "scripts" / "gen_bridge_types.py"


def _load_generator():
    spec = importlib.util.spec_from_file_location("gen_bridge_types", GENERATOR)
    assert spec and spec.loader, f"加载不了 {GENERATOR}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _signature_keys(text: str) -> dict[str, str]:
    """生成物里 `ApiSignatureMap` 的 { 方法名 : 签名正文 }。"""
    block = text.split("export interface ApiSignatureMap {", 1)
    assert len(block) == 2, "生成物里没有 ApiSignatureMap：签名表丢了"
    body = block[1].split("\n}", 1)[0]
    # 参数里可能带 `| undefined` 与 `string[]`（方括号），所以只锚行首键名，不猜内容形态
    return dict(re.findall(r'^  "([a-z0-9_]+)": \{ (.+) \};$', body, re.M))


def test_generated_bridge_types_are_up_to_date() -> None:
    """生成物与后端接口层一致（--check 退出码 0，即前端拿到的是最新签名）。"""
    generator = _load_generator()
    expected = generator.render(generator.collect())
    actual = generator.OUT.read_text(encoding="utf-8")
    assert actual == expected, (
        "前端桥接类型过期了：先跑 `python scripts/gen_bridge_types.py` 再提交",
    )


def test_bridge_type_check_command_passes() -> None:
    """`--check` 必须退出 0（交付与 pre-push 的判据就是这条命令）。"""
    done = subprocess.run(  # noqa: S603 - 固定参数，不拼外部输入
        [sys.executable, str(GENERATOR), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    assert done.returncode == 0, f"桥接类型过期：{done.stdout}{done.stderr}"


def test_every_method_has_a_signature() -> None:
    """不许有方法只出现在 API_METHODS、却不在签名表里（那等于返回 unknown）。"""
    generator = _load_generator()
    groups = generator.collect()
    names = generator.method_names(groups)
    text = generator.render(groups)
    keys = _signature_keys(text)
    missing = [name for name in names if name not in keys]
    assert not missing, f"这些方法没有签名（前端 call() 只能拿到 unknown）：{missing}"
    assert set(keys) == set(names), f"签名表里有多余或缺失的方法：{sorted(set(keys) ^ set(names))}"


def test_bridge_method_names_are_non_empty_and_unique() -> None:
    generator = _load_generator()
    groups = generator.collect()
    names = [name for methods in groups.values() for name in methods]
    assert len(names) == len(set(names)), "同一个方法名出现在两个 mixin 里（接口层会互相遮蔽）"
    assert len(names) >= 150, f"只解析到 {len(names)} 个方法，接口层路径或形状变了？"


def test_annotation_mapping_stays_conservative() -> None:
    """映射口径：认得出的都映射，认不出的一律 unknown（不许猜，也不许收紧现有调用点）。"""
    generator = _load_generator()
    ts = generator._ts_type

    def mapped(annotation: str) -> str:
        return ts(ast.parse(annotation, mode="eval").body)

    assert mapped("str") == "string"
    assert mapped("bool") == "boolean"
    assert mapped("int") == "number"
    assert mapped("dict[str, Any]") == "Record<string, unknown>"
    assert mapped("list[str]") == "string[]"
    assert mapped("list[dict[str, Any]]") == "Record<string, unknown>[]"
    assert mapped("str | None") == "string | undefined"
    assert mapped("Optional[bool]") == "boolean | undefined"
    assert mapped("tuple") == "unknown[]"
    assert mapped("SomeUnknownThing") == "unknown"