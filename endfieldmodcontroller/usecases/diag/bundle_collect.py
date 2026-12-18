# SPDX-License-Identifier: AGPL-3.0-only
"""诊断包的**收包清单**：往 zip 里放什么、放哪里、每个条目怎么留痕。

⚠️ 与崩溃域的分工：这里决定"条目怎么取、怎么排版、怎么打包"，
**"这次算不算崩溃"在崩溃域**（它通过 `collect_diagnosis_files` 那份素材清单复用）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...diag.constants import ADDON_LOG_NAME, ZIP_ITEM_MAX_BYTES
from .collect import is_fresh, manifest_add
from .graphics import graphics_stack_report
from .ports import Ports
from .snapshot import is_reshade_artifact
from .summary_dirs import addon_duplicate_report, dir_listing

#: 进包的游戏目录文本产物（不收 dll/exe 本体）。
_GAME_TEXT_NAMES = ("ReShade.ini", "ReShade.log", "actions.tsv", "user_ini_path.txt",
                    "loader_debug.log", "d3d11_log.txt", "endfieldmodcontroller.addon.log",
                    # ⚠️ `modecontroller.addon.log` 才是面板 addon **真实**写的名字；
                    #    `panel_info.txt` 是它读的面板状态（2026-10-04 补：以前只找错名那个，
                    #    于是"面板为什么没加载"的一手证据每次都整份 missing）
                    ADDON_LOG_NAME, "panel_info.txt",
                    "d3dx.ini", "d3dx_user.ini", "inject_order.txt", "version.txt", "app.info")
#: plugin 目录下值得进包的后缀。
_PLUGIN_SUFFIXES = (".log", ".txt", ".json", ".ini", ".tsv")
#: loader 目录里的其它产物。
_LOADER_NAMES = ("mc_bootstrap.log", "mc_bootstrap.dll", "inject_order.txt", "actions.tsv",
                 "user_ini_path.txt", "endfieldmodcontroller.addon.log")
#: DLSS5 目录里固定要看的几份。
_DLSS5_NAMES = ("dlss5-feed.log", "dlss5-feed.cfg", "ReShade.ini", "ReShadePreset.ini",
                "ReShade.log", "panel_info.txt", "actions.tsv", "user_ini_path.txt")


def zip_tracked(ports: Ports, archive: Any, source: Path, arcname: str,
                manifest: list[dict[str, Any]] | None, *,
                max_bytes: int = ZIP_ITEM_MAX_BYTES, required: bool = False) -> None:
    """把 `source` 收进包 **并在采集清单里记一行结果**（找不到也记）。

    `required=True` = "这个文件本该在"（例如 `Player.log`、`sbm_log.txt`）——
    找不到时清单里会写明"本该存在却找不到"，而不是含糊的 missing。
    """
    source = Path(source)
    if not ports.files.is_file(source):
        manifest_add(manifest, arcname=arcname, source=source, status="missing",
                     note=("本该存在却找不到（这条请一并反馈）" if required else "按当前配置不存在"))
        return
    facts = ports.files.stat_of(source)
    if facts is None:
        manifest_add(manifest, arcname=arcname, source=source, status="error", note="读不到文件信息")
        return
    ports.archives.write_file(archive, source, arcname, max_bytes=max_bytes)
    note = "" if facts["size"] <= max_bytes else f"超过 {max_bytes:,} 字节，只收了尾部"
    manifest_add(manifest, arcname=arcname, source=source, status="ok", note=note,
                 size=facts["size"], mtime=facts["mtime"], fresh=is_fresh(facts["mtime"]))


def collect_runtime_logs(ports: Ports, archive: Any, config: Any, *, manifest: Any) -> None:
    """① 控制器自己的日志：`logs\\*.log` / `launch.log` / `logs\\*.txt`。"""
    target_dir = ports.paths.logs_dir(config)
    for path in ports.files.list_files(target_dir, "*.log"):
        ports.archives.write_file(archive, path, f"logs/{path.name}")
    ports.archives.write_file(archive, ports.paths.launch_log_path(config), "logs/launch.log")
    for path in ports.files.list_files(target_dir, "*.txt"):
        ports.archives.write_file(archive, path, f"logs/{path.name}")


def collect_game_products(ports: Ports, archive: Any, config: Any, game_path: Path | None,
                          *, manifest: Any) -> None:
    """① 游戏目录里的文本类产物（不收 dll/exe 本体）。"""
    if game_path is None:
        return
    lite = ports.observe.is_lite()
    # ⚠️ EFMI 走 loader 注入时，`d3dx.ini` / `d3dx_user.ini` 住在 **loader 目录**、
    #    游戏目录里本来就没有（2026-12-06 实测：诊断包把这两条标成"本该存在却找不到
    #    （这条请一并反馈）"，而 loader 那份 `efmi-d3dx.ini` 早就收进包里了 ——
    #    假警报会把反馈者引去查一个不存在的问题）。loader 目录有 d3dx.ini 就不再要求游戏目录有。
    loader_dir = ports.paths.loader_dir(config)
    loader_owns_d3dx = ports.files.is_file(loader_dir / "d3dx.ini")
    for name in _GAME_TEXT_NAMES:
        if lite and is_reshade_artifact(game_path / name):
            continue      # 轻量版不含 ReShade：ReShade.ini / addon 日志 / actions.tsv 等不进包
        zip_tracked(ports, archive, game_path / name, f"game/{name}", manifest,
                    required=(name in ("d3dx.ini", "d3dx_user.ini") and not loader_owns_d3dx))
    # ①a ReShade 日志的其它候选位置（**这就是 issue #13 缺陷三**：
    #     它按 `RESHADE_BASE_PATH_OVERRIDE` 落在 `runtime\\reshade\\`）
    for label, source in ports.files.reshade_log_candidates(config, game_path):
        if label == "game":
            continue                      # 上面那条已按原名收过
        zip_tracked(ports, archive, source, f"reshade/{label}-ReShade.log", manifest)
    # ①b plugin 目录下的文本（`sbm_log.txt` 是"插件到底起没起来"的一手材料）
    plugin = game_path / ports.observe.plugin_dir_name()
    if ports.files.is_dir(plugin):
        for entry in ports.files.entries(plugin):
            if entry.get("is_dir"):
                continue
            name = str(entry["name"])
            if Path(name).suffix.lower() not in _PLUGIN_SUFFIXES:
                continue
            zip_tracked(ports, archive, plugin / name, f"plugin/{name}", manifest,
                        required=name.lower() == "sbm_log.txt")
    # ①b2 **Poser 日志显式记一条（不存在也记）**
    #   2025-11-29 用户：「日志包收集不能强制要求所有都有日志，有可能有些功能没用过，
    #   只提示，但还是要生成日志包，并在日志包中记录」——而 ①b 只遍历**已经存在**的
    #   文件 ⇒ 没用过摆姿功能时，包里连"这条没采到"都没有，事后只能再问一轮。
    #   ⚠️ ①b 已经把 plugin 下**存在的** .log/.txt 全收过了 ⇒ 这里只在"没有这个文件"时
    #   补一条 missing，否则 zip 里会出现两条同名条目。
    poser_log = plugin / ports.observe.poser_log_name()
    if not ports.files.is_file(poser_log):
        zip_tracked(ports, archive, poser_log, f"plugin/{ports.observe.poser_log_name()}", manifest)
    eff_log = plugin / ports.observe.eff_log_name()
    if not ports.files.is_file(eff_log):
        zip_tracked(ports, archive, eff_log, f"plugin/{ports.observe.eff_log_name()}", manifest)
    # ①c SecondaryMotion 的 json（插件运行状态 / 角色数据 / 预设）
    secondary = game_path / "SecondaryMotion"
    if ports.files.is_dir(secondary):
        payloads = [p for p in ports.files.files_under(secondary) if Path(p).suffix.lower() == ".json"]
        for entry in payloads[:80]:
            try:
                rel = Path(entry).relative_to(secondary).as_posix()
            except ValueError:
                rel = Path(entry).name
            zip_tracked(ports, archive, entry, f"game/SecondaryMotion/{rel}", manifest,
                        max_bytes=2 * 1024 * 1024)
    # ①d **游戏自己的崩溃日志**（2026-10-04 加，反馈者 AST 那次暴露的缺口）。
    #     那次游戏退出码是 `0xC0000135 STATUS_DLL_NOT_FOUND`（"有 DLL 没加载起来"），
    #     而 Windows 侧**一条 WER 都没有**（被 TerminateProcess / 显式退出码结束不留事件）。
    #     游戏自带的 CrashSight（崩溃上报 SDK）是**唯一**可能指名道姓写出"崩在哪、
    #     缺什么"的现场 —— 而整份诊断包以前完全没采集它，判据因此断在这里。
    crashsight = game_path / "CrashSightLog"
    if ports.files.is_dir(crashsight):
        for entry in ports.files.files_under(crashsight)[:12]:
            try:
                rel = Path(entry).relative_to(crashsight).as_posix()
            except ValueError:
                rel = Path(entry).name
            zip_tracked(ports, archive, entry, f"game/CrashSightLog/{rel}", manifest,
                        max_bytes=2 * 1024 * 1024)
    # ①e 反作弊目录里的文本（ACE 的日志/配置）—— 判断"是不是被反作弊结束"的一手材料。
    anticheat = game_path / "AntiCheatExpert"
    if ports.files.is_dir(anticheat):
        ac_files = [p for p in ports.files.files_under(anticheat)
                    if Path(p).suffix.lower() in (".log", ".txt", ".json", ".ini", ".dat")]
        for entry in ac_files[:20]:
            try:
                rel = Path(entry).relative_to(anticheat).as_posix()
            except ValueError:
                rel = Path(entry).name
            zip_tracked(ports, archive, entry, f"game/AntiCheatExpert/{rel}", manifest,
                        max_bytes=1024 * 1024)
    # ①f **游戏 SDK 自己写的事件日志**（`sdklogs\\HGEventLog.log`，2026-10-05 补）。
    #     为什么必须有：反馈者那台（Intel Arc）游戏只活 20 秒、**一帧都没渲染**、
    #     Windows 侧一条 WER 都没有 —— 那种现场里唯一能回答"游戏到底走到哪一步
    #     才死的"就是游戏自己的 SDK 日志。
    sdklogs = game_path / "sdklogs"
    if ports.files.is_dir(sdklogs):
        for entry in ports.files.files_under(sdklogs)[:5]:
            try:
                rel = Path(entry).relative_to(sdklogs).as_posix()
            except ValueError:
                rel = Path(entry).name
            zip_tracked(ports, archive, entry, f"game/sdklogs/{rel}", manifest,
                        max_bytes=4 * 1024 * 1024)


def collect_addon_and_listings(ports: Ports, archive: Any, config: Any, game_path: Path | None,
                               *, manifest: Any) -> None:
    """①g 面板 addon 自己的日志（多候选）+ **目录枚举**（`dir-listings.txt`）。"""
    lite = ports.observe.is_lite()
    for label, source in ports.files.addon_log_candidates(config, game_path):
        if ports.files.is_file(source):
            zip_tracked(ports, archive, source, f"addon-log/{label}-{ADDON_LOG_NAME}", manifest)
    listings: list[str] = []
    if not lite:
        # 轻量版不含 ReShade：不枚举 dlss5 / reshade 目录。
        for title, root in (
            ("dlss5_dir（设置里的「DLSS5 / 第一人称目录」）", Path(config.dlss5_path)),
            ("reshade_runtime（我们设的 RESHADE_BASE_PATH_OVERRIDE 目录）",
             Path(config.reshade_runtime_path)),
        ):
            listings.append(f"===== {title} =====")
            listings.extend(dir_listing(ports, config, root))
            listings.append("")
    if game_path is not None:
        listings.append("===== game_dir（我们以为的游戏目录）=====")
        listings.extend(dir_listing(ports, config, game_path))
        listings.append("")
    if not lite:
        # 同名 addon 重复检查是 ReShade 侧的事（Lite 没有 addon 目录可查）。
        listings.append("===== 同名 addon 重复检查（`.addon` 与 `.addon64` 并存会被加载两次）=====")
        dupes = addon_duplicate_report(ports, [Path(config.dlss5_path),
                                               Path(config.reshade_runtime_path)])
        listings.extend(dupes or ["（没有发现同名并存）"])
    ports.archives.write_text(archive, "dir-listings.txt", "\n".join(listings) + "\n")
    manifest_add(manifest, arcname="dir-listings.txt",
                 source="(目录枚举：dlss5 目录 / ReShade override 目录 / 游戏目录)",
                 status="ok", note=f"{len(listings)} 行")


def collect_loader_and_player(ports: Ports, archive: Any, config: Any, *,
                              loader_dir: Path, manifest: Any) -> None:
    """② EFMI / 3DMigoto 两侧的 ini 与日志；②a loader 目录产物；③ Unity 的 Player.log。"""
    for label, source in ports.files.efmi_log_candidates(config):
        if ports.files.is_file(source):
            zip_tracked(ports, archive, source, f"loader/{label}-{Path(source).name}", manifest)
    for name in _LOADER_NAMES:
        zip_tracked(ports, archive, loader_dir / name, f"loader/{name}", manifest)
    # ③ Unity 的 Player.log（整份；这是"崩了 vs 被外部结束"的关键判据）
    for path in ports.files.player_log_candidates():
        path = Path(path)
        zip_tracked(ports, archive, path, f"player/{path.parent.name}-{path.name}", manifest,
                    max_bytes=32 * 1024 * 1024, required=path.name.lower() == "player.log")


def collect_crash_evidence(ports: Ports, archive: Any, config: Any, *, manifest: Any) -> None:
    """④ WER 报告 + Unity / 官方崩溃目录里的文本日志；⑥ 图形栈事实。"""
    # ⚠️ **"没有"也必须留一条**（2026-10-04 补）：以前空结果不留任何 manifest 条目，
    # 于是"没有 WER 记录"这个判据**无法与"根本没去抓"区分** —— 正是"判据不够"的典型。
    wer_reports = ports.files.wer_report_paths()
    for path in wer_reports:
        zip_tracked(ports, archive, path, f"wer/{Path(path).parent.name}-{Path(path).name}", manifest)
    if not wer_reports:
        manifest_add(manifest, arcname="wer/", source="WER ReportArchive/ReportQueue",
                     status="missing",
                     note="没有本机 WER 报告（**已查过**）。注意：CRT 的 abort 对话框会把进程"
                          "卡住且不产生事件 ⇒「没有 WER」≠「没出过事」")
    unity_crashes = ports.files.unity_crash_logs()
    for path in unity_crashes:
        zip_tracked(ports, archive, path,
                    f"unity-crash/{Path(path).parent.name}-{Path(path).name}", manifest)
    if not unity_crashes:
        manifest_add(manifest, arcname="unity-crash/", source="Unity 崩溃目录",
                     status="missing", note="没有 Unity 崩溃日志（**已查过**）")
    # ⑥ 图形栈事实（2026-11-28）：判"驱动问题 vs 文件问题"。
    try:
        stack_lines = graphics_stack_report(ports, config)
        ports.archives.write_text(archive, "graphics-stack.txt", "\n".join(stack_lines) + "\n")
        manifest_add(manifest, arcname="graphics-stack.txt",
                     source="(游戏目录 + 驱动目录 + 进程模块)", status="ok",
                     note="系统模块大小与游戏原版对照 / NvPresent64·nvoglv64 路径 / 进程里的 NVIDIA 模块")
    except Exception as exc:  # noqa: BLE001
        manifest_add(manifest, arcname="graphics-stack.txt", source="(图形栈事实)",
                     status="error", note=str(exc))


def collect_xxmi_and_dlss5(ports: Ports, archive: Any, config: Any, *, manifest: Any) -> None:
    """⑤ XXMI 侧（脱敏配置 + 它自己的日志 + 另一份 XXMI）；DLSS5 现场。"""
    from .xxmi_config import external_xxmi_launcher, sanitized_xxmi_config

    xxmi_text, xxmi_note = sanitized_xxmi_config(ports, config)
    if xxmi_text:
        ports.archives.write_text(archive, "xxmi/Config.json", xxmi_text)
        manifest_add(manifest, arcname="xxmi/Config.json", source="(XXMI 配置，签名值已脱敏)",
                     status="ok", note="signature 字段只保留长度")
    else:
        manifest_add(manifest, arcname="xxmi/Config.json", source="(XXMI 配置)",
                     status="missing", note=xxmi_note)
    launcher = config.xxmi_launcher_path
    if launcher is not None:
        xxmi_root = Path(launcher).parent.parent.parent
        for name in ("XXMI Launcher Log.txt", "XXMI Launcher Log.old.txt"):
            zip_tracked(ports, archive, xxmi_root / name, f"xxmi/{name}", manifest,
                        required=name == "XXMI Launcher Log.txt")
    # ★ 2026-12-03：**另一份 XXMI 也收一份**。一字不改地放在 `xxmi/external/` 下 ——
    #   它才是"实际被拉起的那份"的现场。
    external = external_xxmi_launcher(ports, config)
    if external is not None and (launcher is None or Path(external) != Path(launcher)):
        ext_root = Path(external).parent.parent.parent
        ext_text, ext_note = sanitized_xxmi_config(ports, config, launcher=Path(external))
        if ext_text:
            ports.archives.write_text(archive, "xxmi/external/Config.json", ext_text)
            manifest_add(manifest, arcname="xxmi/external/Config.json",
                         source=f"(另一份 XXMI 的配置：{ext_root}；签名值已脱敏)",
                         status="ok", note="signature 字段只保留长度")
        else:
            manifest_add(manifest, arcname="xxmi/external/Config.json",
                         source=f"(另一份 XXMI 的配置：{ext_root})",
                         status="missing", note=ext_note)
        for name in ("XXMI Launcher Log.txt", "XXMI Launcher Log.old.txt"):
            zip_tracked(ports, archive, ext_root / name, f"xxmi/external/{name}", manifest,
                        required=False)
    # DLSS5 现场：`dlss5-feed.log` 是判断"神经渲染有没有出帧、卡在哪一步"的关键证据。
    dlss5_dir = Path(config.dlss5_path)
    # ⚠️ **Lite 版不装 DLSS5 / ReShade**（2026-12-06 实测：lite 包里没有 `dlss5-feed.log`，
    #    清单却标"本该存在却找不到（这条请一并反馈）" —— 同样是假警报）。lite 下只收、
    #    不要求；目录里真有文件照样进包。
    dlss5_required = not ports.observe.is_lite()
    for name in _DLSS5_NAMES:
        zip_tracked(ports, archive, dlss5_dir / name, f"dlss5/{name}", manifest,
                    required=dlss5_required and name in ("dlss5-feed.log", "ReShade.ini"))


def collect_state_files(ports: Ports, archive: Any, config: Any, *, manifest: Any) -> None:
    """把各状态 json / jsonl 与 config.json 一起收进包（2026-10-04 用户拍板）。"""
    from .conflicts import read_mod_conflicts

    state = read_mod_conflicts(ports, config)
    if state:
        try:
            import json as _json

            ports.archives.write_text(archive, "mod_conflicts.json",
                                      _json.dumps(state, ensure_ascii=False, indent=2))
        except (OSError, ValueError):
            pass
    # ⚠️⚠️ 原来这里只单独塞了 `mod_conflicts.json`，而"注入 / 还原 / 安全模式**现在到底是什么
    # 状态**"全写在这些 json 里：安全模式改了哪些文件、停用了哪些注入、采纳过哪份 ReShade、
    # 全局 Apps 打算怎么还、崩溃记忆与"跑通过"的台账、文件守护计数、上次更新检查结果。
    # 少了它们，用户报"还原没生效 / 游戏起不来"时只能**凭日志反推**，往往要再来一轮。
    # 单个上限 256 KB（超了收尾部并在包内注明被截断）。
    runtime = ports.paths.runtime_path(config)
    for path in ports.files.list_files(runtime, "*.json"):
        ports.archives.write_file(archive, path, f"runtime-state/{path.name}",
                                  max_bytes=256 * 1024)
    for folder, arc in ((runtime / "_state", "runtime-state/_state"),
                        (runtime / "_update", "runtime-state/_update"),
                        (runtime / "_net", "runtime-state/_net"),
                        (runtime / "_sample", "runtime-state/_sample")):
        if not ports.files.is_dir(folder):
            continue
        for pattern in ("*.json", "*.jsonl"):
            for path in ports.files.list_files(folder, pattern):
                ports.archives.write_file(archive, path, f"{arc}/{path.name}",
                                          max_bytes=256 * 1024)
    config_path = ports.paths.config_path(config)
    if ports.files.is_file(config_path):
        ports.archives.write_file(archive, config_path, "config.json")


def collect_diagnosis(ports: Ports, archive: Any, config: Any, *, manifest: Any) -> None:
    """★ **排查素材一次收齐**（2026-10-05 用户要求：「**你自己怎么查的，就把那些文件全收进
    日志包**」）：与崩溃包共用崩溃域的那一个收集入口 —— 判据只有一处。

    收的是这次定位实际打开过的那一批：生效的 ReShade 日志与 ini、面板 addon 日志、
    feed 日志与配置、**运行库变体 marker**、游戏自己的 `Player.log`、XXMI 配置与日志、
    **各 addon 的身份（名/字节/sha256）**、**随包资产清单**、游戏目录里的 proxy 本体。
    """
    import tempfile

    try:
        with tempfile.TemporaryDirectory(prefix="mc-diag-") as staging:
            staging_dir = Path(staging)
            taken = ports.observe.collect_diagnosis_files(config, staging_dir)
            for item in taken:
                staged = staging_dir / item
                if ports.files.is_file(staged):
                    ports.archives.write_file(archive, staged, f"diagnosis/{item}")
                    manifest_add(manifest, arcname=f"diagnosis/{item}",
                                 source="(排查素材·与崩溃包同一批)", status="ok")
    except Exception as exc:  # noqa: BLE001 —— 取证失败不能反噬打包
        manifest_add(manifest, arcname="diagnosis/", source="(排查素材)",
                     status="error", note=str(exc))
