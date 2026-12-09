# SPDX-License-Identifier: AGPL-3.0-only
r"""自检报告模型：每项的**结果结构**（项、状态、证据、可修动作）。

一项自检的三种结局（与前端契约一一对应）：

* `ok=True`                   —— 就绪（`fixed=False`）或本轮被自动修好（`fixed=True`）；
* `ok=False, manual=True`      —— 要用户出手（进 `warnings`，也进 `pending`）；
* `ok=False, manual=False`     —— 修不动但也不需要用户做（保留在 `checks` 里）。

⚠️⚠️ `ok` 是**这个接口调通了**，不是"没有待处理项" —— 见 `to_dict` 里的证据链。
"""
from __future__ import annotations

from typing import Any


class Report:
    """一次自检的累积结果（路由：`add()` 一项、`action()` 一条自动修复）。"""

    def __init__(self) -> None:
        self.checks: list[dict[str, Any]] = []
        self.actions: list[str] = []
        self.warnings: list[str] = []

    def add(self, key: str, ok: bool, message: str, *, fixed: bool = False,
            manual: bool = False) -> None:
        self.checks.append({"key": key, "ok": ok, "fixed": fixed, "manual": manual,
                            "message": message})
        if not ok and manual:
            self.warnings.append(f"{key}: {message}")

    def action(self, text: str) -> None:
        self.actions.append(text)

    def to_dict(self) -> dict[str, Any]:
        pending = [c for c in self.checks if not c["ok"] and not c["fixed"]]
        return {
            # ⚠️⚠️ **`ok` 必须是"这个接口调通了"**（2026-10-04 修），不能是"没有待处理项"。
            #
            # 全项目约定 `{ok: bool}` = 调用成功/失败（前端 100+ 处 `r.ok === false` 都当失败
            # 处理）。这里原来写 `"ok": not pending` —— 只要有**一条**需要用户处理的自检项
            # （例如"未定位到游戏目录"），`SettingsPage.run()` 就先弹一个 danger toast
            # 「操作失败」，然后 `return` **把整份 checks/actions 丢掉**；`LaunchPage.run()`
            # 则弹「操作未完成」。结果：**自检功能除了全绿的理想情况之外等于不可用**
            # （用户看不到到底缺什么、也看不到已经自动修好了什么）。
            # "有没有待处理项"另有 `pending_count` / `pending` 表达。
            "ok": True,
            "success": True,
            "pending_count": len(pending),
            "checks": self.checks,
            "actions": self.actions,
            "warnings": self.warnings,
            "pending": pending,
        }
