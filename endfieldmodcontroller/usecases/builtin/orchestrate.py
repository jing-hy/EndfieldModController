# SPDX-License-Identifier: AGPL-3.0-only
"""一键补齐的顺序（**这个顺序只写在这一处**）+ 失败项集中重试 + 状态归一。

用户 2026-10-01 要求：「下载一旦失败就停了，改成全部下载完之后如果有失败项，
就重试，3 次截止」—— 以前 `ensure_xxmi` 抛异常会让后面几个组件连试都不试。
重试次数上限在接口层常量（`dependencies.MAX_BATCH_RETRIES`），这里不另定一个数。
"""
from __future__ import annotations

from typing import Callable

from ...builtin import constants as _kd
from ...config import AppConfig
from ...messages import msg

from . import catalog as _catalog
from . import install as _install
from . import ports as _ports
from . import report as _report
from . import streamline as _streamline


def ensure_all(
    ports: _ports.Ports,
    config: AppConfig,
    progress: _ports.Progress = None,
    byte_progress: _ports.ByteProgress = None,
    log: Callable[[str], None] | None = None,
    *,
    force: bool = False,
) -> list[_catalog.BuiltinResult]:
    """安装四个内置组件（XXMI / XXMI-Libs / EFMI / Endfield Poser）。

    **单项失败不中断其它项，跑完后再对失败项重试（最多 3 次）。**
    用户 2026-10-01 要求：「下载一旦失败就停了，改成全部下载完之后如果有失败项，
    就重试，3 次截止」——以前 `ensure_xxmi` 抛异常会让后面两个组件连试都不试。
    """
    steps: list[tuple[str, Callable[..., _catalog.BuiltinResult], int]] = [
        ("XXMI", _install.ensure_xxmi, 0),
        ("XXMI-Libs", _install.ensure_xxmi_libs, 1),
        ("EFMI", _install.ensure_efmi, 2),
        ("EFF", _install.ensure_eff, 3),
        ("Poser", _install.ensure_poser, 4),
        # ★ Streamline 运行库（2026-10-06 加）：多帧生成解锁的 6x 需要
        #   `nvngx_dlssg.dll` 310.9.x + Streamline 2.14.1，而游戏自带的是 310.5.2 / 2.10.3。
        #   它只是**下载**（落 `runtime\\streamline\\`）；写进游戏目录由
        #   `deploy_streamline_libs()` 负责（先备份、可一键还原）。
        ("Streamline", _streamline.ensure_streamline, 5),
    ]
    total = len(steps)
    # ⚠️ `update_available` 也算"正常结束"（它是"等用户决定"，不是失败）——
    # 否则关掉自动更新时 `ensure_all` 会把每一项都当失败并重试 3 次（2026-10-03）。
    # `needs_install`（2026-10-05 加）：VC++ 运行库那条用的状态 —— 它是「等用户决定装不装」，
    # 跟 `update_available` 同性质，**不算失败**（不然会被重试 3 次）。
    ok_status = {"installed", "up_to_date", "skipped", "present", "update_available",
                 "needs_install"}
    if progress:
        progress(0, total, "builtin", "start")

    def worker(step: tuple[str, Callable[..., _catalog.BuiltinResult], int],
               attempt: int) -> _catalog.BuiltinResult:
        key, function, index = step
        if progress:
            progress(index, total, key, "start" if attempt == 0 else f"重试第 {attempt} 次")
        # ⚠️ **必须把 log 传下去**（2026-10-03）：下面这几个 `ensure_*` 会去
        # `install_archive`，而那里的 `log=log` 是用来把「尝试直连 / 换线路 X /
        # 重试」写进日志的 —— 不传的话那些行全都消失，用户看到的就是
        # "卡了十几分钟、日志停在 checking"。
        # force=True（用户显式点「一键更新全部组件」）时让每个组件都不受
        # 「启动时自动更新」开关限制 —— 那是"启动时"的语义，不是"永远不许更新"。
        result = function(ports, config, progress, byte_progress, log=log, force=force)
        if not isinstance(result, _catalog.BuiltinResult):
            raise RuntimeError(msg("builtin.install_no_result", key=key))
        if str(result.status) not in ok_status:
            raise RuntimeError(result.message or msg(
                "builtin.install_failed", key=key, status=result.status))
        if progress:
            progress(index + 1, total, key, result.status)
        return result

    def on_retry(attempt: int,
                 pending: list[tuple[str, Callable[..., _catalog.BuiltinResult], int]]) -> None:
        if progress:
            for key, _function, index in pending:
                progress(index, total, key,
                         f"重试第 {attempt}/{ports.batches.retry_limit()} 次")

    outcomes, _pending = ports.batches.run_with_retry(steps, worker, on_retry=on_retry)
    results: list[_catalog.BuiltinResult] = []
    for index, (key, _function, _i) in enumerate(steps):
        kind, payload = outcomes[index]
        if kind == "ok":
            results.append(payload)
        else:
            results.append(_catalog.BuiltinResult(key=key, status="error", message=str(payload)))
    # VC++ 运行库（2026-10-05 加）：**它不是我们的组件**（得跑微软官方安装器，不是解压包），
    # 所以不进 `steps` —— 免得被上面那套"下载失败就重试 3 次"的逻辑折腾；只在结果里**补一条**。
    # 前端看到 `status == "needs_install"` 就弹「安装 / 跳过（建议安装）」。
    try:
        results.append(_report.vc_runtime_result(ports))
    except Exception as exc:  # noqa: BLE001
        results.append(_catalog.BuiltinResult(key=_kd.VC_RUNTIME_KEY, status="present",
                                              message=f"检查跳过：{exc}"))
    if progress:
        progress(total, total, "builtin", "complete")
    return results
