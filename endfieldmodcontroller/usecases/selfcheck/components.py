# SPDX-License-Identifier: AGPL-3.0-only
r"""乳摇（SecondaryMotion）注入自检：开关关着就卸干净，开着就**部署 + （游戏在跑就注入一次）+ 判据 + 如实文案**。

判据（任务书 §5）：`DLL 在位 + 插件数据就绪 + 本次注入结果/插件自报状态`。
三级文案（`注入失败 / 注入成功但插件自报 DISABLED_SAFE / HOOKS_INSTALLED`）由乳摇用例层
（`usecases/sbm/models.describe_status`，经门面的 `describe`）统一产出 —— 这里只负责
"要不要做、做完怎么说"，不重复写一套判据。
"""
from __future__ import annotations

from typing import Any, Callable

from . import ports as _ports
from . import staging as _staging
from .report import Report


def _log(log: Callable[[str], None] | None, message: str) -> None:
    if log:
        log(message)


def check_controller(ports: _ports.Ports, config: Any, report: Report,
                     log: Callable[[str], None] | None = None) -> None:
    r"""`controller.ini` / `actions.tsv` 在不在（缺了就重新生成控制器与 staging）。"""
    controller_ini = config.controller_dir / "controller.ini"
    actions_tsv = config.controller_dir / "actions.tsv"
    if ports.files.is_file(controller_ini) and ports.files.is_file(actions_tsv):
        report.add("controller", True, "controller.ini / actions.tsv 已就位")
        return
    # ⚠ 空列表的语义是「全部激活」：selected_mods 为空时绝不能调 stage_and_prepare，
    # 否则会把整个 library stage 进 Mods，并把用户自己放进去的 Mod 全部清掉
    # （2026-09-27 实测：这个调用点导致"用控制器启动就崩、手动启动正常"，
    #  因为每次启动都因 controller.ini 缺失而重新 stage 全部 21 个 Mod）。
    if not config.effective_selected_mods:
        report.add("controller", True, "未选择任何 Mod，跳过控制器生成（Mods 目录保持原样）")
        return
    try:
        result = _staging.stage_and_prepare(ports, config, log=log)
        report.add("controller", True, f"已重铺 staging 与控制器文件（{result.get('patch_count', 0)} 个 Mod）", fixed=True)
        report.action("重铺 staging 与控制器文件")
    except Exception as exc:  # noqa: BLE001
        report.add("controller", False, f"重铺控制器文件失败: {exc}", manual=True)


def check_poser(ports: _ports.Ports, config: Any, report: Report,
                log: Callable[[str], None] | None = None) -> None:
    r"""Endfield Poser（摆姿 / MMD 播放插件）自检。

    与乳摇同一套注入机制（游戏目录 proxy + `plugin\\*.dll` 全量加载），区别在于它的
    文件由**上游自己的安装向导**写入 —— 我们只下载安装包（`runtime\poser`）再调向导，
    所以这里只做四件事：报状态、缺了就补齐、开关真正落地、把可读原因交给用户。
    """
    if not getattr(config, "poser_injection", True):
        # 开关关着 = 「进游戏不加载 Poser」。已经装了的**不停用不卸载**（用户可能是
        # 临时关掉），但已经被开关停用过、又新装了 dll 的，按开关停用掉。
        try:
            state = ports.components.poser_status(config, include_web=False)
            if state.get("installed"):
                result = ports.components.poser_set_enabled(config, False, log=log)
                if result.get("changed"):
                    report.add("poser", True, "已按开关停用 Poser（重命名 plugin\\poser.dll，可逆）", fixed=True)
                    report.action("停用 Poser（启动页开关已关闭）")
                    return
                report.add("poser", False, str(result.get("message") or "停用 Poser 失败"), manual=True)
                return
        except Exception as exc:  # noqa: BLE001
            report.add("poser", False, f"停用 Poser 失败: {exc}", manual=True)
            return
        report.add("poser", True, "已在启动页关闭 Endfield Poser")
        return

    state = ports.components.poser_status(config, include_web=False)
    if not state.get("pack_ready"):
        report.add(
            "poser", False,
            f"Endfield Poser 安装包未就位（{config.poser_path}）——"
            "依赖页点「自动安装/更新」，或再点一次「一键启动」会自动下载",
            manual=True,
        )
        return

    result = ports.components.poser_ensure_injection(config, log=log)
    for action in result.get("actions", []):
        report.action(f"Poser：{action}")
    state = result.get("state") or ports.components.poser_status(config, include_web=False)
    if result.get("ok"):
        detail = (f"plugin\\poser.dll + loader（{state.get('loader_kind') or '?'}）+ "
                  f"角色表情校准 {state.get('face_count', 0)} 份")
        others = state.get("other_plugins") or []
        if others:
            detail += f"；与 plugin 里的其它插件共存：{', '.join(others)}"
        report.add("poser", True, detail, fixed=bool(result.get("actions")))
        return
    report.add("poser", False, str(result.get("message") or "Poser 注入准备失败"), manual=True)


