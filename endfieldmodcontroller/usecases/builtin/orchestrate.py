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
    ]
    if not ports.launcher.is_lite():
        # Streamline 仅完整版 DLSS/多帧生成需要，Lite 版跳过。
        steps.append(("Streamline", _streamline.ensure_streamline, 5))
    total = len(steps)
    # ⚠️ `update_available` 也算"正常结束"（它是"等用户决定"，不是失败）——
    # 否则关掉自动更新时 `ensure_all` 会把每一项都当失败并重试 3 次（2026-10-03）。
    # `needs_install`（2026-10-05 加）：VC++ 运行库那条用的状态 —— 它是「等用户决定装不装」，
    # 跟 `update_available` 同性质，**不算失败**（不然会被重试 3 次）。
    ok_status = {"installed", "up_to_date", "skipped", "present", "update_available",
                 "needs_install"}
    if progress:
        progress(0, total, "builtin", "start")

    # ── 阶段一：全检查（不发任何下载请求）────────────────────────────────────
    final_by_index: dict[int, _catalog.BuiltinResult] = {}
    to_download: list[tuple[str, Callable[..., _catalog.BuiltinResult], int]] = []
    for step in steps:
        key, function, index = step
        if progress:
            progress(index, total, key, "checking")
        try:
            checked = function(
                ports, config, progress, byte_progress, log=log, force=force, check_only=True
            )
        except Exception as exc:  # noqa: BLE001 —— 检查失败同样交阶段二重试
            if log:
                log(f"{key}: 检查失败（将重试）: {exc}")
            to_download.append(step)
            continue
        if isinstance(checked, _catalog.BuiltinResult) and checked.status == "pending_download":
            to_download.append(step)
        elif isinstance(checked, _catalog.BuiltinResult):
            final_by_index[index] = checked
            if progress:
                progress(index + 1, total, key, checked.status)
        else:
            to_download.append(step)

    if to_download:
        names = "、".join(s[0] for s in to_download)
        if log:
            log(f"检查完成：共 {len(to_download)} 项需要下载/更新（{names}）")
    else:
        if log:
            log("检查完成：所有内置组件均已是最新，无需下载")

    # ── 阶段二：统一开始下载（仅处理阶段一确认需要下载/更新的项）──────────────
    def worker(step: tuple[str, Callable[..., _catalog.BuiltinResult], int],
               attempt: int) -> _catalog.BuiltinResult:
        key, function, index = step
        # 重试文案已由 on_retry 统一带分母上报（重试第 N/M 次），这里只在首次开始时报 start
        if progress and attempt == 0:
            progress(index, total, key, "start")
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

    dl_outcomes: dict[int, tuple[str, object]] = {}
    if to_download:
        # XXMI 是 XXMI-Libs / EFMI 的前置依赖：若在待下载清单中必须先单独完成，
        # 避免 EFMI 并发进来找不到 XXMI 可执行文件而递归重下第二遍 58 MB。
        xxmi_batch = [s for s in to_download if s[0] == "XXMI"]
        rest_batch = [s for s in to_download if s[0] != "XXMI"]
        if xxmi_batch:
            raw_xxmi, _pending = ports.batches.run_with_retry(xxmi_batch, worker, on_retry=on_retry)
            for pos, (_key, _fn, orig_index) in enumerate(xxmi_batch):
                dl_outcomes[orig_index] = raw_xxmi[pos]
        if rest_batch:
            raw_outcomes, _pending = ports.batches.run_with_retry(rest_batch, worker, on_retry=on_retry)
            for pos, (_key, _fn, orig_index) in enumerate(rest_batch):
                dl_outcomes[orig_index] = raw_outcomes[pos]

    results: list[_catalog.BuiltinResult] = []
    for key, _function, orig_index in steps:
        if orig_index in final_by_index:
            results.append(final_by_index[orig_index])
            continue
        kind, payload = dl_outcomes.get(orig_index, ("err", "未执行"))
        if kind == "ok":
            results.append(payload)  # type: ignore[arg-type]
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
