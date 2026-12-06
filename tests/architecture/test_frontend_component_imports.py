# SPDX-License-Identifier: AGPL-3.0-only
"""结构契约：模板里引用的组件必须在本文件里 import（2026-10-03 事故的源码形态版）。

**为什么只能看源码形态**：挂载只能验证"这次渲染到的分支" —— 模板里 v-if 关着的弹窗/浮层
挂载时根本不渲染，漏 import 要等用户点开那一刻才炸。行为版（真挂载、看渲染结果）在
`frontend/tests/no-unresolved-components.test.js`，这一条负责一次扫完所有 .vue。

事故：`ModLibraryPage.vue` 的模板写着 `<CharacterAssignDialog ref="assignRef" />` 却从没 import
⇒ Vue 当成未知自定义元素：弹窗永不渲染，`assignRef.value` 是 DOM 元素，调 `openFor()` 抛
TypeError（被当场 catch 吞掉，用户只看到"点了没反应"）。`vite build` 对未解析组件静默跳过。

判据：模板里**带大写字母的标签**就是组件（原生标签一律小写），它必须在 `<script>` 里有个同名绑定
（默认导入 / 命名导入 / 本地声明）。注释先剥掉 —— 否则"在注释里提过这个名字"就能骗过它。
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"
TAG = re.compile(r"<([A-Z][A-Za-z0-9]*)")
COMMENT = re.compile(r"/\*.*?\*/|//[^\n]*", re.DOTALL)
#: Vue 内置组件：<script setup> 里本来就不需要 import。
BUILTIN = {"Transition", "TransitionGroup", "KeepAlive", "Teleport", "Suspense"}


def test_templates_only_reference_bound_components() -> None:
    """模板里的每个 PascalCase 标签都能在脚本里找到同名绑定。"""
    misses: list[str] = []
    scanned = 0
    for path in sorted(SRC.rglob("*.vue")):
        text = path.read_text(encoding="utf-8")
        if "<template>" not in text:
            continue
        scanned += 1
        script = COMMENT.sub("", text.partition("</script>")[0])
        template = text.rpartition("<template>")[2]
        for name in sorted(set(TAG.findall(template)) - BUILTIN):
            if not re.search(r"\b" + re.escape(name) + r"\b", script):
                misses.append("%s: %s" % (path.relative_to(SRC), name))
    assert scanned > 10, "只扫到 %d 个 .vue，这条检查已经失效了" % scanned
    assert not misses, (
        "模板用了没绑定的组件 —— Vue 会把它当未知自定义元素（页面什么都不渲染、"
        "ref 拿到的是 DOM 元素、调方法直接 TypeError）：\n  " + "\n  ".join(misses))
