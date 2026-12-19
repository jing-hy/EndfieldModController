# SPDX-License-Identifier: AGPL-3.0-only
"""子插件状态与装卸（DLSS5 / 乳摇 / Poser / 组件更新）。"""
from __future__ import annotations

from typing import Any

from ... import core, dlss5_fetcher, edition, launcher, reshade

from ...usecases.library import touch_mod
from ...messages import msg
from ...usecases.session import components as uc_components
from ...usecases.session import preflight as uc_preflight


class PluginsMixin:
    """子插件状态与装卸（DLSS5 / 乳摇 / Poser / 组件更新）。（方法与 js_api 一一对应，跨 mixin 用 self 调用。）"""

    def component_addon_status(self) -> dict[str, Any]:
        """两个插件（DLSS5 / 第一人称）的 addon 启停状态。

        config 那份回读走 components.addon_config_echo —— 与首屏 get_state 用**同一张表**：
        以前这里硬编码两个键、get_state 走另一个方法，字段加在一处、另一处还是旧的
        （2026-10-06 因此连错两次）。
        """
        from ... import launcher

        return {"status": launcher.component_addon_status(self.config),
                "config": uc_components.addon_config_echo(self.config)}

    def download_reshade(self, version: str = reshade.DEFAULT_VERSION) -> dict[str, Any]:
        # Lite 不含 ReShade：连下载都不做（本版本没有这个能力，也不写配置）。
        if edition.is_lite():
            return {"ok": False, "message": uc_preflight.LITE_RESHADE_REFUSAL}
        result = reshade.download_reshade(self.config.reshade_runtime_path, version)
        if not self.config.reshade_dll:
            self.config.reshade_dll = self.config.store_path(result["dll"])
            self.config.save()
        return result

    def dlss5_status(self) -> dict[str, Any]:
        """当前 XXMI 注入库状态：是否已开、内容是什么、底座文件在不在。"""
        return launcher.dlss5_injection_status(self.config)

    def set_dlss5_injection(self, enabled: bool = True) -> dict[str, Any]:
        """快捷切换：开=注入 d3d12.dll（DLSS5+第一人称+Mod），关=只跑服装 Mod。"""
        self.session_ports.observe.log(f"set_dlss5_injection(enabled={enabled}) requested from UI")
        try:
            return launcher.configure_dlss5_injection(self.config, enabled=bool(enabled))
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"注入库开关失败：{exc}")
            raise

    # ------------------------------------------------------------------
    # 乳摇插件（SecondaryMotion，第三方工具，本程序只做集成与启动）
    # ------------------------------------------------------------------

    def secondary_motion_status(self) -> dict[str, Any]:
        from ... import secondary_motion

        return secondary_motion.status(self.config)

    def secondary_motion_install(self) -> dict[str, Any]:
        from ... import secondary_motion

        self.session_ports.observe.log("补齐乳摇注入 requested from UI")
        result = secondary_motion.ensure_injection(
            self.config, log=self.session_ports.observe.log)
        return self._persist_injection_switch("secondary_motion_injection", True, result)

    def secondary_motion_uninstall(self) -> dict[str, Any]:
        from ... import secondary_motion

        self.session_ports.observe.log("卸载乳摇注入 requested from UI")
        result = secondary_motion.remove_injection(
            self.config, log=self.session_ports.observe.log)
        return self._persist_injection_switch("secondary_motion_injection", False, result)

    def jiggle_efmi_status(self) -> dict[str, Any]:
        """EndfieldJiggle（触摸形变 Mod）：在不在库、在哪个目录、什么版本、勾没勾。

        ⚠️ 2026-12-12（卡 #40）：本程序**不再代为下载它** —— 它是 XXMI/EFMI 框架下的一个
        普通 Mod 目录，由用户自己从上游下载后拖进库；这里只报识别结果（只读）。
        """
        return core.touch_mod_status(self.config)

    def open_jiggle_efmi_upstream(self) -> dict[str, Any]:
        """设置页入口：打开上游仓库（用户自己去那里下载，拖进库即可被识别）。"""
        return self.open_external(touch_mod.UPSTREAM_URL)

    # ------------------------------------------------------------------
    # Endfield Poser（摆姿 / MMD 播放插件，第三方工具，本程序只做集成）
    #   上游 AGPL-3.0：我们只下载它的官方安装包并调用它自己的安装向导，
    #   不随包分发其二进制；摆姿与播放仍然用它自己的面板 / 摆姿页。
    # ------------------------------------------------------------------

    def poser_status(self) -> dict[str, Any]:
        from ... import poser

        return poser.status(self.config)

    def poser_install(self) -> dict[str, Any]:
        """装/修：安装包不在位才去取，然后在位就交给它自己的向导补游戏目录里的文件。

        ⚠️ **2026-10-03 第二次修（用户：「mmd 的 Mod 的开关关了之后再点就打不开了」）**：

        * 第一次修的是"开关守卫拦住显式指令" —— runtime_deps.ensure_poser 有一道
          「开关关着就跳过」的守卫（那是给**一键启动**用的，免得用户关掉后下次启动又装回来），
          而用户**亲手点**开关打开时也被它拦住，只回一句「用户已关闭「摆姿 / MMD 播放」开关」。
        * 但当时改成了无条件 force=True，**副作用是每点一次"开"都要重新下载整个安装包**
          （ensure_poser 的 up_to_date 短路带 not force）—— 网络一慢/一断，开关就还是
          "打不开"，而用户其实**本地早就装好了**。

        所以正确的语义是分开的（判据见预检用例层 poser_needs_pack）：
          * **本地安装包已在位** ⇒ 一个字节都不下，直接进 ensure_injection（它会自己按
            _payload_present 判断、缺文件才跑上游向导）；
          * **本地没有** ⇒ 才去下载，这时必须 force=True 绕开开关守卫（用户是显式点击）。
        "要不要**更新**到最新版"是依赖页那个入口的事（那里才是 force 全量检查）。
        """
        from ... import poser

        self.session_ports.observe.log("安装/修复 Endfield Poser requested from UI")
        log = self.session_ports.observe.log
        pack: dict[str, Any] | None = None
        if uc_preflight.poser_needs_pack(
                poser.status(self.config, include_web=False).get("pack_ready")):
            pack = poser.ensure_pack(self.config, log=log, force=True)
        else:
            self.session_ports.observe.log(
                "Poser 安装包已在位 → 不下载，直接补游戏目录里的文件")
        if uc_preflight.poser_pack_failed(pack):
            return dict(pack or {})
        result = poser.ensure_injection(self.config, log=log)
        if pack is not None:
            result["pack"] = pack
        return self._persist_injection_switch("poser_injection", True, result)

    def poser_uninstall(self) -> dict[str, Any]:
        from ... import poser

        self.session_ports.observe.log("卸载 Endfield Poser requested from UI")
        result = poser.remove_injection(self.config, log=self.session_ports.observe.log)
        return self._persist_injection_switch("poser_injection", False, result)

    def set_poser_enabled(self, enabled: bool = True) -> dict[str, Any]:
        """开关落地：重命名 plugin\\poser.dll（可逆、不动 proxy、不动其它插件）。

        ⚠️ 用户 2026-10-03：「这两个按钮关不掉」—— 与乳摇同一根因：动作做了但
        poser_injection 没写，前端 loadSettings() 一重灌就弹回「已开启」。
        统一走 _persist_injection_switch 落配置（判据在预检用例层 persist_decision）。
        """
        from ... import poser

        self.session_ports.observe.log(f"Endfield Poser 开关 → {bool(enabled)} requested from UI")
        result = poser.set_enabled(
            self.config, bool(enabled), log=self.session_ports.observe.log)
        return self._persist_injection_switch("poser_injection", bool(enabled), result)

    # ------------------------------------------------------------------
    # EFF（Endfield Framework）
    # ------------------------------------------------------------------

    def eff_status(self) -> dict[str, Any]:
        from ... import eff

        return eff.status(self.config)

    def eff_install(self) -> dict[str, Any]:
        from ... import eff

        self.session_ports.observe.log("安装/修复 EFF requested from UI")
        log = self.session_ports.observe.log
        pack: dict[str, Any] | None = None
        if uc_preflight.poser_needs_pack(eff.status(self.config).get("pack_ready")):
            pack = eff.ensure_pack(self.config, log=log, force=True)
        else:
            self.session_ports.observe.log("EFF 安装包已在位 → 不下载，直接部署到游戏目录")
        if uc_preflight.poser_pack_failed(pack):
            return dict(pack or {})
        result = eff.ensure_injection(self.config, log=log)
        if pack is not None:
            result["pack"] = pack
        return self._persist_injection_switch("eff_injection", True, result)

    def set_eff_enabled(self, enabled: bool = True) -> dict[str, Any]:
        from ... import eff

        self.session_ports.observe.log(f"EFF 开关 → {bool(enabled)} requested from UI")
        result = eff.set_enabled(
            self.config, bool(enabled), log=self.session_ports.observe.log)
        persisted = self._persist_injection_switch("eff_injection", bool(enabled), result)
        if self.config.xxmi_launcher_path is not None:
            try:
                launcher.configure_dlss5_injection(self.config, enabled=True, persist=False)
            except Exception as exc:  # noqa: BLE001
                self.session_ports.observe.log(f"刷新 XXMI 注入库失败（忽略）：{exc}", level="WARN")
        return persisted

    def open_poser_web_ui(self) -> dict[str, Any]:
        """打开它自带的摆姿页（http://127.0.0.1:18923）——只读状态，不代它下写操作。"""
        from ... import poser

        self.session_ports.observe.log("打开 Poser 摆姿页 requested from UI")
        return poser.open_web_ui(self.config)

    def poser_log_tail(self, lines: int = 40) -> dict[str, Any]:
        """给界面的「打开 Poser 日志」用：读游戏目录里的 plugin\\poser_log.txt。"""
        from ... import poser

        game = poser.game_dir(self.config)
        if game is None:
            return {"ok": False, "message": msg("game.game_dir_not_found"), "lines": [], "path": ""}
        path = game / "plugin" / poser.LOG_NAME
        if not path.is_file():
            # 「功能还没用过」不是错误（用户 2026-11-29：「有些功能没用过，只提示」）：
            # 返回 ok=True + missing=True，前端按普通提示展示 —— 以前这里回 ok=False，
            # 设置页的 run() 每次都弹一条**红色** toast，连点几次就把界面糊满一屏。
            return uc_preflight.poser_log_missing(path)
        try:
            content = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return uc_preflight.poser_log_unreadable("文件被占用或没有读取权限", path)
        return {"ok": True, "path": str(path),
                "lines": content[-max(1, int(lines)):], "message": ""}

    # ------------------------------------------------------------------
    # 组件更新（更新页与依赖页共用）
    # ------------------------------------------------------------------

    def _component_rows(self, report: dict[str, Any]) -> list[dict[str, Any]]:
        """把 updates.check_updates() 的分段结果压成一张**列表**（前端直接渲染）。

        表与判据在预检用例层 update_component_rows，这里只把「显示名表」递进去。
        """
        return uc_preflight.update_component_rows(report, self._COMPONENT_DISPLAY)

    def check_component_updates(self) -> dict[str, Any]:
        from ... import updates

        self.session_ports.observe.log("检查组件更新 requested from UI")
        report = updates.check_updates(
            self.config, log=self.session_ports.observe.log)
        # DLSS5 组件（ReShade 底座 / DLSS5-Feeder / iMMERSE）也一并检查（Lite 版不含）
        if not edition.is_lite():
            try:
                report["dlss5"] = dlss5_fetcher.check_updates(
                    self.config, log=self.session_ports.observe.log)
            except Exception as exc:  # noqa: BLE001
                report.setdefault("errors", []).append(f"DLSS5 组件检查失败：{exc}")
        # 同时给一份**列表**（前端"检查组件更新"/"检查状态"都按 components 渲染）
        report["components"] = self._component_rows(report)
        return report

    def _sync_firstperson_ini_after_install(self) -> dict[str, Any]:
        """组件装完后**立刻**把第一人称的设置写进"生效那份" ReShade.ini。

        用户 2026-10-04 原话：「这个要加进一键下载流程里，**每次下载第一人称 mod 时都要改**」。

        为什么不能只靠一键启动：依赖页点「一键安装/更新全部组件」之后，用户完全可能
        **直接进游戏**（不走一键启动）—— 而那时生效那份（runtime\\reshade\\ReShade.ini，
        由 RESHADE_BASE_PATH_OVERRIDE 决定）里还可能是插件写的出厂值
        （Language=0 英文、Font= 空 ⇒ 中文画方块），第一人称就成了英文。
        下载/安装完组件就写一次，等于"装好即中文"。

        幂等：只补差异（缺段补段、缺键补键），改前留 .bak-before-enhancer-sync，
        已设过的非空字体不会被覆盖。失败不影响安装结果（写 ini 失败不该把"安装成功"变成失败）。
        """
        try:
            result = launcher.sync_effective_reshade_ini(
                self.config, log=self.session_ports.observe.log)
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"第一人称设置同步失败（忽略）：{exc}", level="WARN")
            return {}
        self._note_if(uc_preflight.firstperson_sync_log(result))
        return result

    def install_dlss5_component(self, key: str, force: bool = False) -> dict[str, Any]:
        """单项安装/更新一个 DLSS5 组件（依赖页与更新页共用）。"""
        self.session_ports.observe.log(f"安装 DLSS5 组件 {key} requested from UI")
        try:
            result = dlss5_fetcher.install(
                self.config, key,
                log=self.session_ports.observe.log,
                force=force,
            )
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"安装 {key} 失败：{exc}")
            return uc_preflight.component_install_failed(key, exc)
        self.session_ports.observe.log(f"安装 {key}: {result.get('message', '')}")
        # 「每次下载第一人称 mod 时都要改」（用户 2026-10-04）：装完立刻把
        # [endfield-enhancer]（中文 + 与 EFMI 共存必需项）写进**生效那份** ini，
        # 这样不点一键启动、直接进游戏也是中文。幂等，且失败不影响安装结果。
        self._sync_firstperson_ini_after_install()
        return result

    def install_all_new_components(self) -> list[dict[str, Any]]:
        """把"不随包分发"的在线组件一次装齐（缺什么装什么）。"""
        from ... import runtime_deps

        self.session_ports.observe.log("一键安装全部在线组件 requested from UI")
        results = dlss5_fetcher.ensure_all(
            self.config,
            log=self.session_ports.observe.log,
            only_missing=False,
        )
        if self.config.use_builtin_runtime:
            try:
                for item in runtime_deps.ensure_all(self.config):
                    results.append({"key": item.key, "status": item.status,
                                    "message": item.message})
            except Exception as exc:  # noqa: BLE001
                results.append({"key": "builtin", "status": "失败",
                                "message": str(exc)})
        self._sync_firstperson_ini_after_install()
        return results

    def update_component(self, name: str, url: str = "") -> dict[str, Any]:
        """按名字更新一个组件。

        「这个名字走哪条门面」写在预检用例层（update_component_target）：以前是三个平铺的
        if，接新组件时容易只改一处；认不出的名字要**如实拒绝**，而不是静默成功。
        """
        from ... import updates

        self.session_ports.observe.log(f"更新组件 {name} requested from UI")
        target = uc_preflight.update_component_target(str(name))
        try:
            if target == "reshade":
                # 走 dlss5_fetcher（纯标准库解包，不再依赖系统 7z.exe；
                # 旧的 updates.update_reshade_base 在没有 7z 的机器上直接失败）
                result = dlss5_fetcher.install(
                    self.config, "reshade_base",
                    log=self.session_ports.observe.log,
                )
                return {
                    "ok": bool(result.get("ok")),
                    "version": result.get("version", ""),
                    "message": result.get("message", ""),
                    "note": result.get("note", ""),
                    "changed": bool(result.get("changed")),
                }
            if target == "secondary_motion":
                return updates.update_secondary_motion(
                    self.config, url=url, log=self.session_ports.observe.log)
            if target == "poser":
                result = updates.update_poser(self.config, url=url,
                                              log=self.session_ports.observe.log)
                return {
                    "ok": bool(result.get("ok")),
                    "version": str(result.get("version") or ""),
                    "message": str(result.get("message") or ""),
                    "note": str(result.get("note") or ""),
                    "changed": bool(result.get("changed", result.get("ok"))),
                }
            if target == "eff":
                result = updates.update_eff(self.config, url=url,
                                            log=self.session_ports.observe.log)
                return {
                    "ok": bool(result.get("ok")),
                    "version": str(result.get("version") or ""),
                    "message": str(result.get("message") or ""),
                    "note": str(result.get("note") or ""),
                    "changed": bool(result.get("changed", result.get("ok"))),
                }
            if target == "rabbitfx":
                from ... import rabbitfx

                result = rabbitfx.ensure_bundled(self.config,
                                                 log=self.session_ports.observe.log)
                status = str(result.get("status") or "")
                changed = status in ("installed", "updated")
                return {
                    "ok": bool(result.get("ok")),
                    "version": str(result.get("version")
                                   or result.get("bundled_version") or ""),
                    "message": str(result.get("message") or status),
                    "note": str(result.get("message") or ""),
                    "changed": changed,
                }
        except Exception as exc:  # noqa: BLE001
            self.session_ports.observe.log(f"更新 {name} 失败：{exc}")
            return {"ok": False, "message": uc_preflight.failure_text(msg("component.update_action", name=name), exc)}
        return uc_preflight.unknown_component(str(name))
