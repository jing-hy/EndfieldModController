# SPDX-License-Identifier: AGPL-3.0-only
r"""游戏目录：路径自愈、系统模块有没有被 loader proxy 顶替、proxy 的原版备份在不在。

三件事都指向同一个后果 —— **界面全绿，游戏却进不去**：

* 游戏路径失效 ⇒ 之后所有"写游戏目录"的动作都打在**一个不存在的目录**上；
* `d3dcompiler_47.dll` / `vulkan-1.dll` 被顶替 ⇒ 实测崩在交换链创建（`0xC0000005`）；
* 只有 proxy、没有 `.bak` 原版 ⇒ "还原"会删掉 proxy 却放不回原版 ⇒ 永久缺系统模块。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_game_path(ports: _ports.Ports, config: Any, report: Report,
                    log: Callable[[str], None] | None = None) -> None:
    r"""游戏本体路径自愈（用户 2026-10-13 要求：「机器问题需要管理器能自己修，
    比如 exe 不存在自动寻找」）。

    现场（本机 2026-10-13 实测）：鹰角启动器更新后把安装目录从
    `...\games\Endfield Game` 变成了 `...\games\Arknights Endfield`，而 `config.game_exe`
    还指着旧路径 —— 之后所有"写游戏目录"的动作（proxy 注入 / 运行库部署 / 游戏目录净化与还原）
    都打在**一个不存在的目录**上，界面照样全绿，用户只会看到"设置了但没效果"。

    做法：**只在当前路径失效时**才去找（有效时一个动作都不做），顺序从便宜到贵：
      ① 官方启动器推断 `<启动器根>\games\<子目录>\Endfield.exe`（`detect_game_dir` 的第 ② 步）；
      ② 全盘扫描（`config.auto_detect_game_dir(refresh=True)`）。
    找到就**写回配置并落盘**（`fixed=True`），旧值写进日志留痕。
    """
    files = ports.files
    game_exe_name = "Endfield.exe"
    current = config.game_exe_path
    if current is not None and files.is_file(current):
        return                                   # 路径有效：绝大多数用户走这条，零动作

    previous = str(getattr(config, "game_exe", "") or "").strip()
    found: Path | None = None
    try:
        candidate = files.game_dir(config)
    except Exception:  # noqa: BLE001 - 探测失败不该让整轮自检炸掉
        candidate = None
    if candidate is not None and files.is_file(candidate / game_exe_name):
        found = candidate / game_exe_name
    if found is None:
        try:
            guess = files.auto_detect_game_dir(refresh=True)
        except Exception:  # noqa: BLE001
            guess = ""
        if guess:
            candidate = Path(guess) / game_exe_name
            if files.is_file(candidate):
                found = candidate

    if found is None:
        report.add(
            "game_path", False,
            ("没找到游戏本体 Endfield.exe"
             + (f"（配置里记的还是 {previous}）" if previous else "")
             + " —— 去设置页把「游戏本体」指到 Endfield.exe，或先跑一次鹰角官方启动器"),
            manual=True,
        )
        return

    config.game_exe = str(found)
    try:
        files.save_config(config)
    except Exception as exc:  # noqa: BLE001 - 找到了但存不下也要说清楚
        report.add("game_path", False, f"已找到游戏本体但写配置失败: {exc}", manual=True)
        return
    detail = (f"配置里的游戏路径已失效（{previous}）→ 已自动改到 {found}"
              if previous else f"已自动定位游戏本体：{found}")
    _log(log, f"游戏路径自愈: {detail}")
    report.add("game_path", True, detail, fixed=True)
    report.action("自动修正游戏本体路径（旧路径已不存在）")


def loader_proxies(ports: _ports.Ports, game: Any) -> list[str]:
    r"""游戏目录里哪些系统模块现在是**第三方 loader proxy**（Poser / 乳摇那一套）。"""
    files = ports.files
    proxies: list[str] = []
    for name in ports.components.proxy_names():
        path = Path(game) / name
        try:
            if files.is_file(path) and ports.components.looks_like_loader_proxy(path):
                proxies.append(name)
        except OSError:
            continue
    return proxies


def check_proxy_backups(ports: _ports.Ports, config: Any, report: Report,
                        log: Callable[[str], None] | None = None) -> None:
    r"""loader proxy 的**原版备份**在不在 —— 缺了就如实报，且**明确写出"不要点还原"**。

    为什么必须查（2026-10-04，反馈者机器上就是这种状态）：
    游戏目录里 `d3dcompiler_47.dll` / `vulkan-1.dll` 已经是第三方 loader proxy
    （Poser / 乳摇那一套），而 **`.bak` 原版备份一个都没有**。
    这种"半吊子"状态危险在于：**还原 / 停用会把 proxy 删掉却放不回原版**
    ⇒ 游戏目录永久缺这两个系统模块 ⇒ 游戏起不来（历史事故，见 `game_clean` 注释）。
    而自检以前只看 `injected / plugin_exists / data_ready`（`backup_ok` 没算进去），
    于是这种状态 **31/31 全绿**，用户完全看不出来 —— 与"能自动检测处理"的要求相反。

    ★ 2026-11-28：**不再"从 System32 补齐"** —— 系统版不是游戏原版（见
    `ensure_proxy_backup` 的注释），补上去等于把假原版当备份。这里只判断、只报。
    """
    files = ports.files
    try:
        game = files.game_dir(config)
    except Exception as exc:  # noqa: BLE001
        report.add("game_dir:proxy_backup", False, f"定位游戏目录失败: {exc}", manual=True)
        return
    if game is None:
        return
    proxies = loader_proxies(ports, game)
    if not proxies:
        return                       # 游戏目录里没有 loader proxy，这一项不适用

    max_size = ports.components.proxy_max_size()
    pending: list[str] = []
    for name in proxies:
        backup = Path(game) / f"{name}.bak"
        try:
            if files.is_file(backup) and files.stat_size(backup) >= max_size:
                continue
        except OSError:
            pass
        pending.append(name)

    if pending:
        report.add(
            "game_dir:proxy_backup", False,
            f"{chr(12289).join(pending)} 没有**游戏原版**备份（游戏目录里那份现在是 loader proxy）—— "
            "**先别点「还原游戏本体」或「停用注入」**；要恢复游戏自带的那两份，用官方启动器的"
            "「校验 / 修复游戏文件」。注意 System32 的同名文件**不是**游戏原版"
            "（d3dcompiler_47 原版 4,524,496 B vs 系统版 4,669,440 B；"
            "vulkan-1 原版 831,488 B vs 系统版 1,730,096 B）。",
            manual=True,
        )
    else:
        report.add("game_dir:proxy_backup", True,
                   f"{len(proxies)} 个 loader proxy 都有原版备份，可安全还原")


def check_system_modules_not_hijacked(ports: _ports.Ports, config: Any, report: Report,
                                      log: Callable[[str], None] | None = None) -> None:
    r"""游戏目录的两个系统模块有没有被 loader proxy 顶替 —— 顶替了游戏就起不来。

    **为什么必须单列这一项**（2026-10-07 实测，就是要防这个现场）：
    2026-12-03 重装实测（1671 文件 / 67.91 GB）：新装游戏目录里**只有**
    `<game>\d3dcompiler_47.dll`（4,524,496 B），**没有** `<game>\vulkan-1.dll`
    （旧版启动器/更新包才放它）。被 loader proxy（几十 KB）顶替时，实测崩在
    `HGSwapchain` 交换链创建、`exit_code=0xC0000005`；旧文案写的 `0xC0000135` /
    25–33 秒与本现场不符，**2026-12-02 已作废**。
    而 `check_proxy_backups` 只保证"proxy 有 `.bak` 可还原"——那种状态下它报
    "可安全还原"，自检**全部就绪**，用户从界面上完全看不出游戏其实进不去。

    **为什么只报、不自动拆**：proxy 在位有两个来源 ——（a）本程序按开关铺的；
    （b）用户**独立**安装的 Poser / 乳摇（它们有自己的向导与安装记录）。
    单看文件分不出是哪一种，而 2026-10-03 的事故（「mmd 的 Mod 的开关关了之后再点
    就打不开了」）正是"管理器自作主张把还在用的 loader 拆掉"造成的。
    所以这里只把事实、后果与确切出口讲清楚；真正动手交给启动前净化
    （`game_clean.auto_clean_before_launch`）与「清理游戏目录注入」——
    那两条路有备份清单、可一键撤销。
    """
    files = ports.files
    components = ports.components
    try:
        game = files.game_dir(config)
    except Exception as exc:  # noqa: BLE001
        report.add("game_dir:system_modules", False, f"定位游戏目录失败: {exc}", manual=True)
        return
    if game is None:
        return

    hijacked = loader_proxies(ports, game)
    if not hijacked:
        # 2026-12-03 重装实测：新装游戏目录里**只有** `d3dcompiler_47.dll`，没有 `vulkan-1.dll`
        # （旧版启动器/更新包才放它）。所以措辞只说「在位的没被顶替」，不去声称"两个都在"。
        present = [name for name in components.proxy_names()
                   if files.is_file(Path(game) / name)]
        report.add("game_dir:system_modules", True,
                   "游戏目录的注入底座没有被 loader proxy 顶替（在位："
                   + ("、".join(present) if present else "一个都没有") + "）")
        return

    owners: list[str] = []
    if bool(getattr(config, "poser_injection", False)):
        owners.append("Poser")
    if bool(getattr(config, "secondary_motion_injection", False)):
        owners.append("乳摇")

    consequence = (
        "**实测后果**：游戏会在启动十几秒后崩在 Vulkan 交换链创建处"
        "（`Player.log` 最后一行是 `HGSwapchain Adjust ...`，退出码 `0xC0000005`），"
        "窗口始终不出现。注意：`Could not load symbol HGSetupCustomVulkan` 那一行"
        "在**能正常进游戏的机器上也会出现**，它不是判据（2026-12-02 本机对照）"
    )
    if owners:
        message = (
            f"{'、'.join(hijacked)} 已被 {'/'.join(owners)} 的 loader proxy 顶替"
            f"（对应注入开关**开着**，是本程序铺的）。{consequence}；"
            f"可用配方要求这两个文件是游戏原版。要让游戏能进：在启动页关掉 "
            f"{'、'.join(owners)} 的注入开关，再一键启动 —— 启动前净化会把原版还原回去。"
        )
    else:
        message = (
            f"{'、'.join(hijacked)} 已被 loader proxy 顶替，但 Poser / 乳摇 的注入开关"
            f"**都已关闭** —— 说明是独立安装的 Poser/乳摇 留下的，或上一次净化没清干净。"
            f"{consequence}；可用配方要求这两个文件是游戏原版。"
            f"先确认你不需要在别处单独用它们，再点启动页「清理游戏目录注入」"
            f"（会先备份、可一键撤销）。"
        )
    # 2026-12-02：把"原版基线"接进这一项 —— 有基线才谈得上"还原成原版"；
    # 没有基线时的唯一出口是官方启动器的「校验 / 修复游戏文件」。
    try:
        baseline = components.game_original_status(config)
        if baseline.get("has_baseline"):
            count = len(baseline.get("files") or [])
            message += ("；原版基线：" + str(count) + " 个文件"
                        "（设置页「备份游戏原版系统模块」可核对 / 还原）")
        else:
            message += "；还没有原版基线（设置页「备份游戏原版系统模块」可采集）"
    except Exception:  # noqa: BLE001 —— 基线读不出来不该让自检整项失败
        pass
    report.add("game_dir:system_modules", False, message, manual=True)
