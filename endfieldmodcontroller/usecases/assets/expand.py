# SPDX-License-Identifier: AGPL-3.0-only
"""**批量展开**：ensure_all —— 把所有随包资产里缺失的文件补上（同一进程内串行）。

本地没有 assets\\(用户只下了单文件 exe、没下资产包)时，会尝试从本仓库 Release
拉一次 assets-bundle.zip 再展开。

⚠️ 这个顺序是这个流程的**唯一一份**编排，别再在门面或接口层写第二份：
   ① 先搬走退役的旧 NR 引擎 → ② 清单里也剔掉退役条目 → ③ 缺组就去拉资产包（带重试）
   → ④ **普通资产批处理（真实展开）** → ⑤ **再按显卡架构落 NR 运行库**，
   但 NR 的结果**插在返回列表首位**（调用方按顺序渲染进度与结论）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from ...assets import constants as _kd
from ...assets.models import AssetResult, DlssnrChoice
from ...messages import msg

from . import bundle as _bundle
from . import dlssnr as _dlssnr
from . import install as _install
from . import ports as _ports
from . import retire as _retire
from . import sources as _sources


def ensure_all(
    ports: _ports.Ports,
    config: Any,
    *,
    progress: Any = None,
    log: _ports.Logger = None,
    force: bool = False,
    verify: bool = False,
    allow_fetch: bool = True,
) -> list[AssetResult]:
    """展开所有随包资产里缺失的文件（**同一进程内串行**）。已就位的直接跳过。

    ★ 串行化（2026-10-05 修）：一键启动会在 initialize.ensure_all 与
    ensure_injections 两条路径上各调一次，于是同一个 165 MB 资产被**并发展开两遍** ——
    加上当时临时文件用固定名，日志里就出现了
    「sha256 校验失败（得到 2d8b3e2f…，期望 e16bcf15…）」（反馈者 23:50 那份日志即现场）。
    加这把锁之后，第二次进来时文件已在位，直接走"已就位"快路径。

    锁由**组合根**提供（ports.concurrency.ensure_all_lock()）：进程内必须是同一把，
    所以它是接口层的一个单例，而不是每次调用新建。
    """
    # Lite 不含 ReShade：不展开、也不去 Release 拉资产包（进度分母那侧同样按 0 算）。
    if ports.environment.is_lite():
        return []
    with ports.concurrency.ensure_all_lock():
        return _ensure_all_locked(ports, config, progress=progress, log=log, force=force,
                                  verify=verify, allow_fetch=allow_fetch)


def _ensure_all_locked(
    ports: _ports.Ports,
    config: Any,
    *,
    progress: Any = None,
    log: _ports.Logger = None,
    force: bool = False,
    verify: bool = False,
    allow_fetch: bool = True,
) -> list[AssetResult]:
    """ensure_all 的实现体 —— **调用方必须已持有那把锁**（这里不再取，否则自死锁）。"""
    # ⚠️ **先搬走退役的旧 NR 引擎**（2026-10-06）：两个 neural addon 同装时两个都不工作。
    _retire.retire_stale_nr_addons(ports, config, log=log)

    # ⚠️⚠️ **清单里也要把它们排除掉**（2026-10-07 实测抓到）：见 sources.filter_retired()。
    _found_before_filter = _sources.manifest_entries(ports, config)
    found = _sources.filter_retired(_found_before_filter, log=log)
    # ⚠️ **判据不能只看 found 非空**（2026-10-12 修，反馈者现场 diagnostics-20261012-001019）：
    #    单文件 exe 里内嵌了 assets\\dlss5（三个 addon），found 因此非空 —— 而
    #    assets\\nvngx 与 shaders / textures 只在 assets-bundle.zip 里 ⇒
    #    缺的组永远补不上，用户那边就是「未安装 NR 运行时」+ DLSS5_Feed.fx 编译失败。
    #    现在只要**有任一组没有可用来源**就去拉一次资产包。
    missing_before = _sources.missing_asset_groups(ports, config)
    if (not found or missing_before) and allow_fetch:
        if missing_before:
            _ports.emit(log, "本地缺少资产组：" + "、".join(missing_before)
                             + "（这些文件只随 assets-bundle.zip 分发）—— 尝试从 Release 拉取")
        # 拉资产包是**网络下载**，失败要重试（用户 2026-10-01 要求「全部下载完之后如果
        # 有失败项，就重试，3 次截止」）。以前一次失败就直接报"找不到随包资产"，
        # 界面上看起来就是"完成，但有 1 项失败"。
        retries = ports.batches.max_retries()
        for attempt in range(retries + 1):
            if attempt:
                _ports.emit(log, f"资产包获取失败，重试第 {attempt}/{retries} 次 …")
            fetched = _bundle.fetch_bundle(ports, config, log=log, force=bool(attempt))
            done = False
            if fetched.get("changed"):
                found = _sources.manifest_entries(ports, config)
                # 展开成功**且不再缺组**才算补齐（只补上一组、另一组仍缺时继续重试）
                done = bool(found) and not _sources.missing_asset_groups(ports, config)
            if done:
                break
            if attempt >= retries:
                if fetched.get("message"):
                    _ports.emit(log, f"未能获取资产包：{fetched['message']}")
            else:
                ports.clock.sleep(1.5)
    if not found:
        return [AssetResult(
            "*", "missing_source",
            "找不到随包资产目录 assets\\nvngx、(assets\\dlss5)"
            "（源码/便携包不完整，或用的是旧版 Release）",
        )]

    # ⚠️ **DLSS5 运行库（含变体）不在这里逐个展开** —— 它由 ensure_dlssnr() 按本机
    # 显卡架构**只选一份**落成 nvngx_dlssnr.dll。这正是"任何受支持型号都走同一条链、
    # 耗时同量级"的前提（展开两份 = 白解压 165 MB）。过滤放在"确认资产目录存在"之后，
    # 否则只剩运行库条目时会被上面那句误判成"找不到随包资产"。
    found = [item for item in found if not _sources.is_dlssnr_entry(item)]

    def worker(item: tuple[str, Any, str, dict[str, Any]], attempt: int) -> AssetResult:
        group, root, name, entry = item
        if attempt:
            _ports.emit(log, f"重试展开资产 {name}（第 {attempt}/{ports.batches.max_retries()} 次）…")
        result = ports.packing.ensure_file(
            config, name, entry, root,
            group=group, progress=progress, log=log,
            force=force or bool(attempt), verify=verify,
        )
        # **缺失也要重试**（用户 2026-10-01 明确要求）—— 状态不是"已就位 / 已展开"就
        # 当作失败交给重试逻辑；缺失通常是分卷没解开或上次下载中断，force 重跑一次
        # 往往就补上了。只有重试完仍缺，才在结果里如实报"缺失"。
        status = str(getattr(result, "status", "") or "")
        if status not in ("present", "extracted"):
            raise RuntimeError(getattr(result, "message", "") or msg(
                "assets.expand_asset_status", name=name,
                status=status or msg("assets.status_missing")))
        return result

    # 单项失败不中断其它项，失败项再重试（与下载同一套策略）
    outcomes, _pending = ports.batches.run_with_retry(list(found), worker)
    results: list[AssetResult] = []
    # ② **普通资产批处理先跑完**（上面那行是真的在解压），**之后**才按显卡架构把运行库
    #    落好 —— 但结果**插在列表首位**（调用方按顺序渲染，运行库是"这次最关键的那一项"）。
    #    不支持的机器（A 卡 / 核显 / GTX）报 skipped 而不是"缺失"，避免制造噪音。
    try:
        choice = _dlssnr.select_dlssnr_variant(ports, config)
    except Exception as exc:  # noqa: BLE001 - 判不动就退回"不支持"，不拖垮整套展开
        choice = DlssnrChoice(sm=None, variant="", effective="", reason=f"判据异常: {exc}")
    if choice.sm is None:
        results.append(AssetResult(_kd.DLSSNR_TARGET, "skipped", choice.reason, group="nvngx"))
    else:
        try:
            # ⚠️⚠️ **不能写 force=force or bool(fixed_items)**（2026-10-07 实测抓到的真凶）。
            #    fixed_items = 清单里那两条 nvngx_dlssnr* 条目（official + sf）⇒ **恒非空**
            #    ⇒ 那个表达式**恒为 True** ⇒ **每一轮 ensure_all 都强制重解压 165 MB**。
            #    代价：本机实测单轮 4.6~4.8 秒，而同一次启动里 ensure_all 最多被调 **4 轮**
            #    （ensure_injections → integrity.repair → initialize → launch）⇒
            #    **累计约 19 秒**，那段时间主线程被占住，用户看到的是
            #    「刚启动时注入开关全是关的」「过很久才能打开」「DLSS5↔DLSS4 互斥超级慢」。
            #    而"按架构选对那一份 / 换卡或被整合包替换后自愈"这件事，
            #    ensure_dlssnr 内部的 installed_matches() **本来就做了**
            #    （marker 快路径 0 秒；marker 丢了才扫一次 fatbin，实测 0.1 秒）
            #    ⇒ 强制重解压纯属多余。
            #    force 仍然透传：依赖页「一键更新全部组件」传的就是 force=True，那时**要**真重解。
            results.append(_install.ensure_dlssnr(
                ports, config, log=log, progress=progress, force=force,
            ))
        except Exception as exc:  # noqa: BLE001
            results.append(AssetResult(
                _kd.DLSSNR_TARGET, "error", f"按显卡架构切换运行库失败: {exc}", group="nvngx"))
    for index, (_group, _root, name, _entry) in enumerate(found):
        kind, payload = outcomes[index]
        if kind == "ok":
            results.append(payload)
        else:
            results.append(AssetResult(name, "error", str(payload)))
    return results