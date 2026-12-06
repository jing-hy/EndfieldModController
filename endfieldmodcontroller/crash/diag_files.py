# SPDX-License-Identifier: AGPL-3.0-only
"""排查素材清单：把「你自己怎么查的」那些文件一次收齐进包。

从 crashwatch.py 原样搬出（阶段 1：纯移动，行为不变）。
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time

from pathlib import Path
from typing import Any, Callable
from .. import edition
from ..config import AppConfig

from . import bundle_game as _bundle_game
from . import paths as _paths



def collect_diagnosis_files(config: AppConfig, dest: Path, *,
                            log: Callable[[str], None] | None = None) -> list[str]:
    """把**排查真正要用到的那些文件**一次性收进包里。

    用户 2026-10-05 要求：「**你自己怎么查的，就把那些文件全收进日志包**」。

    所以这一批不是拍脑袋列的 —— 它们是这次定位「`0xC0000135` / NR 不自动开 / 资产展开失败」
    时**实际打开过的**那份清单：ReShade 生效日志（判 `Camera controls installed.` 有没有出现
    全靠它）、面板 addon 日志、feed 日志、运行库变体 marker、游戏自己的 `Player.log`、
    XXMI 配置与日志、**各 addon 的身份（名 + 大小 + sha256）**、随包资产清单 ……

    以前它们里有些**只收了一半**（addon 只有清单没有身份、变体 marker 完全没收、
    `ReShade.ini` 只有哈希没有正文）⇒ 每次排查都要回头再要一轮，与用户定的
    「日志包一次抓齐所有数据，不要搞好几轮」冲突。现在统一收齐。

    返回收进去的相对名（便于在报告里逐条列出来）。
    """
    emit: Callable[[str], None] = log or (lambda message: None)
    taken: list[str] = []

    def take(src: Path | None, arcname: str, *, limit: int = 8 * 1024 * 1024) -> None:
        """收一个文件（超限/读不到就安静跳过 —— 取证不能反噬打包）。

        ⚠️ **arcname 可以是子目录**（例如 `logs/launch.log`）⇒ 必须先建父目录：
        否则 `shutil.copy2` 抛 `FileNotFoundError`（属 `OSError`）被这里静默吞掉
        ⇒ **整批文件一个都进不了包**（2026-10-07 实测栽在这：291 份日志全丢，而日志里
        没有任何提示 —— 因为"安静跳过"是故意的）。静默失败的前提是"目标父目录一定在"，
        这一点以前不成立。
        """
        if src is None:
            return
        try:
            if not src.is_file() or src.stat().st_size > limit:
                return
            target = dest / arcname
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
            taken.append(arcname)
        except OSError:
            return

    try:
        dest.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        emit(f"排查素材: 建目录失败 {exc}")
        return taken

    reshade = Path(config.reshade_runtime_path)
    dlss5 = Path(config.dlss5_path)

    # ①②③ 全是 ReShade / DLSS5 专属取证（生效日志与 ini、addon 位置与身份、shader 清单）——
    # Lite 没有这条链路，这些文件在本版本里根本不存在 ⇒ 整段不采集（通用素材照常收）。
    if not edition.is_lite():
        # ① ReShade 那一侧（**生效那份**的日志与 ini、面板 addon 日志、按键表）
        take(reshade / "ReShade.log", "reshade-effective-ReShade.log")
        take(reshade / "ReShade.ini", "reshade-effective-ReShade.ini")
        take(reshade / "modecontroller.addon.log", "reshade-modecontroller.addon.log")
        take(reshade / "actions.tsv", "reshade-actions.tsv")
        take(reshade / "user_ini_path.txt", "reshade-user_ini_path.txt")
        for extra in ("renodx-dlss5.log", "dlss5.log", "ReShade.log.old"):
            take(reshade / extra, f"reshade-{extra}")

        # ② DLSS5 那一侧（部署源的 ini、feed 的日志与配置、**运行库变体 marker**）
        take(dlss5 / "ReShade.ini", "dlss5-ReShade.ini")
        take(dlss5 / "ReShade.log", "dlss5-ReShade.log")
        take(dlss5 / "dlss5-feed.log", "dlss5-feed.log")
        take(dlss5 / "dlss5-feed.cfg", "dlss5-feed.cfg")
        take(dlss5 / ".dlssnr_variant.json", "dlss5-variant.json")
        take(dlss5 / "panel_info.txt", "dlss5-panel_info.txt")

        # ★★★ 2026-10-07 补采（用户定的规矩：「**你查过啥，啥就要加进诊断包，没加的你不允许看**」）：
        #     排查「DLSS5 不出帧」时我实际看的就是下面这三样，而它们**当时都不在包里** ——
        #     我只能去读本机文件，那等于绕开诊断包、对反馈者的机器完全无效。
        # ① preset 本体：technique 的**全名与启用状态**都写在它里面。
        #    `dlss5-ReShade.ini` 只给 `PresetPath`（一个路径），`dlss5-ReShade.log` 只给
        #    "认没认出来"的后果 —— **判据本身在这份文件里**，缺了它就没法定案。
        take(dlss5 / "ReShadePreset.ini", "dlss5-ReShadePreset.ini")
        # ② addon 的**位置**（根目录 vs `_disabled\`）：上面 `dlss5-addons.txt` 只列根目录，
        #    于是"那个插件是被停用了、还是根本没铺进来"分不清 —— 两边各有一份时结论正好相反。
        try:
            rows = ["dlss5 里的 addon 位置（根目录 = 启用中；_disabled = 已停用）"]
            for item in sorted(dlss5.glob("*.addon64")):
                try:
                    rows.append(f"根目录\t{item.name}\t{item.stat().st_size} B")
                except OSError:
                    rows.append(f"根目录\t{item.name}\t(读不到)")
            disabled_dir = dlss5 / "_disabled"     # 与 `launcher.ADDON_DISABLED_DIR` 同一个名字
            if disabled_dir.is_dir():
                for item in sorted(disabled_dir.glob("*")):
                    try:
                        rows.append(f"_disabled\t{item.name}\t{item.stat().st_size} B")
                    except OSError:
                        rows.append(f"_disabled\t{item.name}\t(读不到)")
            else:
                rows.append("_disabled\t（目录不存在）")
            (dest / "dlss5-addon-placement.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
            taken.append("dlss5-addon-placement.txt")
        except Exception as exc:  # noqa: BLE001 —— 采集失败绝不影响诊断包生成
            emit(f"排查素材: addon 位置清单失败（忽略）: {exc}")
        # ③ shader 的**相对路径清单**：ReShade 的 technique 全名是
        #    `<Technique>@<effect 相对路径>` ⇒ "`MartysMods_LAUNCHPAD.fx` 在根目录还是 `iMMERSE\` 下"
        #    直接决定全名对不对。这正是 2026-10-07 那台 `provider is installed but DISABLED`
        #    的根因，而它**推不出来** —— 已收的任何一份文件里都没有这个信息。
        try:
            shaders_root = dlss5 / "reshade-shaders" / "Shaders"
            rows = [f"shaders 根目录: {shaders_root}"]
            if shaders_root.is_dir():
                for item in sorted(shaders_root.rglob("*.fx")):
                    try:
                        rows.append(item.relative_to(shaders_root).as_posix())
                    except ValueError:
                        rows.append(item.name)
            else:
                rows.append("（目录不存在）")
            (dest / "dlss5-shaders-tree.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
            taken.append("dlss5-shaders-tree.txt")
        except Exception as exc:  # noqa: BLE001
            emit(f"排查素材: shader 清单失败（忽略）: {exc}")

        # ③ 各 addon 的**身份**（只收清单：名 + 字节 + sha256 前 16 —— 判"对方用的是不是我们随包那份"
        #    靠它；4 MB 的本体不收，包会太大）
        try:
            from .. import runtime_assets

            rows = ["runtime\\dlss5 里的 addon（名 / 字节 / sha256 前 16）"]
            for item in sorted(dlss5.glob("*.addon64")):
                try:
                    rows.append(f"{item.name}\t{item.stat().st_size} B\t{runtime_assets.sha256_file(item)[:16]}")
                except OSError:
                    rows.append(f"{item.name}\t(读不到)")
            (dest / "dlss5-addons.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
            taken.append("dlss5-addons.txt")
        except Exception as exc:  # noqa: BLE001
            emit(f"排查素材: addon 清单失败（忽略）: {exc}")

    # ④ 游戏自己的日志（判"走到哪一步"必看）
    #    ⚠️ **厂商目录不能写死**（2026-10-07 修）：国服 `Hypergryph`、国际服/其它渠道
    #    `Gryphline` —— 原来只试 `Hypergryph`，国际服那台一条都收不到。
    try:
        home = Path(os.environ.get("USERPROFILE") or "")
        if home.is_dir():
            for vendor in ("Hypergryph", "Gryphline"):
                for sub in ("Endfield", "Arknights Endfield"):
                    base = home / "AppData" / "LocalLow" / vendor / sub
                    take(base / "Player.log", "player-Player.log")
                    # ⚠️ 上一份也要（崩溃那次常常只剩 prev 是完整的）
                    take(base / "Player-prev.log", "player-Player-prev.log")
    except Exception:  # noqa: BLE001
        pass

    # ④b ★★★ **游戏自己的崩溃报告**（2026-10-07 补 —— 这是 issue16 一直查不动的根因）
    #
    #     游戏崩溃时会把**带完整堆栈**的日志写到这里：
    #       `%TEMP%\Hypergryph\Endfield\Crashes\Player.log`（几十~一百多 KB，含 `OUTPUTTING STACK TRACE`）
    #       `%TEMP%\Hypergryph\Endfield\Crashes\crash.dmp`（1.5~2 MB 的 minidump）
    #     **我们从来没收集过这个目录** ⇒ 每次拿到手的都只是 `LocalLow` 那份**被截断**的日志
    #     （实测：反馈者的只有 48 行、止于 `MemoryPool::MMapMemoryBlock count:0`，
    #       而崩溃原因恰恰在堆栈里）。
    #     ⚠️ 用户定的规矩是「**第一轮排查只允许看收进日志包的**」⇒ 日志必须全收，
    #        只有真正的大二进制才节选 ⇒ 这里 `Player.log` **全收**，`crash.dmp` **只记存在与大小**
    #        （2 MB 的 dump 收进去会让包变大，而堆栈已经在 `Player.log` 里了）。
    try:
        import glob as _glob

        from .. import fsutil

        # ⚠️ 厂商段同样**不能写死**（2026-10-07）：国际服的崩溃报告在 `Gryphline` 下，
        #    只扫 `Hypergryph` 会让那台永远收不到游戏自己的崩溃堆栈。
        _temp = Path(os.environ.get("TEMP") or tempfile.gettempdir())
        crashes = _temp / fsutil.ENDFIELD_VENDORS[0] / "Endfield" / "Crashes"
        _found: list[Path] = []
        for _vendor in fsutil.ENDFIELD_VENDORS:
            _dir = _temp / _vendor / "Endfield" / "Crashes"
            if _dir.is_dir():
                if not _found:
                    crashes = _dir
                _found.extend(p for p in _dir.rglob("Player.log") if p.is_file())
        if _found:
            reports = sorted(_found, key=lambda p: p.stat().st_mtime, reverse=True)
            for index, report in enumerate(reports[:3]):          # 只取最近 3 次
                take(report, f"game-crash-{index + 1}-Player.log")
            rows = ["# 游戏崩溃报告目录（%TEMP%\\Hypergryph\\Endfield\\Crashes）",
                    "# crash.dmp 是 minidump（MB 级二进制，**不随包分发**，此处只记存在与大小）", ""]
            for item in sorted(crashes.rglob("*")):
                if item.is_file():
                    rows.append(f"{item.stat().st_size:>12,} B  {item.stat().st_mtime:.0f}  "
                                f"{item.relative_to(crashes)}")
            (dest / "game-crash-reports.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
            taken.append("game-crash-reports.txt")
            emit(f"排查素材: 游戏崩溃报告目录收到 {min(len(reports), 3)} 份 Player.log")
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: 游戏崩溃报告目录失败（忽略）: {exc}")

    # ④c ★ **我们自己的日志全量收**（`launch.log` 与逐次会话日志 —— 判"走到哪一步"的第一手材料）
    #
    #   ⚠️ 以前只零散收 ReShade / addon 那几份，**主日志 `launch.log` 根本没进包** ——
    #      而"一键启动卡在哪一步、注入库写成什么、清理搬走了什么"全在里面。
    #      实测排查 issue16 时要靠用户截图才看到它。
    #   体积：单份几十 KB ~ 几 MB；**日志全收**（用户 2026-10-05：「你自己怎么查的，就把那些文件全收进日志包」）。
    try:
        rt = Path(config.runtime_path)
        # ⚠️ `launch.log` 在 **runtime 根**（不在 `logs\` 里）—— 实测漏过一次
        roots = [rt, rt / "logs"]
        budget = 64 * 1024 * 1024          # 日志总量上限，正常情况远用不到
        used = 0
        patterns = ("launch.log", "endfieldmodcontroller-*.log", "windows-events-*.log",
                    "loader_debug*.log", "d3d11_log*.txt", "ReShade-*.log", "*.dmp.txt")
        collected: list[Path] = []
        for root in roots:
            if not root.is_dir():
                continue
            for pattern in patterns:
                collected.extend(p for p in root.glob(pattern) if p.is_file())
        # 最新的优先（排查看的就是最近那次）
        collected.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        for item in collected:
            size = item.stat().st_size
            if used + size > budget:
                continue
            take(item, f"logs/{item.name}")
            used += size
        if collected:
            emit(f"排查素材: 运行时日志收到 {sum(1 for t in taken if t.startswith('logs/'))} 份"
                 f"（约 {used / 1048576:.1f} MB）")
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: 运行时日志收集失败（忽略）: {exc}")

    # ⑤ XXMI 那一侧（配置 + 它自己的日志）
    try:
        from .. import reshade_integration

        launcher_path = config.xxmi_launcher_path
        if launcher_path:
            take(reshade_integration.xxmi_config_path(launcher_path), "xxmi-Launcher-Config.json")
            take(Path(launcher_path).parent.parent.parent / "XXMI Launcher Log.txt",
                 "xxmi-Launcher-Log.txt")
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: XXMI 侧失败（忽略）: {exc}")

    # ⑥ 随包资产清单（每个组一份 manifest.json —— 判"资产齐不齐、分卷对不对"全靠它）
    # 随包资产只有 ReShade 那两组（nvngx / dlss5）—— Lite 没有它们，整段跳过
    if not edition.is_lite():
        try:
            from .. import runtime_assets

            seen: set[str] = set()
            for _group, root, _name, _entry in runtime_assets.manifest_entries(config):
                key = f"assets-{Path(root).name}-manifest.json"
                if key in seen:
                    continue
                seen.add(key)
                take(Path(root) / "manifest.json", key, limit=1024 * 1024)
        except Exception as exc:  # noqa: BLE001
            emit(f"排查素材: 资产清单失败（忽略）: {exc}")

    # ⑦ 游戏目录里的 proxy 本体（依赖检查要用本体，光有哈希查不了）
    _bundle_game._collect_injection_files(config, dest)

    # ⑧ **大日志的关键行摘录**（用户 2026-10-05 定的规矩：「**特别大文件可以节选你要的**」）。
    # ReShade.log 在 Lite 里不存在 ⇒ 这份摘录不采（通用日志摘录另有其处）
    if not edition.is_lite():
        #    `ReShade.log` 动辄几十上百 KB，而排查真正要看的就那么几类行 ——
        #    相机 hook 装没装、NR 有没有建帧、addon 注册了哪些、有没有 hook 失败与报错。
        #    全量那份照收（超限时 `_safe_zip_write` 会截尾并注明），这里再给一份"只看这几类"的，
        #    让**第一轮排查不必再回头要文件**（这正是这条纪律的目的）。
        try:
            src = reshade / "ReShade.log"
            if src.is_file():
                keys = ("Camera controls installed", "camera hook installation failed",
                        "feature 18 created", "evaluation succeeded", "Registered add-on",
                        "Loading add-on", "installing delayed hooks", "hotkeys:", "| ERROR | ",
                        # 2026-10-06 加：NR「建了特征却一帧不出」的现场就在这三行里 ——
                        # 以前它们**不在采集范围内**，于是"池耗尽"这条关键判据只能在
                        # 我这边翻全量 ReShade.log 才看得到（第一轮排查又得回头要文件）。
                        "workset pool exhausted",
                        "NR workset completion fence could not be signaled",
                        "failed to install native D3D12 queue submission tracker")
                picked: list[str] = []
                with src.open("r", encoding="utf-8", errors="replace") as handle:
                    for line in handle:
                        if any(key in line for key in keys):
                            picked.append(line.rstrip("\n"))
                (dest / "reshade-keylines.txt").write_text(
                    "ReShade.log 关键行摘录（相机 hook / NR 建帧 / addon 注册 / hook 失败 / 报错）\n"
                    f"源: {src}（{src.stat().st_size:,} B）· 共命中 {len(picked)} 行"
                    f"（只保留最后 {min(len(picked), 400)} 行）\n\n"
                    + "\n".join(picked[-400:]) + "\n", encoding="utf-8")
                taken.append("reshade-keylines.txt")
        except Exception as exc:  # noqa: BLE001
            emit(f"排查素材: ReShade 关键行摘录失败（忽略）: {exc}")

    # ⑪ **自更新现场**（2026-10-06 加）。起因：反馈者报「自更新下载完就没了，没提示重启，
    #     手动按重启也没用」，而当时包里**一条相关证据都没有** —— 看不到已下载的载荷还在不在、
    #     exe 旁边有没有 `.old` / `.new` / `update-failed.txt`，更看不到**当前这个 exe 自己**
    #     的大小与 sha256（这是"他现在跑的是哪一版"的**唯一直接判据**）。
    try:
        from .. import fsutil, selfupdate

        def _fmt_time(value: float) -> str:
            return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(value))

        lines: list[str] = []
        exe = selfupdate.executable_path()
        if exe is not None and exe.is_file():
            stat = exe.stat()
            lines.append(f"当前程序（正在跑的就是它）：{exe}")
            lines.append(f"  大小={stat.st_size:,} B · 修改时间={_fmt_time(stat.st_mtime)}"
                         f" · sha256={fsutil.sha256_file(exe)}")
            lines.append("  （与 Release 附件比对 sha256 即可确认它到底是哪一版）")
            for suffix in (".old", ".new"):
                sibling = exe.with_name(exe.name + suffix)
                if sibling.is_file():
                    lines.append(f"  残留 {sibling.name}：{sibling.stat().st_size:,} B"
                                 f" · {_fmt_time(sibling.stat().st_mtime)}")
            notice = exe.with_name("update-failed.txt")
            if notice.is_file():
                lines.append("  **存在 update-failed.txt（上次替换失败的通知）**：")
                lines.extend("    " + row for row in
                             notice.read_text(encoding="utf-8", errors="replace").splitlines()[:8])
        update_dir = Path(config.runtime_path) / "_update"
        if update_dir.is_dir():
            lines.append(f"更新目录 {update_dir}：")
            for item in sorted(update_dir.iterdir()):
                try:
                    lines.append(f"  {item.name}  {item.stat().st_size:,} B"
                                 f" · {_fmt_time(item.stat().st_mtime)}")
                except OSError:
                    continue
            pending = selfupdate.pending_payload(config)
            lines.append(f"待安装判定：{pending}")
        else:
            lines.append("更新目录不存在（从没检查过更新？）")
        if lines:
            (dest / "self-update-forensics.txt").write_text(
                "自更新现场（当前 exe 指纹 / 残留 / 载荷清单 / 待安装判定）\n\n"
                + "\n".join(lines) + "\n", encoding="utf-8")
            taken.append("self-update-forensics.txt")
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: 自更新现场失败（忽略）: {exc}")

    # ⑫ **组件更新现场**（2026-10-16 加）。起因：反馈者只报「更新不了」，而包里既看不到
    #     各组件**已装的版本**（那几个 marker 文件），也看不到他**实际在用的那份 XXMI**
    #     是哪一版 —— 而这两者可以完全不是同一份（`xxmi_launcher` 指向外部时，我们更新的
    #     是他指定的那份，之前甚至是只更新内置副本）。第一轮只能靠"日志里没有自更新记录"
    #     推断 ⇒ 正是「判据不够」。这里一次收齐，下一轮这类反馈不必再猜。
    try:
        from .. import component_versions, runtime_deps, selfupdate, updates

        lines: list[str] = []
        xxmi_root, external = runtime_deps.xxmi_target_root(config)
        efmi_root = runtime_deps.efmi_target_root(config, xxmi_root, external=external)
        lines.append("① 更新目标（用户指向哪份就更新哪份）")
        lines.append(f"   config.xxmi_launcher = {getattr(config, 'xxmi_launcher', '')!r}")
        lines.append(f"   XXMI 根  = {xxmi_root}（{'用户自己那份' if external else '内置副本'}）")
        lines.append(f"   EFMI 落点 = {efmi_root}")
        lines.append(f"   use_builtin_runtime = {bool(getattr(config, 'use_builtin_runtime', True))}"
                     f" · auto_update_dependencies = "
                     f"{bool(getattr(config, 'auto_update_dependencies', False))}")
        lines.append("")
        lines.append("② 本机已装版本（各组件自己的 marker；依赖页显示的就是这些数）")
        marker_roots = {
            "XXMI": xxmi_root,
            "XXMI-Libs": xxmi_root / "Resources" / "Packages" / "XXMI",
            "EFMI": efmi_root,
        }
        for key, root in marker_roots.items():
            marker = runtime_deps._read_marker(root) or {}
            lines.append(f"   {key:<10} {str(marker.get('version') or '(无记录)'):<12}"
                         f" 存在={root.is_dir()}  已装目录={root}")
        try:
            from .. import poser

            lines.append(f"   {'Poser':<10} {str(poser.installed_version(config) or '(无记录)'):<12}"
                         f" 存在={(config.poser_path / 'plugin' / 'poser.dll').is_file()}"
                         f"  已装目录={config.poser_path}")
        except Exception as exc:  # noqa: BLE001
            lines.append(f"   Poser 读不到: {exc}")
        lines.append("")
        lines.append("③ 你实际在用的那份 XXMI（读它自己的 `XXMI Launcher Config.json`）")
        launcher_path = config.xxmi_launcher_path
        lines.append(f"   launcher = {launcher_path}")
        try:
            packs = ((updates.component_versions(config).get("xxmi") or {}).get("packages") or {})
            if packs:
                for name, ver in packs.items():
                    if str(ver or "").strip():
                        lines.append(f"   Packages.{name}.deployed_version = {ver}")
            else:
                lines.append("   （读不到 Packages —— 配置缺失或字段为空）")
        except Exception as exc:  # noqa: BLE001
            lines.append(f"   Packages 读不到: {exc}")
        try:
            from .. import launcher as _launcher

            state = _launcher.xxmi_importer_folder(config)
            lines.append(f"   active_importer = {state.get('active')!r}"
                         f" · importer_folder = {state.get('raw')!r}"
                         f" → {state.get('path')}（在 XXMI 树内={state.get('in_xxmi_tree')}）")
        except Exception as exc:  # noqa: BLE001
            lines.append(f"   importer_folder 读不到: {exc}")
        lines.append("")
        lines.append("④ 随包版本表（该更新到什么版本；表不存在则为旧版 exe）")
        table = component_versions.load()
        if not table:
            lines.append("   （没有 component_versions.json）")
        else:
            for section in ("builtin", "external"):
                rows = table.get(section) or {}
                for key, info in rows.items():
                    if isinstance(info, dict):
                        lines.append(f"   [{section}] {key}: latest={info.get('latest') or '?'}")
        lines.append("")
        lines.append("⑤ 程序自更新缓存（点了没有 = 没有记录；载荷/残留见 self-update-forensics.txt）")
        cache = selfupdate._read_cache(config)
        if not cache:
            lines.append("   （没有 last_check.json —— 从没检查过程序更新）")
        else:
            for key in ("current", "latest", "update_available", "checked_at", "asset",
                        "asset_size", "digest", "error", "cached"):
                if key in cache:
                    lines.append(f"   {key} = {cache.get(key)}")
        applied = selfupdate._read_applied(config)
        lines.append(f"   applied.json = {applied or '（没有 —— 从没执行过替换）'}")
        (dest / "update-forensics.txt").write_text(
            "组件更新现场（更新目标 / 已装版本 / 实际在用的 XXMI / 版本表 / 自更新缓存）\n\n"
            + "\n".join(lines) + "\n", encoding="utf-8")
        taken.append("update-forensics.txt")
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: 组件更新现场失败（忽略）: {exc}")

    # ⑩ **staging（EFMI Mods）的清单与 `key =` 行**（2026-10-06 加）。
    #    起因：反馈者报「**皮肤打不进去**」，而当时包里能回答这个问题的东西**一个都没收** ——
    #    `staged inventory` 只是控制器日志里的一行
    #    `staged inventory | mod_dirs=3 ini_files=6 sample=MC_Controller, …`（只列 3 个名字），
    #    看不到：每个 Mod 目录里到底有几个 ini、那些 `[Key*]` 的 `key =` 现在是什么
    #    （**锁键会把它们改写成 `VK_F24`**）、有没有依赖包混在 staging 里。
    #    于是第一轮只能靠控制器日志推断 —— 这就是「判据不够」。这里只收**清单与 key 行**，
    #    Mod 本体（几百 MB）不收。
    try:
        # ⚠️ **必须走 `config.staging_mods_path`**（按数据根解析过的）—— 直接拿
        #    `staging_mods_dir` 那个相对字符串去找，会相对**当前工作目录**解析，
        #    换个 cwd 就指错地方（实测：测试里差点指到开发机真实的 staging 上）。
        staging = Path(config.staging_mods_path)
        if staging.is_dir():
            lines = [
                f"staging 目录: {staging}",
                "说明：逐目录列出 ini 与其 `key =` 行 —— 锁键（Mod 快捷键锁定）会把 Mod 的键"
                "改写成 `VK_F24`，所以这里能直接看出「键盘到底有没有被锁」。",
                "",
            ]
            folders = sorted(path for path in staging.iterdir() if path.is_dir())
            lines.append(f"共 {len(folders)} 个 Mod 目录：")
            for folder in folders:
                inis = sorted(folder.rglob("*.ini"))
                lines.append(f"  {folder.name}/  （{len(inis)} 个 ini）")
                for ini in inis[:12]:
                    key_lines: list[str] = []
                    try:
                        for raw_line in ini.read_text(encoding="utf-8", errors="replace").splitlines():
                            stripped = raw_line.strip()
                            if stripped.lower().startswith("key") and "=" in stripped:
                                key_lines.append(stripped)
                            if len(key_lines) >= 12:
                                break
                    except OSError:
                        continue
                    try:
                        shown = ini.relative_to(folder)
                    except ValueError:
                        shown = ini.name
                    lines.append(f"      {shown}")
                    lines.extend(f"          {item}" for item in key_lines)
            loose = sorted(path.name for path in staging.iterdir() if path.is_file())
            if loose:
                lines.append(f"散落文件（{len(loose)}）：" + "、".join(loose[:20]))
            (dest / "staging-inventory.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
            taken.append("staging-inventory.txt")
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: staging 清单失败（忽略）: {exc}")

    # ⑨ **Streamline / NGX 的清单与配置**（2026-10-06 加 —— 反馈者 #16 的现场指到了这里）。
    #    他的 `Player.log` 里连着 10 次
    #    `[streamline][error] ota.cpp:329 [parseServerManifest] Unexpected line in manifest
    #    file: …`，随后进程内存在 28 秒里从 36 MB 涨到 1.2 GB 然后退出。而那些 manifest
    #    **以前一个都没收** ⇒「到底哪个文件坏了」只能靠猜。
    #    按用户定的规矩：**要看没被收的东西，先把收包范围改掉**。这里只收**小清单/配置**
    #    （json/ini/txt/cfg/dat/xml/log 且 ≤512 KB），大缓存一律跳过（节选原则）。
    try:
        # 根列表由 `nvidia_config_roots()` 统一给出 —— **与"清理损坏配置"用的是同一份**，
        # 否则会出现"包里收得到、清理时却找不到"这种自相矛盾（2026-10-06 实测踩到）。
        for root in _paths.nvidia_config_roots():
            if not root.is_dir():
                continue
            for item in sorted(root.rglob("*")):
                try:
                    if not item.is_file() or item.stat().st_size > 512 * 1024:
                        continue
                except OSError:
                    continue
                if item.suffix.lower() not in (".json", ".ini", ".txt", ".cfg", ".dat", ".xml", ".log"):
                    continue
                rel = str(item.relative_to(root)).replace(os.sep, "_")
                take(item, f"nvidia-{root.parent.name}-{root.name}-{rel}"[:118])
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: Streamline/NGX 清单失败（忽略）: {exc}")

    # ⑩ **游戏目录下的小清单**（`Player.log` 说 manifest 内容乱码，先确认游戏侧有没有这类文件）
    try:
        from .. import reshade_integration

        game_dir = reshade_integration.detect_game_dir(config, prefer_actual=True)
        if game_dir:
            folder = Path(game_dir)
            for pattern in ("*.json", "*.ini", "sl_*.txt", "nvngx*.json"):
                for item in sorted(folder.glob(pattern)):
                    take(item, f"game-{item.name}"[:118], limit=512 * 1024)
    except Exception as exc:  # noqa: BLE001
        emit(f"排查素材: 游戏侧清单失败（忽略）: {exc}")
    return taken
