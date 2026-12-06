# SPDX-License-Identifier: AGPL-3.0-only
"""崩溃包：先放报告/建议，再逐类取证，最后打 zip 并返回前端要的形状。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import shutil
import time

from pathlib import Path
from typing import Any, Callable
from .. import edition
from ..config import AppConfig

from . import advice as _advice
from . import bundle_env as _bundle_env
from . import bundle_game as _bundle_game
from . import bundle_side as _bundle_side
from . import classify as _classify
from . import diag_files as _diag_files
from . import evidence as _evidence
from . import log as _log
from . import memory_forget as _memory_forget
from . import memory_store as _memory_store
from . import paths as _paths
from . import proven as _proven
from . import report_text as _report_text
from . import staging as _staging
from . import verdict as _verdict



def make_bundle(config: AppConfig, evidence: dict[str, Any] | None = None,
                *, log: Callable[[str], None] | None = None) -> dict[str, Any]:
    """把崩溃现场 + 控制器日志 + 终末地日志打成 zip，返回路径信息。"""
    ts = time.strftime("%Y%m%d-%H%M%S")
    from .. import fsutil

    # ⚠️ 同秒两次崩溃包不能互相覆盖（2026-10-04）：`mkdir(exist_ok=True)` + `make_archive`
    # 在同一个秒级名字上会**合并进上一次的目录/覆盖上一份 zip**（"验收发现两套实现同族
    # 只修一处"里的另一处 —— `game_clean.backup_and_clean` 早就防了这个）。
    bundle_dir = fsutil.unique_sibling(_paths.bundles_root(config) / f"crash-{ts}")
    bundle_dir.mkdir(parents=True, exist_ok=True)

    if evidence is None:
        evidence = _evidence.collect_evidence(config)

    # 崩溃后的建议（算一次，报告正文与前端弹窗共用）—— 见 `crash_advice`。
    advice = _advice.crash_advice(config, evidence)

    # ① 崩溃报告正文
    try:
        report_text = _report_text._render_report(evidence)
        if advice:
            # 建议也要落在报告里：用户把 zip 发出去、或自己翻日志时，
            # 一眼就该看到"下一步该做什么"，而不是只有一堆现场数据。
            report_text += ("\n" + "=" * 72 + "\n崩溃后的建议\n" + "=" * 72 + "\n"
                            + str(advice.get("title") or "") + "\n\n"
                            + str(advice.get("message") or "") + "\n")
        (bundle_dir / "controller-crash-report.log").write_text(report_text, encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        (bundle_dir / "controller-crash-report.log").write_text(f"报告生成失败: {exc}\n", encoding="utf-8")

    # ② 控制器自己的日志
    for path in sorted((config.runtime_path / "logs").glob("EndfieldModController-*.log")):
        try:
            shutil.copy2(path, bundle_dir / path.name)
        except OSError:
            pass

    # ③ 终末地自己的日志（关键：用户崩溃时最需要的）
    game_logs = _bundle_game.collect_game_logs(config, bundle_dir)

    # ④ 环境信息
    (bundle_dir / "environment.txt").write_text(_bundle_env._environment_text(config), encoding="utf-8")
    # 运行时组件清单（用户 2026-10-02 要求「一次抓全」）：文件名 / 字节 / sha256 / 是否偏离基线。
    # 之前缺了它，"崩溃那一刻装的是哪一版组件"根本无从回答 —— 2026-10-02 那天用户把 runtime
    # 整个删掉重下，旧现场连清单都没留下，崩因只能停在"配套损坏"这个类别上。
    if not edition.is_lite():
        # Lite 不含 ReShade / DLSS5 ⇒ 这份 runtime\dlss5 清单没有对象可列
        try:
            from .. import runtime_assets

            (bundle_dir / "runtime-inventory.txt").write_text(
                runtime_assets.inventory_text(config), encoding="utf-8"
            )
        except Exception as exc:  # noqa: BLE001
            (bundle_dir / "runtime-inventory.txt").write_text(
                f"（收集运行时清单失败：{exc}）", encoding="utf-8"
            )

    # ④-b DLSS5 现场 + 崩溃归因
    #   * `dlss5-feed.log` 是"神经渲染到底有没有出帧、卡在哪一步"的直接证据；
    #     2026-09-30 一个反馈的包里缺它，只能靠 addon 的 fileVersion 反推，绕了一大圈。
    #   * `cause.json` 让前端弹窗知道该走"Mod 冲突"那套文案，还是普通崩溃文案。
    import json as _json

    if not edition.is_lite():
        # Lite 没有 runtime\dlss5 这一套现场（why）
        try:
            dlss5_dir = Path(config.dlss5_path)
            for name in ("dlss5-feed.log", "dlss5-feed.cfg", "ReShade.ini", "ReShadePreset.ini"):
                src = dlss5_dir / name
                if src.is_file() and src.stat().st_size <= 8 * 1024 * 1024:
                    shutil.copy2(src, bundle_dir / name)
        except OSError:
            pass
    cause = evidence.get("cause") or _classify.classify_cause(config, evidence)
    try:
        (bundle_dir / "cause.json").write_text(
            _json.dumps(cause, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError):
        pass
    # ④-c **全量现场**（2026-10-01 用户要求「让日志包一次抓全所有数据，不要搞好几轮」）
    #   针对的正是反馈里那个"跑四十多秒就闪退"的形态 —— 以前只收静态快照 + Player.log 尾部，
    #   看不出这 40 秒里发生了什么。现在一次性收：运行时采样时间线、完整 Player.log、
    #   官方崩溃转储、Windows 事件、EFMI 配置与 Mod 清单、XXMI 日志与配置、ReShade.log。
    try:
        from .. import watchsample

        samples = watchsample.read_all(config)
        if samples:
            (bundle_dir / "watch-samples.jsonl").write_text(
                "\n".join(_json.dumps(s, ensure_ascii=False) for s in samples) + "\n", encoding="utf-8")
            (bundle_dir / "watch-samples.txt").write_text(
                "游戏进程运行时采样（每 5 秒一次）\n" + watchsample.summarise(samples), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    _bundle_game._collect_full_game_logs(config, bundle_dir)
    _bundle_game._collect_crash_dumps(config, bundle_dir)
    _bundle_game._collect_game_config(config, bundle_dir)
    # ④-d **注入现场时间线**（2026-10-05 用户要求「在一键启动最开始和 xxmi 拉起后和
    #     终末地启动后和终末地关闭和崩溃后都要收注入列表」）：五张照片连同
    #     "**进程里到底进了哪几个 DLL**"一起带走。只抓崩溃那一刻的话，"本来是对的、
    #     中途被改坏"和"一直都是这样"分不开 —— 而 `0xC0000135` 恰好有这两种来源。
    try:
        from .. import injecttrace

        entries = injecttrace.read_all(config)
        if entries:
            (bundle_dir / "injection-trace.jsonl").write_text(
                "\n".join(_json.dumps(item, ensure_ascii=False) for item in entries) + "\n",
                encoding="utf-8")
            (bundle_dir / "injection-trace.txt").write_text(
                injecttrace.render(entries), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    _diag_files.collect_diagnosis_files(config, bundle_dir, log=log)
    _bundle_side._collect_mods_tree(config, bundle_dir)
    _bundle_side._collect_event_log(config, bundle_dir, evidence.get("_started_at"))
    _bundle_side._collect_xxmi_log(config, bundle_dir)
    _bundle_env._collect_extra_evidence(config, bundle_dir)

    # 崩溃记忆：记下"这次崩的时候跑的是哪套 Mod"，一键启动前就能预警（用户 2026-09-30 要求）
    #
    # ⚠️ 判据改成看 `crashed`（2026-10-02 修）：以前是 `kind in {"crash", "mod_conflict"}`，
    #    而归因后来新增了 `gpu_compiler`（以及当时还有、现已删除的 `dlss5_nr_style`）——
    #    于是那两类崩溃**一条都没被记下来**（用户现场：12:53 那次崩完，
    #    `crash_memory.json` 里没有新条目）。
    #    "算不算一次崩溃"与"崩因是哪一类"是两件事，不该用后者当前者的开关。
    if cause.get("crashed") or str(cause.get("kind")) in {"crash", "mod_conflict"}:
        try:
            _memory_store.remember_crash(config, kind=str(cause.get("kind")),
                           detail=str(cause.get("detail") or ""), mods=_staging.staging_mods(config))
        except Exception:  # noqa: BLE001 —— 记忆写失败不该影响崩溃包本身
            pass
    elif _verdict.combo_succeeded(evidence):
        # 这次**确实跑通**了（没有崩溃转储，且正常退出或跑够久）⇒ 把记忆里匹配这套组合的旧记录移出。
        # 用户 2026-10-02 要求：「某一组之前报崩溃的，后面终末地成功启动没崩就从记忆里移出」——
        # 组合既然已经跑通，留着那条记忆只会让下次启动白弹一次"这套以前崩过"。
        try:
            cleared = _memory_forget.forget_crashes_for_combo(config)
            proven = _proven.record_proven_combo(config)
            if cleared or proven:
                detail = f"已移出 {len(cleared)} 条旧崩溃记忆" if cleared else ""
                if proven:
                    detail += ("；" if detail else "") + "这套组合已记为『能进』（以后不再报它的静态冲突）"
                _log._log(config, f"崩溃记忆: 这套组合这次跑通了 —— {detail}")
                if log:
                    log(f"崩溃记忆: 这套组合跑通了 —— {detail}")
        except Exception:  # noqa: BLE001 —— 清记忆/记台账失败不该影响崩溃包本身
            pass

    # ⑤ 打包
    # 名字直接取目录名（可能带 `-1` 之类去重后缀），别再用 `crash-{ts}` 拼一遍
    # （那会变成 `crash-crash-…`）。
    zip_path = _paths.bundles_root(config) / f"{bundle_dir.name}.zip"
    try:
        shutil.make_archive(str(zip_path.with_suffix("")), "zip", bundle_dir)
        ok_zip = zip_path.is_file()
    except Exception as exc:  # noqa: BLE001
        ok_zip = False
        zip_path = Path(f"(打包失败: {exc})")

    result = {
        "ok": True,
        "dir": str(bundle_dir),
        "zip": str(zip_path) if ok_zip else "",
        # ⚠️ 下面四个是**给前端弹窗补的别名**（2026-10-04 修前后端不匹配）：
        # `App.vue` 的崩溃弹窗读 `fresh.path / fresh.bundle / fresh.reason / fresh.mods`，
        # 而后端原先只给 `zip / dir / crashed / cause` ⇒ 弹窗里路径**恒显示
        # 「（路径读取失败）」**、点「打开诊断包」**什么都不打开**（违反"必须给出文件在哪"
        # 的准则），也看不到崩溃时启用了哪些 Mod。`reason` 用归因 kind（可能是
        # `exit_code=0` 的正常退出），前端不再无脑写死 `process_disappeared`。
        "path": str(zip_path) if ok_zip else str(bundle_dir),
        "bundle": str(bundle_dir),
        "reason": str((cause or {}).get("kind") or ""),
        "mods": _staging.staging_mods(config),
        "game_logs": game_logs,
        "crashed": _verdict.is_crash(evidence),
        "cause": cause,
        # 崩溃后的**下一步建议**（2026-10-05）：崩在图形/注入链那层时给
        # 「清空依赖并重新下载」这条路（前端弹窗据此多一个按钮）。空 dict = 这次没有具体建议。
        "advice": advice,
        "fault_modules": _advice.fault_modules(config, evidence),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _log._log(config, f"崩溃包已生成: {zip_path.name if ok_zip else bundle_dir.name}（含终末地日志 {len(game_logs)} 份）")
    if log:
        try:
            log(f"崩溃包: {result['zip'] or result['dir']}")
        except Exception:  # noqa: BLE001
            pass
    return result




def latest_bundle(config: AppConfig) -> dict[str, Any]:
    """最近一个崩溃包（供前端弹窗）。"""
    root = _paths.bundles_root(config)
    if not root.is_dir():
        return {}
    zips = sorted(root.glob("crash-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not zips:
        return {}
    latest = zips[0]
    cause: dict[str, Any] = {}
    cause_file = latest.with_suffix("") / "cause.json"
    if cause_file.is_file():
        import json as _json

        try:
            loaded = _json.loads(cause_file.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cause = loaded
        except (OSError, ValueError):
            cause = {}
    return {
        "zip": str(latest),
        "dir": str(latest.with_suffix("")),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(latest.stat().st_mtime)),
        "size_mb": round(latest.stat().st_size / 1048576, 2),
        "cause": cause,
    }
