# SPDX-License-Identifier: AGPL-3.0-only
"""DLSS5 注入目标清单与开关（决策 + 写 XXMI 配置）。"""
from __future__ import annotations
import json
import shutil
from pathlib import Path
from typing import Any

from .. import edition
from .. import reshade_integration
from ..config import AppConfig
from ..messages import msg

from . import errors as _errors
from . import state as _state
from . import signing as _signing
from . import efmi_layout as _efmi_layout

def dlss5_injection_targets(config: AppConfig) -> list[str]:
    """本方案写进 XXMI 注入库的内容：DLSS5 的 d3d12.dll + EFMI 的 d3d11.dll。

    视频方案（BV1XMh76UEA5）实测有效的最小集合就是这两条：XXMI 启动游戏时把
    它们注入进程，于是唯一一个 ReShade 底座（DLSS5 的 d3d12.dll）同时带上
    RenoDX-DLSS5 与 Endfield Enhancer 两个插件，EFMI 负责服装 Mod，互不抢 hook。
    """
    targets: list[str] = []
    lite = edition.is_lite()
    dll = config.dlss5_dll_path
    # 要不要注入底座：**判据唯一来源**是 `reshade_integration.reshade_base_wanted()`
    # ——「Mod 快捷键锁定」的"能不能锁"也读它。两边必须同一口径，否则就会出现
    # "文件在磁盘上所以放行、可实际根本没注入"那种事故（2026-10-06 反馈者现场）。
    # 注意必须先判 `want_base` 再查文件存在：完整版默认关闭 ReShade（`reshade_disabled=True`）
    # 时缺 d3d12.dll 不是故障，不该拦住启动。
    want_base, _base_reason = reshade_integration.reshade_base_wanted(config)
    if want_base:
        if not lite and not dll.is_file():
            raise _errors.LaunchError(msg("launch.dlss5_base_missing", dll=dll))
        targets.append(str(dll))
    # ❌ **绝不要把 EFMI 的 `d3d11.dll` 列进 `extra_libraries`**（2026-10-03 实测定位）。
    #    原因：**XXMI 自己就会注入它** —— 它的日志里那条注入请求长这样：
    #        Inject(library_name='d3d11.dll, d3d12.dll, d3d11.dll')
    #    即「自带 EFMI d3d11.dll ＋ 我们的 d3d12.dll ＋ **我们额外列的那个 d3d11.dll**」。
    #    同一个 DLL（内容相同、路径不同）注入第二次必然失败 ⇒ 用户看到
    #    「注入额外库 …\Packages\XXMI\d3d11.dll 失败：DLL 注入失败！」并且**整个启动中断**。
    #    （这正是记忆里那条「XXMI 可能仍自动注入默认 EFMI d3d11.dll，若再列就会重复加载」。）
    #
    #    而 EFMI 的注入**不会因此丢**：XXMI 那条自带注入照旧执行
    #    （2026-10-02 用户实测「efmi 关了直接终末地拉不起来」⇒ 它确实是必需品，
    #     但由 XXMI 负责，不归我们管）。
    #
    # ⚠️⚠️ **2026-10-03 回滚开关**：`extra_libraries_include_efmi_dll = True` 时
    # **加回 EFMI 的 `d3d11.dll`**（= 我改动之前的写法，用户当时是能跑的）。
    # 用户实测「开 DLSS5 或第一人称就崩、两个都关就能启动」，需要一次判定
    # "去掉这第二条" 是不是崩因之一。默认 True = 回到改动前。
    # ⚠️⚠️ **必须列，但只能列"当前生效 XXMI 自己那份 loader"**（2026-10-04 定案；完整机理见
    #    `config.py` 里该字段的说明与 `active_efmi_loader()`）：
    #      * **不列** ⇒ XXMI 把自带那份补到列表最前面 ⇒ EFMI 先、ReShade 后 ⇒ **游戏起不来**
    #        （用户实测：改动前能玩 122 秒、改动后 25 秒就退）；
    #      * **列错的那份** ⇒ XXMI 去重不掉 ⇒ `Inject('d3d11.dll, d3d12.dll, d3d11.dll')`
    #        ⇒ 第二次注入失败 + **整个启动中断**。
    #    它排在上面那条 `d3d12.dll` **之后**，这正是顺序要求（ReShade 必须先于 EFMI 进进程）。
    if bool(getattr(config, "extra_libraries_include_efmi_dll", True)):
        _efmi = _efmi_layout.active_efmi_loader(config)
        # ★★ **先看 XXMI 自己会不会注入另一份**（2026-10-07，lzh18 现场的第二层）：
        #    `importer_folder` 一旦指向这个 XXMI 之外（实测是用户的 Mod 库），XXMI 就会去注入
        #    那个目录里的 `d3d11.dll`；而 `active_efmi_loader()` 会（正确地）跳过那份、
        #    回退到 `…\XXMI\EFMI\d3d11.dll` —— 两条**不同路径**的文件 ⇒ XXMI 去重不掉
        #    ⇒ 进程里两份 D3D11 loader ⇒ 游戏在 `GfxDevice: creating device client` 阶段崩
        #    （`0xC0000005`）。`ensure_efmi_importer_folder()` 会去把配置改回来；配置改不动时
        #    **宁可少列一条**，也不要让两份 loader 撞在一起。
        _foreign = _efmi_layout.xxmi_foreign_loader(config)
        if _foreign is not None:
            # ★ 2026-11-28：先分**合法外部布局**与**真的指错了**。
            #   `D:\XXMI` + `D:\EFMI`（importer_folder=SOME_ROOT/EFMI）是 XXMI 支持的正常分装，
            #   这种时候就该让 XXMI 自己注入那一份、我们不重复列 —— 文案不能写成
            #   「已尝试改回 XXMI\EFMI」，那会让人以为程序在乱动他的布局（诊断包 220053 现场）。
            try:
                _foreign_ok = _efmi_layout._looks_like_efmi_home(Path(_foreign).parent)
            except OSError:
                _foreign_ok = False
            if _foreign_ok:
                _state._append_log(
                    config,
                    f"注入自检: XXMI 用的是**独立 EFMI 安装**（importer_folder 在 XXMI 目录之外：{_foreign.parent}），"
                    f"由它自己注入那份 d3d11.dll；注入库不重复列（列两份会让游戏在创建 D3D11 设备时崩）"
                )
            else:
                _state._append_log(
                    config,
                    f"注入自检: 不再叠加第二条 loader —— XXMI 自己会注入 {_foreign}"
                    f"（它在这个 XXMI 的目录之外），与注入库准备列的 {_efmi} 不是同一份；"
                    "两份 d3d11 loader 同时进进程会让游戏在创建 D3D11 设备时崩（0xC0000005）。"
                    "已尝试把 XXMI 的 EFMI 运行目录改回 …\\XXMI\\EFMI，"
                    "若这条日志反复出现说明那个配置文件改不动（检查只读/占用）"
                )
        elif _efmi is not None and _efmi.is_file():
            targets.append(str(_efmi))
    # ⚠️ 乳摇（sbm.dll）**不再列进注入库**（2026-12-12 卡 #37）：它改由控制器在拉起
    #    XXMI 之后**直接注入**（见 `usecases/sbm/inject.py`），注入库只管 ReShade 底座与
    #    EFMI loader。`config.secondary_motion_dll` 已退役，这里不再读它。
    #
    # ★ 2026-12-14 改回「列进注入库」，但列的是**进程内桥**（`plugin/sbm_bootstrap.dll`），
    #    不是 sbm.dll 本体：晚期从外部 RemoteThread 注入会被反作弊用 VirtualAllocEx 拒绝
    #    （现场日志 `VirtualAllocEx failed`）；直接列 sbm.dll 又会在 IL2CPP 就绪前加载、
    #    被插件自判 DISABLED_SAFE。桥由 XXMI 在进程启动时注入，桥自己在进程内等 IL2CPP
    #    就绪后再 LoadLibrary `plugin/sbm.dll`。
    if bool(getattr(config, "secondary_motion_injection", True)):
        exe = getattr(config, "game_exe_path", None)
        if exe is not None:
            bridge = Path(exe).parent / "plugin" / "sbm_bootstrap.dll"
            # 此时预启动净化刚把旧插件移走，桥要等后面的初始化自检才铺回；
            # 只要随包资产（<数据根>/assets/secondary_motion/plugin）里有桥，
            # 部署一定会铺它，就把目标路径写进注入库。
            base = getattr(config, "base_dir", None)
            asset_bridge = (Path(base) / "assets" / "secondary_motion" / "plugin"
                            / "sbm_bootstrap.dll") if base is not None else None
            if bridge.is_file() or (asset_bridge is not None and asset_bridge.is_file()):
                targets.append(str(bridge))
    if bool(getattr(config, "eff_injection", True)):
        exe = getattr(config, "game_exe_path", None)
        if exe is not None:
            eff_dll = Path(exe).parent / "plugin" / "eff.dll"
            eff_pack = getattr(config, "eff_path", None)
            pack_ready = (eff_pack is not None and (
                (eff_pack / "plugin" / "eff.dll").is_file()
                or (eff_pack / "eff.dll").is_file()
            ))
            if eff_dll.is_file() or pack_ready:
                targets.append(str(eff_dll))
    return targets


