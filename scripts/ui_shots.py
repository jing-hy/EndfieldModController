#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""给演示版前端批量截图：配色矩阵 × 页面状态 × 窗口尺寸。

用途：视觉评审（10 套配色都要能看）、每页改完的回归对照、交给 Sonnet 看图审。
前置（缺一条都跑不起来，脚本会直接说缺哪个）：
  1. 装 Node.js（≥18）加进 PATH，并在 frontend/ 里跑过一次依赖安装（演示版靠 vite 构建）；
  2. 跑 `python scripts/ui_demo_build.py` 产出 `_tmp/ui-demo/index.html`；
  3. 装截图引擎：`pip install playwright` 再 `python -m playwright install chromium`
     （浏览器是单独下载的，只装库不算装完）。
干净 clone 上这三步都要手动做 —— 它不进 requirements.txt，也不参与构建。

用法：
  python scripts/ui_shots.py                                  # 10 配色 × 默认列表 × 1180x800
  python scripts/ui_shots.py --states default,empty,characters,big,search
  python scripts/ui_shots.py --themes light/blue,dark/amber --sizes 1180x800,980x680
  python scripts/ui_shots.py --out _tmp/ui-shots/baseline

产物命名：`<state>--<base>--<accent>--<WxH>.png`；`_tmp/` 已 gitignore，不随仓库走。
"""
from __future__ import annotations

import argparse
import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:                     # 干净 clone 最常见的一步：库没装
    print("缺少截图引擎：先执行 pip install playwright，再执行 python -m playwright install chromium"
          "（浏览器要另外下载一次），然后重跑本脚本。", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HTML = ROOT / "_tmp" / "ui-demo" / "index.html"
DEFAULT_OUT = ROOT / "_tmp" / "ui-shots"

#: 底色 × 强调色（与 domain/theme.ts 的白名单一致；多一个少一个都会被守护测试抓到）
THEMES = [
    ("light", "blue"),
    ("light", "amber"),
    ("light", "cyan"),
    ("light", "violet"),
    ("light", "emerald"),
    ("dark", "blue"),
    ("dark", "amber"),
    ("dark", "cyan"),
    ("dark", "violet"),
    ("dark", "emerald"),
]

STATES = {
    "default": "",
    "empty": "&scenario=empty",
    "characters": "&scenario=characters",
    "big": "&scenario=big",
    "search": "",
    "failure": "&scenario=failure",
    # 启动页专用（默认夹具截不出「有日志 / 运行中 / 上次失败」这三个样子）
    # 有真实数据的场景（依赖清单 / 商城列表 / 下载队列）
    "rich": "&scenario=rich",
    "launch-running": "&scenario=launch-running",
    "launch-master": "&scenario=launch-master",
}

SEARCH_TEXT = "不存在的关键字"


class _SilentHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def serve(directory: Path):
    handler = functools.partial(_SilentHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def parse_themes(raw):
    if not raw:
        return THEMES
    pairs = []
    for item in raw.split(","):
        base, _, accent = item.strip().partition("/")
        if not base or not accent:
            raise SystemExit("--themes 需要 底色/强调色 形式，收到 %r" % (item,))
        pairs.append((base, accent))
    return pairs


def parse_sizes(raw):
    if not raw:
        return [(1180, 800)]
    sizes = []
    for item in raw.split(","):
        width, _, height = item.strip().partition("x")
        sizes.append((int(width), int(height)))
    return sizes


def shoot(html: Path, out: Path, states, themes, sizes, tabs=("",)) -> int:
    _, port = serve(html.parent)
    base_url = "http://127.0.0.1:%d/%s" % (port, html.name)
    out.mkdir(parents=True, exist_ok=True)
    written = 0
    shot_seq = 0
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as exc:        # noqa: BLE001 —— 只把"浏览器没装"翻译成人话
            print("截图引擎装好了，但浏览器还没下载：执行 python -m playwright install chromium"
                  " 后重跑本脚本。（原因：%s）" % exc, file=sys.stderr)
            raise SystemExit(2)
        for width, height in sizes:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            for tab in tabs:
                anchor = ("#" + tab) if tab else ""
                for state in states:
                    suffix = STATES[state]
                    for theme, accent in themes:
                        # ⚠️ 每张图都要换一个 query 值：只有 hash 不同的 URL 属于**同文档导航**，
                        #    浏览器不会重新加载 ⇒ 页面停在上一张的 tab 上（踩过：6 张图全是启动页）。
                        shot_seq += 1
                        url = "%s?theme=%s&accent=%s&_shot=%d%s%s" % (
                            base_url, theme, accent, shot_seq, suffix, anchor)
                        page.goto(url, wait_until="load")
                        page.wait_for_selector("[data-mc-current-tab]", timeout=25000)
                        # 搜索框只在 Mod 库页有；跨页批量截图时按页跳过，别让别的页超时
                        if state == "search" and not tab:
                            page.locator('input[placeholder*="搜索"]').first.fill(SEARCH_TEXT)
                        page.wait_for_timeout(700)
                        prefix = ("%s--" % tab) if tab else ""
                        name = "%s%s--%s--%s--%dx%d.png" % (prefix, state, theme, accent, width, height)
                        page.screenshot(path=str(out / name))
                        written += 1
            page.close()
        browser.close()
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="演示版前端批量截图")
    parser.add_argument("--html", default=str(DEFAULT_HTML), help="演示版单文件产物")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="截图输出目录")
    parser.add_argument("--states", default="default", help="逗号分隔：default,empty,characters,big,search,failure")
    parser.add_argument("--themes", default=None, help="逗号分隔：light/blue,dark/amber …（默认 10 套全跑）")
    parser.add_argument("--sizes", default=None, help="逗号分隔：1180x800,980x680")
    parser.add_argument("--tabs", default=None,
                        help="逗号分隔的页签深链：store,launch,downloads,dependencies,assist（默认只截 Mod 库；"
                             "settings 会打开设置浮窗）")
    args = parser.parse_args()

    html = Path(args.html)
    if not html.is_file():
        print("找不到 %s：先跑 python scripts/ui_demo_build.py" % html, file=sys.stderr)
        return 2
    states = [s.strip() for s in args.states.split(",") if s.strip()]
    unknown = [s for s in states if s not in STATES]
    if unknown:
        print("未知状态：%s（可选：%s）" % (unknown, ", ".join(STATES)), file=sys.stderr)
        return 2

    tabs = [t.strip() for t in args.tabs.split(",") if t.strip()] if args.tabs else [""]
    out = Path(args.out)
    written = shoot(html, out, states, parse_themes(args.themes), parse_sizes(args.sizes), tabs)
    print("OK：%d 张截图 → %s" % (written, out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
