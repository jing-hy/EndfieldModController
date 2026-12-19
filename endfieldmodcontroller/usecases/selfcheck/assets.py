# SPDX-License-Identifier: AGPL-3.0-only
r"""随包资产：展开、RabbitFX 前置、以及组件与基线的一致性判定。

这一族回答两个问题：

* 随包分发的二进制资产在不在（缺了就展开，展开失败要如实说"能从 Release 拉"）；
* 展开之后，**内容**对不对（随包组件偏离基线 ⇒ 自动按基线重展开，旧的留 `.bak`）。

跨域动作一律走 `ports.components`（本层不认识 `runtime_assets` / `rabbitfx` 这些模块）。
"""
from __future__ import annotations

from typing import Any, Callable

from . import ports as _ports
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_bundled_assets(ports: _ports.Ports, config: Any, report: Report,
                         log: Callable[[str], None] | None = None) -> None:
    r"""随包分发的二进制资产：缺失时从 `assets\` 下的压缩分卷展开。

    两组：

    * `assets\nvngx\` —— DLSS 运行库（`nvngx_dlss.dll` / `nvngx_dlssnr.dll`）。
      NVIDIA 官方 SDK 只给 `nvngx_dlss.dll`，`nvngx_dlssnr.dll` 没有官方直链；
      压缩后 103 MB 又超过 GitHub 单文件 100 MiB 上限，所以只能压缩 + 分卷随包。
    * `assets\dlss5\` —— DLSS5 底座里**没有公开上游**的三个 addon
      （第一人称 Enhancer、ReShade 面板汉化、RenoDX-DLSS5 引擎 7.0.0-rc8）。

    展开是一次性慢操作（合计约 6 秒），所以只补缺失的，并且必须给进度。
    """
    found = ports.components.manifest_entries(config)
    # ⚠️ **这里不许提前 return**（2026-10-12 修）：`found` 为空恰恰说明本地一份资产都没有，
    #    而**唯一能补上它的路**就是 `ensure_all` → `fetch_bundle`（从 Release 拉 assets-bundle.zip）。
    #    原来这里直接报一句「请确认源码/便携包完整」就返回了 ⇒ 明明有网也永远补不上，
    #    用户看到的就是「缺失 …、无法修复」。缺资产交给 `ensure_all` 去拉，它失败才如实报。
    if not found:
        _log(log, "本地没有任何随包资产清单 —— 尝试从 Release 拉取 assets-bundle.zip …")

    state: dict[str, int] = {}

    def on_progress(name: str, done: int, total: int) -> None:
        if not total:
            return
        step = done * 4 // total
        if state.get(name) != step:
            state[name] = step
            _log(log, f"  展开 {name}: {step * 25}% ({done // 1048576}/{total // 1048576} MB)")

    results = ports.components.ensure_assets(config, progress=on_progress, log=log)
    for result in results:
        key = f"{result.group}:{result.name}" if result.group and result.name != "*" else "bundled_assets"
        if result.status == "present":
            report.add(key, True, result.message)
        elif result.status == "extracted":
            report.add(key, True, result.message, fixed=True)
            report.action(f"展开内置资产 {result.name}")
        elif result.status == "skipped":
            report.add(key, True, result.message)
        else:
            report.add(key, False, result.message, manual=True)

    check_rabbitfx_bundled(ports, config, report, log)