def configure_dlss5_injection(config: AppConfig, enabled: bool = True, *,
                              persist: bool = True) -> dict[str, Any]:
    """开/关**注入库**：改写 XXMI 的 EFMI `extra_libraries`（可回滚）。

    `persist=False`：只写 XXMI 配置，**不落** `config.dlss5_injection / reshade_injection`
    （Lite 走这条：两版共用同一份 config.json，切回 Universal 要原样恢复）。

    ⚠️ 函数名带 `dlss5` 是历史命名，**它管的不是"DLSS5 神经渲染"那个开关**，而是
    **所有功能共用的注入底座**（2026-10-07 用户就被这个名字误导过：
    「为什么我没开 dlss5 日志也说按 dlss5」）：

    开 = 写入注入库（`d3d12.dll` 底座 + `EFMI\\d3d11.dll`）—— DLSS5 神经渲染、
         第一人称、游戏内面板**全靠这两条**；
    关 = 清空注入库（只跑服装 Mod，ReShade 与上面那些插件都不加载）
    """
    launcher = config.xxmi_launcher_path
    if launcher is None or not launcher.is_file():
        raise _errors.LaunchError(msg("launch.xxmi_path_missing"))
    config_path = reshade_integration.xxmi_config_path(launcher)
    if config_path is None:
        raise _errors.LaunchError(msg("launch.xxmi_config_missing"))
    # ★★ **先把 `importer_folder` 纠正好，再重新读配置**（2026-10-07，lzh18 现场）。
    #    顺序绝不能反：下面写 `extra_libraries` 用的是**手上这份 JSON 副本**，
    #    若"先读后纠正"，纠正结果会被这份旧副本盖回去（项目里已经栽过一次
    #    "后写覆盖先写" —— `Security.user_signature` 就是这么被盖回空值的）。
    folder_state: dict[str, Any] = {}
    try:
        folder_state = _efmi_layout.ensure_efmi_importer_folder(config)
    except Exception as exc:  # noqa: BLE001 - 纠正失败不能让整条启动挂掉
        folder_state = {"ok": False, "changed": False,
                        "message": msg("launch.efmi_folder_check_failed", error=exc)}
        _state._append_log(config, "注入自检: " + str(folder_state["message"]))
    data = json.loads(config_path.read_text(encoding="utf-8"))
    importer = data.setdefault("Importers", {}).setdefault("EFMI", {}).setdefault("Importer", {})
    backup = config_path.with_suffix(config_path.suffix + ".mc.bak")
    if not backup.exists():
        shutil.copy2(config_path, backup)
    if enabled:
        targets = dlss5_injection_targets(config)
        importer["extra_libraries_enabled"] = True
        importer["extra_libraries"] = "\n".join(targets)
    else:
        targets = []
        importer["extra_libraries_enabled"] = False
        importer["extra_libraries"] = ""
    # 同步签名：不然 XXMI 判定为 unsecure setting 会弹 Reset/Keep，点 Reset 就清空注入列表
    importer["extra_libraries_signature"] = _signing.sign_xxmi_setting(config_path, importer["extra_libraries"])
    config_path.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")
    # Lite 一律不落这两个键：它们是 ReShade 侧的配置，写进去就占了共用数据根
    # （切回 Universal 时用户原来的值必须原样还在）。
    if persist and not edition.is_lite():
        config.dlss5_injection = enabled
        config.reshade_injection = "xxmi_extra" if enabled else "none"
        config.save()
    # ⚠️ 日志**不要**写成"DLSS5 注入"（2026-10-07 用户被它误导：「为什么我没开dlss5
    #    日志也说按dlss5」）。这里的 `targets` 是 **XXMI 的注入库**（`extra_libraries`）
    #    —— 即 **ReShade 底座 + EFMI**，**所有功能共用的地基**：
    #    DLSS5 神经渲染、第一人称、游戏内面板全靠这两条。
    #    它与「DLSS5 神经渲染」那个**开关**没有任何关系（关掉那个开关本条照样打印）。
    _state._append_log(
        config,
        "注入库已写入（"
        + ("EFMI，轻量版不含 ReShade" if edition.is_lite()
           else "ReShade 底座 + EFMI，DLSS5/第一人称共用")
        + f"）: {targets or '(注入库已清空)'}",
    )
    return {
        "ok": True,
        "enabled": enabled,
        "config_path": str(config_path),
        "backup": str(backup),
        "extra_libraries": targets,
        "importer_folder": folder_state,
    }
