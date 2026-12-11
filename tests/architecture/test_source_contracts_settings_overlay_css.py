# SPDX-License-Identifier: AGPL-3.0-only
"""设置浮窗的**纯样式结构契约**（行为测试覆盖不到的那部分）。

设置浮窗的行为已在 2026-12-06 改写成前端行为测试 frontend/tests/settings-dialog.test.js
（真挂载 SettingsDialog / SettingsPage，断言渲染、点击与 store 的联动）。

只有这一条做不到行为化，所以按测试分层规范住在 architecture/：
SFC 的 style 块在 vitest 里不注入（css:false），jsdom 也拿不到计算样式 ——
「浮层必须压在 DialogHost 下面」与「背景虚化」只能在**源码形态**上钉住。
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "frontend" / "src"


def test_settings_overlay_stays_below_dialog_host_and_blurs_backdrop() -> None:
    """设置浮层的层级必须低于 DialogHost，背景必须虚化（否则确认框被盖住 = 看着像没反应）。

    2026-12-12（设计稿落地）：浮窗样式从 SFC 的 <style scoped> 整份搬到
    `styles/pages/settings.css`（照设计稿），层级改为令牌 `--settings-z`。
    判据不变、只是查找位置跟着搬：虚化仍要在、层级仍必须是 40（< DialogHost 的 50）。
    """
    css = (SRC / "styles" / "pages" / "settings.css").read_text(encoding="utf-8")
    assert "backdrop-filter" in css and "blur(" in css, "设置浮窗背景没有虚化"
    z = re.search(r"--settings-z:\s*(\d+)\s*;", css)
    assert z and int(z.group(1)) == 40, (
        "设置浮层的 --settings-z 必须是 40 —— 必须低于 DialogHost(z-50)，否则「还原游戏本体」"
        "这类确认框会被它盖住，用户会以为按钮没反应")
    dialog = (SRC / "components" / "SettingsDialog.vue").read_text(encoding="utf-8")
    assert "settings-overlay" in dialog, "浮窗根节点不再用 .settings-overlay"

    # 被压在下面的那一层：DialogHost 用 Tailwind 的 z-50（模板里没有内联 z-index）
    host = (SRC / "components" / "DialogHost.vue").read_text(encoding="utf-8")
    assert "z-50" in host, "DialogHost 不再是最上层（z-50）—— 上面的 40 < 50 约束要重新核对"