def check_eff(ports: _ports.Ports, config: Any, report: Report,
              log: Callable[[str], None] | None = None) -> None:
    """EFF（Endfield Framework）自检：关着可逆停用，开着自动部署到游戏 plugin/ 目录。"""
    if not getattr(config, "eff_injection", True):
        try:
            state = ports.components.eff_status(config)
            if state.get("installed"):
                result = ports.components.eff_set_enabled(config, False, log=log)
                if result.get("changed"):
                    report.add("eff", True, "已按开关停用 EFF（保留配置与 Mod）", fixed=True)
                    report.action("停用 EFF（启动页开关已关闭）")
                    return
                report.add("eff", False, str(result.get("message") or "停用 EFF 失败"), manual=True)
                return
        except Exception as exc:  # noqa: BLE001
            report.add("eff", False, f"停用 EFF 失败: {exc}", manual=True)
            return
        report.add("eff", True, "已在启动页关闭 EFF")
        return

    state = ports.components.eff_status(config)
    if not state.get("pack_ready"):
        report.add(
            "eff", False,
            f"EFF 安装包未就位（{config.eff_path}）——"
            "依赖页点「自动安装/更新」，或再点一次「一键启动」会自动下载",
            manual=True,
        )
        return

    result = ports.components.eff_ensure_injection(config, log=log)
    for action in result.get("actions", []):
        report.action(f"EFF：{action}")
    state = result.get("state") or ports.components.eff_status(config)
    if result.get("ok"):
        detail = f"EFF 已就位（当前 EFF Mod {state.get('mods_count', 0)} 个）"
        report.add("eff", True, detail, fixed=bool(result.get("actions")))
        return
    report.add("eff", False, str(result.get("message") or "EFF 注入准备失败"), manual=True)


