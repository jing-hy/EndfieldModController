# SPDX-License-Identifier: AGPL-3.0-only
r"""改动 → 测试映射的守护（2026-12-12 补）。

`scripts/run_tests.py --changed` 靠 `GROUPS` 把"改了哪"翻成"跑哪些测试"。
那张表是手维护的，人一忘就静默漏跑 —— 本文件把"不许漏"变成测试：

1. 每个组都有 `tests/<组>/`（组名与目录必须一一对上，否则 --group 打错字才发现）；
2. `GROUPS` 里每条前缀都指向真实存在的文件/目录（删了模块却留着旧前缀 = 映射指向空）；
3. `tests/` 下每个测试组目录都在 `GROUPS` 里（新开一组却没人登记 ⇒ --changed 永远挑不到它）；
4. 每个源码顶层包至少被一个组覆盖（新增模块忘记登记 = 改它时不跑任何测试）；
5. 源码前缀与文档前缀不重叠（重叠会让"改了源码"被当成"只改文档"而放行）；
6. `API_MIXIN_GROUPS` 指向的组都真实存在（打错组名 = 静默退化成"跑全部"或 ID 不存在）；
7. `web/` 下随包的文件（兜底页 / 图标）与前端源码同组 —— 改它们要能挑出用例；
8. `--changed` 命中前端组时要额外跑 vitest（pytest 挑不到 `frontend/tests/*.js`，不跑 = 假绿）。

⚠️ 只看 AST/文件系统与映射表，不 import 被测业务代码。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.run_tests import (  # noqa: E402
    ALWAYS_WITH_SOURCE,
    API_MIXIN_GROUPS,
    DOC_PREFIXES,
    GROUPS,
    SOURCE_PREFIXES,
)

TESTS = ROOT / "tests"
SOURCE_ROOT = ROOT / "endfieldmodcontroller"
#: tests/ 下不是"测试组"的目录（不参与组映射）。
NON_GROUP_DIRS = {"support", "architecture"}
#: 不走 GROUPS 前缀、由 `groups_of` 按 mixin 名分派的包（下面有测试钉住这条特判真的生效）。
MIXIN_DISPATCHED = {"api"}


def _top_level_packages() -> set[str]:
    """源码顶层包/模块名（目录与 .py 都算）。"""
    names: set[str] = set()
    for item in SOURCE_ROOT.iterdir():
        if item.name.startswith("__") or item.name.startswith("."):
            continue
        if item.is_dir():
            names.add(item.name)
        elif item.suffix == ".py":
            names.add(item.stem)
    return names


def _tracked_source_packages() -> set[str]:
    """只算**已入库**的源码包：未提交的新目录归它自己的提交去登记映射。

    否则开发中途（新目录刚建、还没提交）会让这条守护先红一次，挡在别人的卡上。
    """
    try:
        done = subprocess.run(["git", "ls-files", "--", "endfieldmodcontroller"],
                              cwd=str(ROOT), capture_output=True, text=True,
                              encoding="utf-8", errors="replace")
    except OSError:
        return _top_level_packages()
    if done.returncode != 0 or not done.stdout.strip():
        return _top_level_packages()
    names: set[str] = set()
    for line in done.stdout.splitlines():
        rel = line.strip().replace("\\", "/")
        if not rel.startswith("endfieldmodcontroller/"):
            continue
        rest = rel[len("endfieldmodcontroller/"):]
        head, sep, _ = rest.partition("/")
        if not sep and not head.endswith(".py"):
            continue          # 顶层的数据/资源文件（*.json 等）不是模块
        if head.endswith(".py"):
            head = head[:-3]
        if head and not head.startswith("__"):
            names.add(head)
    return names


def _covered_packages() -> set[str]:
    """被某个组前缀覆盖到的顶层包名。"""
    covered: set[str] = set()
    for prefixes in GROUPS.values():
        for prefix in prefixes:
            if not prefix.startswith("endfieldmodcontroller/"):
                continue
            rest = prefix[len("endfieldmodcontroller/"):].strip("/")
            if not rest:
                continue
            head = rest.split("/")[0]
            if head.endswith(".py"):
                head = head[:-3]
            covered.add(head)
    return covered


def test_every_group_has_test_dir():
    """组名 → tests/<组>/ 必须存在（--group 打错字时才不会静默跑空）。"""
    missing = sorted(g for g in GROUPS if not (TESTS / g).is_dir())
    assert not missing, f"这些组没有 tests/ 目录：{missing}"
    assert (TESTS / ALWAYS_WITH_SOURCE).is_dir(), f"守护组 {ALWAYS_WITH_SOURCE} 缺目录"


def test_group_prefixes_exist():
    """GROUPS 里登记的每条前缀都要真实存在（删模块别留空前缀）。"""
    stale: list[str] = []
    for group, prefixes in GROUPS.items():
        for prefix in prefixes:
            target = ROOT / prefix
            if not target.exists():
                stale.append(f"{group}: {prefix}")
    assert not stale, "这些前缀指向的路径已不存在：\n  " + "\n  ".join(stale)


def test_every_test_dir_is_a_group():
    """tests/ 下的测试组目录都必须登记在 GROUPS 里（否则 --changed 永远挑不到）。"""
    dirs = {p.name for p in TESTS.iterdir()
            if p.is_dir() and p.name not in NON_GROUP_DIRS and not p.name.startswith("__")}
    unknown = sorted(dirs - set(GROUPS))
    assert not unknown, f"这些测试组没登记进 GROUPS（--changed 挑不到）：{unknown}"


def test_every_source_package_is_covered():
    """每个源码顶层包至少被一个组覆盖 —— 新增模块忘了登记，这里变红。"""
    uncovered = sorted(_tracked_source_packages() - _covered_packages() - MIXIN_DISPATCHED)
    assert not uncovered, (
        "这些源码顶层包没被任何组覆盖（改它们时 --changed 不会跑任何测试）："
        f"{uncovered} —— 在 scripts/run_tests.py 的 GROUPS 里补上"
    )


def test_api_mixin_dispatch_actually_works():
    """`api` 不走 GROUPS 前缀 —— 钉住它真的被 mixin 分派处理（不是白名单豁免）。"""
    from scripts.run_tests import groups_of

    assert groups_of("endfieldmodcontroller/api/mixins/launch.py") == {"launch"}
    assert groups_of("endfieldmodcontroller/api/__init__.py") == set(GROUPS)


def test_source_and_doc_prefixes_do_not_overlap():
    """源码前缀与文档前缀不得重叠（否则改源码会被当成只改文档放行）。"""
    overlaps = [s for s in SOURCE_PREFIXES if any(s.startswith(d) or d.startswith(s) for d in DOC_PREFIXES)]
    assert not overlaps, f"这些前缀同时被当作源码和文档：{overlaps}"


def test_web_shell_files_fall_into_frontend_group():
    """`web/` 下的兜底页与图标随包分发，改它们必须能挑出前端用例。"""
    from scripts.run_tests import groups_of

    for rel in ("web/index.html", "web/app.ico", "web/dist/index.html"):
        assert groups_of(rel) == {"frontend"}, f"{rel} 没落到前端组 —— 改它时 --changed 会假绿"


def test_ui_shell_group_covers_both_sources():
    """前端源码与 `web/` 产物都必须落进同一个组（main 靠这个组名决定跑 vitest）。"""
    from scripts.run_tests import groups_of

    assert groups_of("frontend/src/pages/StorePage.vue") == {"frontend"}
    assert groups_of("frontend/tests/store-page-filters.test.js") == {"frontend"}


def test_api_mixin_groups_are_valid():
    """接口层 mixin → 组的表里，组名都必须真实存在。"""
    unknown = sorted(set(API_MIXIN_GROUPS.values()) - set(GROUPS))
    assert not unknown, f"API_MIXIN_GROUPS 指向不存在的组：{unknown}"
