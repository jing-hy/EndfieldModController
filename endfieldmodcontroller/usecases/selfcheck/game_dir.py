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


def check_official_backup_residue(ports: _ports.Ports, config: Any, report: Report,
                                    log: Callable[[str], None] | None = None) -> None:
    r"""清掉**旧的官方文件本地副本**（用户 2026-12-12 口径：「官方基线备份完全不在本地备份，
    需要还原时直接走网络拉取」）。

    历史包袱：2026-12-04 之前基线域会把游戏目录里的受管系统模块**复制一份**到
    `<数据根>/game_original/files/`（清单 `manifest.json` 一起），用来离线还原。
    那套副本已经下线（还原一律按官方下载基址联网取 + sha256 校验，见
    `usecases/baseline/repair.py`），但**老机器上那份目录还会一直躺着** —— 它既占空间、
    又会与新版本对不上（拿旧副本还原等于把游戏降级）。

    所以自检里顺手清掉；删了什么如实写进报告（没有残留时**不写噪音**）。
    """
    try:
        result = ports.components.game_original_purge(config, log=log)
    except Exception as exc:  # noqa: BLE001 —— 清理失败不该让整轮自检炸掉
        report.add("game_backup_residue", False, f"清理旧的官方文件副本失败: {exc}", manual=True)
        return
    removed = list(result.get("removed") or [])
    if not removed:
        return                                   # 没有残留：静默（不制造噪音）
    detail = "已清掉旧的官方文件本地副本：" + "、".join(removed)
    _log(log, detail)
    report.add("game_backup_residue", True, detail, fixed=True)
    report.action("删除旧的官方文件本地副本（还原改走网络）")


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
    game_exe_name = "Endfield.exe"
    current = config.game_exe_path
    if current is not None and ports.files.is_file(current):
        return                                   # 路径有效：绝大多数用户走这条，零动作

    previous = str(getattr(config, "game_exe", "") or "").strip()
    found: Path | None = None
    try:
        candidate = ports.files.game_dir(config)
    except Exception:  # noqa: BLE001 - 探测失败不该让整轮自检炸掉
        candidate = None
    if candidate is not None and ports.files.is_file(candidate / game_exe_name):
        found = candidate / game_exe_name
    if found is None:
        try:
            guess = ports.files.auto_detect_game_dir(refresh=True)
        except Exception:  # noqa: BLE001
            guess = ""
        if guess:
            candidate = Path(guess) / game_exe_name
            if ports.files.is_file(candidate):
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
        ports.files.save_config(config)
    except Exception as exc:  # noqa: BLE001 - 找到了但存不下也要说清楚
        report.add("game_path", False, f"已找到游戏本体但写配置失败: {exc}", manual=True)
        return
    detail = (f"配置里的游戏路径已失效（{previous}）→ 已自动改到 {found}"
              if previous else f"已自动定位游戏本体：{found}")
    _log(log, f"游戏路径自愈: {detail}")
    report.add("game_path", True, detail, fixed=True)
    report.action("自动修正游戏本体路径（旧路径已不存在）")