def check_secondary_motion(ports: _ports.Ports, config: Any, report: Report,
                           log: Callable[[str], None] | None = None) -> None:
    r"""乳摇（SecondaryMotion）注入自检。

    开关关着 = 卸干净（`remove`）；开着 = **部署** +（**游戏在跑就注入一次**）+ 判据。
    判据：`DLL 在位 + 插件数据就绪 + 本次注入结果/插件自报状态`；文案三级如实（见门面 `describe`）。
    """
    if not config.secondary_motion_injection:
        # 开关关着 = 「乳摇不生效」。若游戏目录里还留着上次装进去的注入，顺手卸干净：
        # 否则会出现"界面关了、游戏里其实还在生效"，做干净本体对照测试时也会一直被它干扰。
        try:
            state = ports.components.secondary_motion_status(config)
            if state.get("injected") or state.get("plugin_exists"):
                result = ports.components.secondary_motion_remove(config, log=log)
                count = len(result.get("actions") or [])
                report.add("sbm", True, f"已按开关关闭乳摇注入（移走 {count} 项）", fixed=True)
                report.action("卸掉乳摇注入（开关已关闭）")
                return
        except Exception as exc:  # noqa: BLE001
            report.add("sbm", False, f"卸掉乳摇注入失败: {exc}", manual=True)
            return
        report.add("sbm", True, "已在设置里关闭乳摇注入自检")
        return

    # 注入源现在是「随包 assets 优先、乳摇工具目录可选」，所以**不再要求用户先配好工具目录**
    # —— 直接尝试补齐即可（2026-09-29 用户反馈）。
    result = ports.components.secondary_motion_ensure(config, log=log)
    if not result.get("ok") and not result.get("actions"):
        report.add("sbm", False, str(result.get("message") or "sbm 注入准备失败"), manual=True)
        return
    if result.get("warnings"):
        report.add("sbm", False, "; ".join(result["warnings"]), manual=True)
        return
    for action in result.get("actions", []):
        report.action(f"乳摇：{action}")

    # ★ 本卡（2026-12-12）：部署完再看"游戏在跑吗"—— 在跑就**同步注入一次**（不等进程），
    #   注入结果与插件自报状态一起进判据（以前这里只看"注入库那份 DLL 在不在"）。
    state = ports.components.secondary_motion_status(config)
    if state.get("dll_exists") and state.get("data_ready"):
        try:
            attempt = ports.components.secondary_motion_inject_once(config, log=log)
        except Exception as exc:  # noqa: BLE001 —— 注入失败只记日志与状态，绝不拦启动
            attempt = {"attempted": False, "actions": []}
            _log(log, f"WARN 乳摇注入一次失败（不影响启动）: {exc}")
        for extra in (attempt or {}).get("actions") or []:
            report.action(f"乳摇：{extra}")
    verdict = ports.components.secondary_motion_describe(config)
    ok = bool(verdict.get("ok"))
    report.add("sbm", ok, str(verdict.get("message") or ""),
               fixed=bool(result.get("actions")), manual=not ok)


def check_jiggle_efmi(ports: _ports.Ports, config: Any, report: Report,
                      log: Callable[[str], None] | None = None) -> None:
    r"""EndfieldJiggle（触摸形变 Mod）自检：**只读识别**，不装、不下载、不报错。

    2026-12-12 用户拍板：它是**一个普通 Mod 目录** —— 由用户自己从上游下载后拖进库，
    本程序只把它识别出来（缺 sidecar 就归一、旧版铺在 Mods 顶层的那份就地收编）。

    三种结局：
      * 库里有 ⇒ 报版本（勾选状态归用户，这里不去改）；
      * 库里没有 ⇒ ok=True，说「这是可选 Mod，去上游仓库下载后拖进库即可识别」；
      * 归一/状态读取出错 ⇒ 也只记一条不拦启动（它不是启动前置条件）。
    """
    try:
        result = ports.components.touch_mod_ensure_in_library(config, log=log)
        state = ports.components.touch_mod_status(config)
    except Exception as exc:  # noqa: BLE001 —— 可选 Mod，读不出来不该拦启动
        report.add("jiggle_efmi", True,
                   f"EndfieldJiggle（触摸形变 Mod）状态读取失败（不影响启动）: {exc}")
        return
    if result.get("changed"):
        report.action("EndfieldJiggle：" + str(result.get("message") or "已识别进库"))
    if not state.get("in_library"):
        report.add("jiggle_efmi", True,
                   "EndfieldJiggle（触摸形变 Mod）未安装 —— 这是可选 Mod，"
                   "到上游仓库下载后拖进 Mod 库即可识别")
        return
    report.add("jiggle_efmi", True, jiggle_detail(state), fixed=bool(result.get("changed")))


def jiggle_detail(state: dict[str, Any]) -> str:
    r"""EndfieldJiggle 就位后的自检说明（**只说在不在、什么版本、勾没勾**）。

    ⚠️ 不承诺"装了就一定有效果"：它的 `Passes.ini` 是 12 组 ShaderRegex（按游戏着色器
    反汇编文本匹配），游戏更新重编译着色器就可能失配；真实判据在游戏内：按
    `Ctrl+Shift+F9` 看是否出现 `EJ: NO COMPATIBLE NATIVE PROGRAM`。
    """
    detail = "已在 Mod 库"
    if state.get("version"):
        detail += f"（v{state['version']}）"
    detail += "；「辅助 Mod」页勾选后一键启动会铺进 EFMI\\Mods"
    if not state.get("selected"):
        detail += "（当前未勾选，不会进游戏）"
    return detail