def check_rabbitfx_bundled(ports: _ports.Ports, config: Any, report: Report,
                           log: Callable[[str], None] | None = None) -> None:
    """RabbitFX 随包展开（两版通用，不依赖 ReShade）。"""
    # ⚠️ **RabbitFX 随包展开**（2026-10-03 用户：「那把他随包」）。
    # 它本体只有 6 KB，而从 GameBanana 拉取在国内线路上实测只有 8 KB/s ——
    # 为这 6 KB 让用户等/失败不值得，所以随包放在 `assets\rabbitfx\`，启动时展开到
    # `<Mod 库>\_deps\RabbitFX`（与 `dependencies.json` 声明的安装位置一致）。
    # 它是**幂等**的：目标已存在就什么都不做（绝不覆盖用户自己更新过的那份）；
    # 库里已有别的副本时不铺（作者明确警告"多份会导致异常与崩溃"），只如实报出来。
    try:
        fx = ports.components.rabbitfx_ensure_bundled(config, log=log)
        if fx.get("status") == "installed":
            version = fx.get("version") or ""
            report.add("rabbitfx:bundled", True,
                       f"RabbitFX 已随包展开到 {fx.get('dir')}"
                       + (f"（v{version}）" if version else ""), fixed=True)
            report.action("展开随包前置 RabbitFX（庄方宜菜单包等 Mod 需要它）")
        elif fx.get("status") == "updated":
            # 2026-10-18：内置升版后，库里那份**确认是我们铺过的旧代**才就地升级（先备份）。
            report.add("rabbitfx:bundled", True,
                       f"RabbitFX 随包版本已升级：{fx.get('from_version')} → {fx.get('version')}"
                       f"（旧版备份在 {fx.get('backup')}）", fixed=True)
            report.action(f"升级随包前置 RabbitFX 到 v{fx.get('version')}")
        elif fx.get("status") == "already_elsewhere":
            report.add("rabbitfx:bundled", True, f"库里已有 RabbitFX：{fx.get('dir')}")
        elif fx.get("status") == "present":
            if fx.get("kept"):
                # 用户自己下的/自己改过的那份：如实说"没动它"，别谎报"已是最新"。
                report.add("rabbitfx:bundled", True,
                           fx.get("message") or "库里那份 RabbitFX 保留不动")
            else:
                version = fx.get("version") or ""
                report.add("rabbitfx:bundled", True,
                           "RabbitFX 已就位" + (f"（v{version}）" if version else ""))
        # `missing` 不报错：依赖下载那条路会兜底（dependencies.json 里也声明了它）
    except Exception as exc:  # noqa: BLE001 —— 随包展开失败不该让自检整体失败
        _log(log, f"RabbitFX 随包展开出错（忽略，依赖下载会兜底）：{exc}")


def check_bundled_versions(ports: _ports.Ports, config: Any, report: Report,
                           log: Callable[[str], None] | None = None) -> None:
    r"""随包组件基线校验 + **自动修复**。

    为什么要有这一项（2026-09-30 一个 issue 的教训）：玩家很容易拿别处的「DLSS5 整合包」
    覆盖 `runtime\dlss5\` —— 其中 `nvngx_dlssnr.dll`（NR 的签名运行时）被换掉或删掉时，
    DLSS5 面板会显示「NR 未绑定 / 成功 NR 帧 0 / 最新 NR NGX 结果 0xBAD00001」，而文件
    看着都齐、shader 也编得过，极难排查（2026-09-30 issue #3 正是）。

    **2026-10-02 升级为"自动修复"**：用户当天的现场是"配套里有文件偏离基线 ⇒ 游戏每次启动
    几十秒后崩在 `nvgpucomp64`"，而这里原先**只提示不修**，他最后只能自己把整个 `runtime\`
    删掉重下才好。⇒ 随包组件坏掉就**按基线自动重展开**（先把原文件备份成
    `.bak-before-baseline-restore`，随时可还原）。**在线组件**（`dlss5-feed.addon64`）
    **不自动修** —— 它本来就允许被更新成上游最新版（已知可用集合见 `runtime_assets`）。

    `check_hash=True`：**小文件**逐个校验 sha256，"大小对但内容被换过"也能查出来；
    59/165 MB 的 nvngx 只比大小（全量哈希会把一键启动拖慢几秒，见 runtime_assets）。
    """
    try:
        bad = ports.components.baseline_mismatches(config, check_hash=True)
    except Exception as exc:  # noqa: BLE001
        report.add("bundled_versions", False, f"随包组件基线校验失败: {exc}", manual=True)
        return
    if not bad:
        total = len(ports.components.manifest_entries(config)) + 1
        report.add("bundled_versions", True, f"随包组件与基线一致（{total} 项）")
        return
    repairable = [item for item in bad if str(item.get("group") or "") != "online"]
    online = [item for item in bad if str(item.get("group") or "") == "online"]
    if not repairable:
        report.add(
            "bundled_versions", True,
            "随包组件一致；在线组件：" + "；".join(item["message"] for item in online),
        )
        return
    result = ports.components.repair_mismatched(config, repairable, log=log)
    detail = str(result.get("message") or "")
    if online:
        detail += "。在线组件（按设计不改）：" + "；".join(item["message"] for item in online)
    report.add(
        "bundled_versions",
        bool(result.get("ok")),
        detail,
        fixed=bool(result.get("repaired")),
        manual=not bool(result.get("ok")),
    )
    if result.get("repaired"):
        report.action(
            "随包组件与基线不一致，已自动重新展开："
            + "、".join(result["repaired"])
            + "（原文件备份为 *.bak-before-baseline-restore）"
        )
