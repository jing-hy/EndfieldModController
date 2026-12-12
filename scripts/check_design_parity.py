#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""设计稿与落地页的**类名一致性**检查（2026-12-12 定）。

为什么要有它：设计方（Sonnet）产出 design-ref/pages/<页>/components.css，落地方只接线、
不该另起一套类名与 DOM 结构。历史教训：五个页面各写一套，观感看着像、实际处处不一致。

设计稿已**归档**（2026-12-12 用户拍板）：全部页面落地完毕，稿子不再维护，搬到
`docs/archive/design-ref/`，只作为「当初设计成什么样」的参照与这套比对的输入；
它不在 `frontend/` 里，所以既不算前端构建输入、也不会进发布包。

判据（per page）：
  * 设计稿定义的类，落地必须用上（覆盖率 ≥ --threshold，默认 95%）；
  * 落地出现的类，必须在设计稿里定义过，或命中 --allow 白名单（布局/组件库/工具类）。
用法：
  python scripts/check_design_parity.py                    # 全部页面，报告
  python scripts/check_design_parity.py --page store       # 单页
  python scripts/check_design_parity.py --strict           # 不达标退出 1（给门禁）
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
#: 归档的设计稿（不在 frontend/ 下：它不参与构建，也不该让"改设计稿"触发产物重建）。
DESIGN = ROOT / "docs" / "archive" / "design-ref" / "pages"

TARGETS = {
    "launch": ["src/pages/LaunchPage.vue", "src/components/launch"],
    "store": ["src/pages/StorePage.vue", "src/components/store"],
    "settings": [
        "src/pages/SettingsPage.vue", "src/pages/AboutPage.vue",
        "src/components/SettingsDialog.vue", "src/components/settings",
    ],
    "deps": [
        "src/pages/DepsPage.vue", "src/pages/AssistPage.vue",
        "src/components/deps", "src/components/assist",
    ],
    "downloads": ["src/pages/DownloadsPage.vue", "src/components/ModDownloadCard.vue", "src/components/downloads"],
    "overlay": ["src/overlay"],
}

ALLOW = {
    "card", "card-head", "card-body", "card-badge", "btn", "btn-primary", "btn-secondary",
    "btn-ghost", "btn-danger", "btn-sm", "btn-mini", "badge", "badge-accent", "badge-success",
    "badge-warn", "badge-danger", "badge-muted", "switch", "switch-row", "switch-row-left",
    "switch-row-right", "switch-row-label", "switch-row-sub", "switch-state", "toggle", "toggle-track",
    "field", "empty-state", "empty-icon", "toolbar", "toolbar-status", "toolbar-search",
    "space-y-4", "space-y-0.5", "mt-3", "mb-2", "flex", "flex-col", "gap-1", "gap-4", "grid", "text-xs",
    "cursor-pointer", "is-on", "is-off", "active", "disabled", "busy", "danger", "warn", "muted",
    "clickable", "is-clickable", "z-50", "text-muted", "switch-row", "has-sub",
    # 共享组件内部结构（Switch / Btn / Badge / ProgressBar / ModDownloadCard 等渲染出来的）
    "switch-track", "switch-knob", "btn-label", "progress-bar", "progress-fill", "progress-track",
    # 启动页开关沿用主组件库的 .toggle/.toggle-track/.toggle-knob 结构
    # （styles/components.css 已定义、design-ref 的 preview.html 也这么写，
    #   只是设计稿 components.css 只补了 --pending 覆盖规则，没有重复定义 knob）
    "toggle-knob", "switch-divider",
    "mod-status-row", "mod-footer", "mod-meta", "mod-name", "nav-item", "page-title", "page-sub",
    "space-y-1", "space-y-2", "space-y-3", "gap-2", "gap-3", "mb-1", "mb-3", "mt-2", "mt-4", "w-full",
    # 空态通用类：定义在共享 styles/components.css；下载页设计稿 preview.html 区块 8 也直接用
    # （页面设计稿只放本页新增组件，不重复通用组件）。
    "empty-title", "empty-desc",
}

#: 误匹配噪音（注释/示例文本里出现的片段，不是真类名）
NOISE = {"css", "ts", "js", "html", "vue", "json", "py", "test", "style_overlay_window"}

CLASS_RE = re.compile(r'\.([a-zA-Z][a-zA-Z0-9_-]+)')


COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
#: 内联 SVG 的 data URI 里有 `http://www.w3.org/2000/svg` 这种网址，会被类名正则当成
#: `.w3` / `.org` 两个类 —— 假命中，整段 url(...) 先剥掉再取类名。
URL_RE = re.compile(r"url\([^)]*\)", re.DOTALL)


def _strip_comments(text: str) -> str:
    """去掉 CSS 注释与 url(...) 内容 —— 注释里举例写的 .xxx、网址里的 .w3 都不是设计契约。"""
    return URL_RE.sub("url()", COMMENT_RE.sub("", text))


#: 设计稿可在文件里声明「这些类本页不渲染」（例如对话框/Toast 由全局宿主渲染）：
#:      /* @no-render: dlg-overlay dlg dlg-title dlg-content dlg-footer */
#: 声明过的类不计入「设计契约」，落地不必用、也不判自造。
NO_RENDER_RE = re.compile(r"@no-render:\s*([^*\n]+)")


def _no_render(text: str) -> set:
    """收集**全部**声明（一个文件里可以按用途分几行写，例如探针下线与全局宿主各一行）。"""
    names: set[str] = set()
    for match in NO_RENDER_RE.finditer(text):
        names.update(match.group(1).split())
    return names


def design_classes(page: str) -> set:
    css = DESIGN / page / "components.css"
    if not css.is_file():
        return set()
    text = css.read_text(encoding="utf-8")
    exempt = _no_render(text)
    return set(CLASS_RE.findall(_strip_comments(text))) - NOISE - exempt


def _files(target: str) -> list:
    p = FRONTEND / target
    if p.is_file():
        return [p]
    if p.is_dir():
        return sorted(p.rglob("*.vue")) + sorted(p.rglob("*.css"))
    return []


def used_classes(page: str):
    used = set()
    files = []
    for target in TARGETS[page]:
        for f in _files(target):
            files.append(str(f.relative_to(FRONTEND)))
            text = f.read_text(encoding="utf-8")
            # 负向前瞻：:class 绑定里的 class= 不算静态类名
            for m in re.finditer(r'(?<!:)class="([^"]*)"', text):
                for c in m.group(1).split():
                    if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*", c):
                        used.add(c)
            for m in re.finditer(r':class="([^"]*)"', text):
                expr = m.group(1).strip()
                # :class="tone" —— 绑定变量，类名运行时才定，静态判不了，跳过
                if re.fullmatch(r"[a-zA-Z_$][a-zA-Z0-9_$]*", expr):
                    continue
                for c in re.findall(r"""['"]([a-zA-Z][a-zA-Z0-9_-]*)['"]""", expr):
                    if not c.endswith("-"):  # 'is-' + tone 这种动态拼接只取到半截，跳过
                        used.add(c)
            if f.suffix == ".css":
                # 样式文件里的选择器才算「用上」；注释里举例的类名不算（与 design_classes 同口径）
                used.update(CLASS_RE.findall(_strip_comments(text)))
    return used, files


def check(page: str, threshold: float) -> dict:
    design = {c for c in design_classes(page) if len(c) > 1}
    used, files = used_classes(page)
    if not design:
        return {"page": page, "ok": False, "reason": "设计稿 components.css 不存在", "files": files}
    missing = sorted(design - used)
    extra = sorted(c for c in (used - design) if c not in ALLOW)
    cover = (len(design) - len(missing)) / len(design)
    return {
        "page": page, "ok": cover >= threshold and not extra,
        "cover": cover, "missing": missing, "extra": extra, "files": files,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="设计稿与落地页的类名一致性检查")
    ap.add_argument("--page", action="append", default=[])
    ap.add_argument("--threshold", type=float, default=0.95)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    pages = args.page or list(TARGETS)
    bad = 0
    for page in pages:
        r = check(page, args.threshold)
        if "reason" in r:
            print("[" + page + "] " + r["reason"])
            bad += 1
            continue
        mark = "OK " if r["ok"] else "FAIL"
        print("[" + mark + "] " + page + ": 设计类覆盖率 "
              + format(r["cover"] * 100, ".0f") + "%"
              + "（未用 " + str(len(r["missing"])) + "，自造 " + str(len(r["extra"])) + "）")
        if r["missing"]:
            print("       设计稿有、落地没用: " + ", ".join(r["missing"][:24]))
        if r["extra"]:
            print("       落地自造: " + ", ".join(r["extra"][:24]))
        if not r["ok"]:
            bad += 1
    return 1 if (args.strict and bad) else 0


if __name__ == "__main__":
    raise SystemExit(main())
