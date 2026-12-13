# SPDX-License-Identifier: AGPL-3.0-only
"""诊断包：**唯一编排** —— 采集清单 → 各段摘要 → 打包 zip。

⚠️ 这个顺序只写在这一处。以前它和崩溃包各自拼一遍，于是"崩溃包里有的段、手动包里没有"
（2026-10-07 实测：手动包的 `environment.txt` 少了"设备与显卡"那一整段）。

⚠️ **2026-10-04 大幅扩充**（用户原话：「日志包尽量多塞东西，**不要老是判据不够**」）。
现在进来的是之前反复缺的判据：
  * `ReShade.log` —— **多候选**（它按 `RESHADE_BASE_PATH_OVERRIDE` 落在
    `runtime\\reshade\\`，只抓游戏目录等于整份丢失；issue #13 缺陷三）；
  * `Player.log` / `Player-prev.log` —— Unity 侧最后几句话（整份，不截尾）；
  * WER 报告（`Report.wer`）与 Unity / 官方崩溃目录里的文本日志；
  * `game-inventory.txt` —— 游戏目录清单 + **proxy 归属 / 原版备份在不在** + plugin 清单；
  * `environment.txt` —— 事件日志 / 反作弊服务 / 崩溃转储 / 游戏版本 / 相关进程；
  * `xxmi/Config.json`（**脱敏**）+ `XXMI Launcher Log.txt`（注入参数的一手记录）；
  * `plugin/` 下的文本（`sbm_log.txt`、`poser-install.json`…）与 `SecondaryMotion/**/*.json`；
  * **`capture-manifest.txt`** —— 每项"抓到没有、为什么没抓到、是不是本次运行写过的"。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import clocks
from .bundle_collect import (collect_addon_and_listings, collect_crash_evidence,
                             collect_diagnosis, collect_game_products,
                             collect_loader_and_player, collect_runtime_logs,
                             collect_state_files, collect_xxmi_and_dlss5)
from .bundle_summary import build_summary
from .collect import manifest_add, manifest_text, new_manifest
from .environment import collect_environment_report
from .events import log_event
from .inventory import game_dir_inventory_text
from .ports import Ports
from .postmortem import capture_windows_events, try_capture


def create_diagnostic_bundle(
    ports: Ports,
    config: Any,
    *,
    game_dir: Path | None = None,
    note: str = "manual",
    manifest: list[dict[str, Any]] | None = None,
) -> Path:
    """打一个诊断包（zip）：日志 + 上下文 + **采集清单**（不含游戏二进制）。"""
    capture_windows_events(ports, config)
    runtime = ports.paths.runtime_path(config)
    target_dir = ports.paths.logs_dir(config)
    ports.files.ensure_dir(target_dir)
    stamp = clocks.file_stamp()
    # ⚠️ 同秒两次导出的包不能互相覆盖（2026-10-04）：名字是秒级时间戳，
    # `zipfile` 打开同名文件会**合并/覆盖**上一次的内容。收敛到"同名就换一个"。
    out = ports.files.unique_sibling(target_dir / f"diagnostics-{stamp}.zip")
    if manifest is None:
        manifest = new_manifest()
    probes = try_capture(ports, config, "EFMI 路径", ports.files.efmi_probe_paths, config) or {}
    loader_dir = Path(probes["loader_dir"]) if probes.get("loader_dir") else runtime / "migoto"
    game_path = Path(game_dir) if game_dir is not None else None

    summary, inventory = build_summary(ports, config, game_path, note=note,
                                       runtime=runtime, loader_dir=loader_dir)

    # 游戏之外的现场（事件日志 / 反作弊服务 / 转储 / 版本 / 进程）——**一次 PowerShell 拿全**；
    # 拿不到也把原因写进 environment.txt 与采集清单（"抓不到"本身是判据：
    # 比如"没有 WER 记录"能说明进程不是自己崩的，而"采集失败"什么也说明不了）。
    env_text, env_error = collect_environment_report(ports, config, game_path)
    inventory_text = game_dir_inventory_text(ports, config, game_path)

    with ports.archives.open_archive(out) as archive:
        # ⚠️ 日志**第一个收**：后来任何一段采集抛异常，包会整个作废（用户拿到"导出失败"），
        #    而最缺不了的就是日志。2026-12-13 反馈"诊断包没生成"时，包里连 launch.log 都没有，
        #    只能再从用户的 %TEMP% 捞日志。
        collect_runtime_logs(ports, archive, config, manifest=manifest)
        collect_game_products(ports, archive, config, game_path, manifest=manifest)
        collect_addon_and_listings(ports, archive, config, game_path, manifest=manifest)
        collect_loader_and_player(ports, archive, config, loader_dir=loader_dir, manifest=manifest)
        collect_crash_evidence(ports, archive, config, manifest=manifest)
        collect_xxmi_and_dlss5(ports, archive, config, manifest=manifest)
        collect_state_files(ports, archive, config, manifest=manifest)
        collect_diagnosis(ports, archive, config, manifest=manifest)
        ports.archives.write_text(archive, "runtime-inventory.txt", inventory + "\n")
        ports.archives.write_text(archive, "game-inventory.txt", inventory_text)
        ports.archives.write_text(
            archive, "environment.txt",
            env_text + (f"\n[采集提示] {env_error}\n" if env_error else ""))
        manifest_add(manifest, arcname="environment.txt",
                     source="(事件日志/服务/转储/版本/进程)",
                     status="error" if env_error else "ok", note=env_error)
        text = manifest_text(manifest)
        ports.archives.write_text(archive, "capture-manifest.txt", text)
        rows = text.splitlines()
        overview = rows[2] if len(rows) > 2 else ""
        summary[1:1] = ["-- 采集清单（完整清单见 capture-manifest.txt）--",
                        overview,
                        "missing/error 表示**没抓到**（不是没有内容）；带「⚠ 上次运行留下的旧文件」的日志不能当本次现场用。"]
        ports.archives.write_text(archive, "summary.txt", "\n".join(summary) + "\n")

    log_event(ports, config, "诊断包已创建", category="diag", path=out, note=note,
              items=len(manifest),
              missing=sum(1 for item in manifest if item.get("status") == "missing"))
    return out
