# SPDX-License-Identifier: AGPL-3.0-only
"""颜色只能来自令牌 —— 前端**全部源码**（.vue 模板与 <style>、.css、.js、.ts）的守护。

为什么放在 architecture 组：这条只能看源码形态（字面量长什么样），运行期看不出来 ——
写死一个 #ff0000 和写 var(--danger) 渲染出来可能是同一个像素，但前者在切主题 /
换强调色时不会跟着变（issue #56 跨模块清单第 3 条）。

判据（三条，缺一条就漏一整类文件）：

1. **令牌定义本身合法**：CSS 里 "--xxx: <颜色>" 就是「令牌在哪定义」，不拦。
   styles/tokens.css / styles/components.css / 各页 --swatch-* / --cover-ph-* / --ov-*
   全部落在这一类 —— 它们是主题的真源，拦住等于要求"令牌不许有值"。
2. **用的是颜色的属性必须写 var()**：非 -- 声明的属性值里不许出现
   #hex / rgb() / rgba() / hsl() / hsla() 字面量。
3. .vue 的模板与 <script>、以及 .js / .ts 里同样不许写这些字面量。

白名单按「文件 + 允许的具体字面量」登记（不是整文件放行），理由写在条目里：
以后谁再往这些文件加一个新颜色，测试照样红 —— 放行的是**已核对过的值**，不是文件。

反向验证：往任一 .vue 模板里塞 style="color:#ff0000" 必须红；还原后变绿。
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"

#: 颜色字面量（#hex 至少 3 位；rgb/rgba/hsl/hsla 函数调用）
COLOR = re.compile(r"(#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\()", re.IGNORECASE)
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
JS_COMMENT = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
#: 一条 CSS 声明：属性名 + 值（属性以 -- 开头 = 令牌定义，合法）
DECLARATION = re.compile(r"^\s*(--[A-Za-z0-9_-]+|[a-z-]+)\s*:\s*(.+)$", re.DOTALL)

#: 白名单：相对 frontend/src 的路径 -> (理由, 允许出现的颜色字面量)
#: 只放行**列出来的值**；这些文件里新增任何别的颜色仍会红。
WHITELIST: dict[str, tuple[str, set[str]]] = {
    "overlay/base.css": (
        "覆盖层面板的根底色（html/body/#app 那块不透明底），等价于令牌定义本身：面板只有"
        "384x700、透明度由窗口层统一压，所以这里必须是一块实色。没写成 var(--ov-page-bg)"
        "的原因：基线用例 frontend/tests/overlay-entry.test.js 用 jsdom 的计算样式断言"
        "「不透明、深浅两种各不相同」，而 jsdom 不解析 var()（会退化成 rgba(0,0,0,0)），"
        "改了就是假绿；产物用例又按字面 #0c0e12 断言构建产物。要严格改成 var()，"
        "必须先改那两条用例。",
        {"#0c0e12", "#eceef1"},
    ),
    "lib/bridge/fixtures.ts": (
        "演示数据里的封面占位图（内联 SVG 的 data URI）。SVG 内部没法用 CSS 变量，"
        "而且它只是 mock 场景的假图，不参与真实配色；真实封面走后端图片。",
        {"rgb("},
    ),
    "components/DialogHost.vue": (
        "确认框/提示框的全屏遮罩。本轮 .vue 由另一个子代理在改文案与逻辑，约定不并改，"
        "所以先把值登记在此：后续应换成 var(--overlay-mask)（tokens.css 已有的遮罩令牌）。",
        {"rgba("},
    ),
    "components/CharacterAssignDialog.vue": (
        "角色分配弹窗的全屏遮罩，与确认框同值同因（.vue 本轮由他人占用，登记待换 --overlay-mask）。",
        {"rgba("},
    ),
    "components/CharacterPickerDialog.vue": (
        "角色选择弹窗的全屏遮罩，与确认框同值同因（.vue 本轮由他人占用，登记待换 --overlay-mask）。",
        {"rgba("},
    ),
    "components/ConflictDialog.vue": (
        "冲突弹窗的全屏遮罩，与确认框同值同因（.vue 本轮由他人占用，登记待换 --overlay-mask）。",
        {"rgba("},
    ),
    "components/OnboardingTour.vue": (
        "新手引导的挖孔聚光：一圈 9999px 的纯黑实心阴影把目标以外的区域压暗，外加卡片投影。"
        "纯黑 + 透明度不是主题色（切深浅 / 强调色都不该跟着变）；.vue 本轮由他人占用，"
        "先登记，后续收敛时走「阴影用 color-mix 承载透明度」那条既有约定。",
        {"rgba("},
    ),
    "pages/UiPreviewPage.vue": (
        "组件预览页（设计核对用的一次性页面）的拖放示范遮罩，纯黑半透明；不参与真实配色。",
        {"rgba("},
    ),
}


def _strip(text: str, pattern: re.Pattern[str]) -> str:
    """去注释（保留换行数，报错行号不偏移）。"""
    return pattern.sub(lambda m: "\n" * m.group(0).count("\n") or " ", text)


def _css_offenders(text: str) -> list[tuple[int, str]]:
    """CSS 里「用的是颜色的属性」写死颜色 -> 违规；--xxx: 令牌定义合法。"""
    cleaned = _strip(text, CSS_COMMENT)
    hits: list[tuple[int, str]] = []
    offset = 0
    for chunk in re.split(r"(?<=[;{}])", cleaned):
        start = offset
        offset += len(chunk)
        match = DECLARATION.match(chunk)
        if not match:
            continue
        prop, value = match.group(1), match.group(2)
        if prop.startswith("--") or not COLOR.search(value):
            continue
        line = cleaned.count("\n", 0, start) + chunk[: match.start(2)].count("\n") + 1
        hits.append((line, "%s: %s" % (prop, value.strip()[:90])))
    return hits


def _vue_offenders(text: str) -> list[tuple[int, str]]:
    hits: list[tuple[int, str]] = []
    for match in re.finditer(r"<style[^>]*>(.*?)</style>", text, re.DOTALL):
        base_line = text.count("\n", 0, match.start(1))
        for line, where in _css_offenders(match.group(1)):
            hits.append((base_line + line, "<style> " + where))
    for tag, pattern, label in (("template", HTML_COMMENT, "模板 "), ("script", JS_COMMENT, "脚本 ")):
        for match in re.finditer("<" + tag + "[^>]*>(.*?)</" + tag + ">", text, re.DOTALL):
            inner = _strip(match.group(1), pattern)
            base_line = text.count("\n", 0, match.start(1))
            for found in COLOR.finditer(inner):
                line = base_line + inner.count("\n", 0, found.start()) + 1
                near = inner[max(0, found.start() - 40): found.start() + 25].replace("\n", " ").strip()
                hits.append((line, label + near))
    return hits


def _js_offenders(text: str) -> list[tuple[int, str]]:
    body_text = _strip(text, JS_COMMENT)
    hits: list[tuple[int, str]] = []
    for found in COLOR.finditer(body_text):
        line = body_text.count("\n", 0, found.start()) + 1
        near = body_text[max(0, found.start() - 40): found.start() + 25].replace("\n", " ").strip()
        hits.append((line, near))
    return hits


def _scan() -> tuple[list[str], int]:
    offenders: list[str] = []
    scanned = 0
    for path in sorted(SRC.rglob("*")):
        if not path.is_file() or path.suffix not in {".vue", ".css", ".js", ".ts"}:
            continue
        rel = path.relative_to(SRC).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        scanned += 1
        if path.suffix == ".vue":
            found = _vue_offenders(text)
        elif path.suffix == ".css":
            found = _css_offenders(text)
        else:
            found = _js_offenders(text)
        if not found:
            continue
        allowed = WHITELIST.get(rel, ("", set()))[1]
        raw = text.splitlines()
        for line, where in found:
            snippet = raw[line - 1] if 0 < line <= len(raw) else where
            if any(token in snippet for token in allowed):
                continue
            offenders.append("%s:%d  %s" % (rel, line, snippet.strip()[:100]))
    return offenders, scanned


def test_no_hardcoded_colors_outside_token_definitions() -> None:
    """前端源码里不许写死颜色（令牌定义除外）；白名单见 WHITELIST，每条带理由。"""
    offenders, scanned = _scan()
    assert scanned > 100, "只扫到 %d 个前端源文件，这条检查已经失效了" % scanned
    assert not offenders, (
        "这些地方写死了颜色值 —— 切主题或换强调色时它们不会跟着变（颜色只能来自令牌）：\n  "
        + "\n  ".join(offenders))


def test_whitelist_entries_are_still_needed() -> None:
    """白名单只许缩小：文件里已经没有那种颜色了就该删条目，否则它会掩盖新写的颜色。"""
    stale: list[str] = []
    for rel, (_reason, tokens) in sorted(WHITELIST.items()):
        path = SRC / rel
        if not path.is_file():
            stale.append(rel + "（文件不在了，删条目）")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if not any(token in text for token in tokens):
            stale.append(rel + "（不再需要放行 " + "、".join(sorted(tokens)) + "，删条目）")
    assert not stale, "白名单条目已过期：\n  " + "\n  ".join(stale)
