# SPDX-License-Identifier: AGPL-3.0-only
"""一键装全部：**批量顺序只写在这里**（保序、单项失败不中断、失败项最后重试）。

用户 2026-10-01 要求：「下载一旦失败就停了，改成全部下载完之后如果有失败项，
就重试，3 次截止」—— 重试次数上限在接口层常量（`dependencies.MAX_BATCH_RETRIES`），
这里不另定一个数。
"""
from __future__ import annotations

from typing import Any, Callable

from ...config import AppConfig
from ...messages import msg

from . import catalog as _catalog
from . import install as _install
from . import ports as _ports
from . import state as _state

Logger = Callable[[str], None] | None


def ensure_all(ports: _ports.Ports, config: AppConfig, *, log: Logger = None,
               only_missing: bool = False, force: bool = False) -> list[dict[str, Any]]:
    """按顺序安装/更新所有在线组件。默认只补缺失的，不动已就位的。"""
    # Lite 不含 ReShade：没有任何一个组件要装 ⇒ 直接给空结果（进度分母那侧也按 0 算）。
    if ports.environment.is_lite():
        return []

    def work(component: _catalog.Component, attempt: int) -> dict[str, Any]:
        state = _state.component_state(ports, config, component)
        if only_missing and state["present"]:
            return {"key": component.key, "ok": True, "changed": False,
                    "message": msg("dlss5.already_present_skip"), "status": "跳过"}
        if log:
            log(f"处理组件 {component.display} …" if attempt == 0
                else f"重试组件 {component.display}（第 {attempt} 次）…")
        result = _install.install(ports, config, component.key, log=log, force=force)
        result["key"] = component.key
        result["status"] = ("已安装" if result.get("changed") else
                            ("已是最新" if result.get("ok") else "失败"))
        if not result.get("ok"):
            raise RuntimeError(str(result.get("message")
                                   or msg("dlss5.install_failed", key=component.key)))
        return result

    def on_retry(attempt: int, pending: list[Any]) -> None:
        if log:
            log(f"有 {len(pending)} 个组件失败，重试第 {attempt}/{ports.batches.retry_limit()} 次")

    outcomes, _pending = ports.batches.run_with_retry(
        list(_catalog.COMPONENTS), work, on_retry=on_retry)
    results: list[dict[str, Any]] = []
    for index, component in enumerate(_catalog.COMPONENTS):
        kind, payload = outcomes[index]
        if kind == "ok":
            results.append(payload)
        else:
            results.append({"key": component.key, "ok": False, "changed": False,
                            "message": str(payload), "status": "失败"})
    return results
