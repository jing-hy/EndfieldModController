# SPDX-License-Identifier: AGPL-3.0-only
r"""面板协议键（addon 的 .cpp）与锁键不得相交（从 tests/launch/test_locked_hotkey.py 拆出）。

跨语言契约：一端是 Python 的 LOCKED_MOD_HOTKEY，另一端是 C++ addon 里硬编码的
VK_F13 + n（数字位）与 push_back(VK_F24)（提交键）。只能读 addon 源码来核对，
所以按测试分层规范住在 architecture/；锁键本身的纯逻辑断言留在 launch 组。
"""

import re
from pathlib import Path

from endfieldmodcontroller.core import LOCKED_MOD_HOTKEY

ROOT = Path(__file__).resolve().parents[2]
ADDON_CPP = ROOT / "reshade_addon" / "src" / "endfieldmodcontroller_addon.cpp"


def _panel_protocol_keys() -> set[str]:
    """从 addon 源码里读出面板协议实际使用的 VK 名（数字位 + 提交键）。

    解析两处：
    * `VK_F13 + (ch - '0')`  ⇒ 数字位 = F13..F13+9 = F13..F22
    * `g_pending_keys.push_back(VK_F24)` ⇒ 提交键
    解析不出来就跳过（不因为源码改写形态而误判）。
    """
    if not ADDON_CPP.is_file():
        return set()
    text = ADDON_CPP.read_text(encoding="utf-8", errors="replace")
    keys: set[str] = set()
    # 数字位起点
    m = re.search(r"VK_F(\d+)\s*\+\s*\(\s*ch\s*-\s*'0'\s*\)", text)
    if m:
        start = int(m.group(1))
        keys.update(f"VK_F{n}" for n in range(start, start + 10))
    # 显式 push_back 的键（提交键在这）
    for mm in re.finditer(r"push_back\(\s*VK_F(\d+)\s*\)", text):
        keys.add(f"VK_F{int(mm.group(1))}")
    return keys


def test_locked_key_never_collides_with_panel_protocol() -> None:
    """⭐ 核心回归：锁键不能是面板协议用到的任何键（否则一提交就全体切档）。"""
    protocol = _panel_protocol_keys()
    assert (protocol), "没能从 addon 源码里解析出面板协议键（解析器该更新了）"
    assert (LOCKED_MOD_HOTKEY not in protocol), (f"锁键 {LOCKED_MOD_HOTKEY} 与面板协议键 {sorted(protocol)} 撞了 —— "
                                 f"会让所有 Mod 一起响应面板操作")
