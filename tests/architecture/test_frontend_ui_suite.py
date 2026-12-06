# SPDX-License-Identifier: AGPL-3.0-only
"""前端用例套件本身的守卫（2026-12-06 引入 vitest 时定）。

前端行为测试住在 `frontend/tests/*.test.js`（vitest + @vue/test-utils + jsdom），
与 pytest 各管一半：pytest 管后端与"产物"，vitest 管"渲染出来是什么"。

这里只钉三件容易悄悄坏掉的事：
1. 配置文件与 setup 还在（删了 vitest 就变成"没有前端用例"而没人发现）；
2. `package.json` 里 `test` 脚本还在（`run_tests.py` 全量时就是调它）；
3. `frontend/tests/` 里确实有用例文件（不是空目录）。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"


def test_vitest_config_and_setup_exist():
    assert (FRONTEND / "vitest.config.js").is_file(), "缺 vitest.config.js（前端用例的根配置）"
    assert (FRONTEND / "tests" / "setup.js").is_file(), "缺 tests/setup.js（jsdom 环境补丁）"


def test_package_json_has_a_test_script():
    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    script = (pkg.get("scripts") or {}).get("test") or ""
    assert "vitest" in script, f"package.json 的 test 脚本应跑 vitest，实际是 {script!r}"
    dev = pkg.get("devDependencies") or {}
    for dep in ("vitest", "@vue/test-utils", "jsdom"):
        assert dep in dev, f"devDependencies 缺 {dep}（clone 后跑不了前端用例）"


def test_frontend_suite_is_not_empty():
    files = sorted((FRONTEND / "tests").glob("*.test.js"))
    assert len(files) >= 3, f"frontend/tests 里只有 {len(files)} 个用例文件，像是被清空了"
