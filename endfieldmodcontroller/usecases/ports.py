# SPDX-License-Identifier: AGPL-3.0-only
"""启动编排要用的端口（**由用例层声明**，接口层实现，组合根注入）。

这一层只描述"为了让流程跑起来需要外部提供哪些能力"，不关心怎么实现。
```text
usecases/bootstrap.py   （顺序与判断）
        ↓ 只依赖
usecases/ports.py       （本文件：Protocol）
        ↑ 实现
adapters/launch_ports.py（薄转发到 launch/* 与既有顶层模块）
```
⚠️ 本文件不 import `adapters/` 也不 import `launch/`（红线测试钉住）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Mapping, Protocol

from ..config import AppConfig

#: 日志回调（与既有模块的 `log=` 约定一致）。
Logger = Callable[[str], None]
#: `runtime_deps.ensure_all` 的进度回调：(当前, 总数, 组件 key, 状态)。
Progress = Callable[[int, int, str, str], None]


class Processes(Protocol):
    """进程与进程句柄：查在不在跑、收掉挡路的、拉起新的。"""

    def check_game_multi_instance(self, config: AppConfig) -> dict[str, Any]: ...

    def xxmi_process_running(self, config: AppConfig) -> bool: ...

    def stop_gryphlink_launcher(self, config: AppConfig) -> None: ...

    def stop_locked_files_processes(self, config: AppConfig) -> list[str]: ...

    def spawn(self, config: AppConfig, command: list[str], cwd: str,
              env: dict[str, str]) -> Any: ...

    def startfile(self, path: str) -> None: ...


class Environment(Protocol):
    """进程级环境：环境变量、版本形态、提权状态、平台。"""

    def environ(self) -> Mapping[str, str]: ...

    def is_lite(self) -> bool: ...

    def is_frozen(self) -> bool: ...

    def is_admin(self) -> bool: ...

    def os_name(self) -> str: ...


class Files(Protocol):
    """磁盘侧动作：建目录、校验配置、重铺 staging、写 ReShade 底座、补依赖。"""

    def ensure_dirs(self, config: AppConfig) -> None: ...

    def validate_config(self, config: AppConfig) -> list[str]: ...

    def align_staging(self, config: AppConfig) -> dict[str, Any]:
        """把中转 Mod 目录对齐到**本次生效那个 EFMI** 的 `Mods`（幂等，返回动作）。

        为什么必须每次启动都跑（而不是只在加载/保存时）：旧配置可能本来就内外混用
        （用户升级前就是这个状态），而"加载时纠正"只在**读配置的那一次**发生 ——
        升级后第一次启动如果先于读取就被拉起，混用状态会一路带进游戏
        （2026-12-13 现场：Mod 铺外部、游戏读内置 ⇒ 一个都不显示）。
        所以启动链路里**每一次**都要核一遍：能改就改（并记一条日志），
        改不了（撞库 / 找不到生效 EFMI）就交给紧随其后的校验拦住。
        """

    def controller_actions_present(self, config: AppConfig) -> bool: ...

    def stage_and_prepare(
        self,
        config: AppConfig,
        *,
        selected_ids: list[str],
        hotkey_takeover: bool,
        allow_same_character: bool,
        prefer_internal_dependencies: bool,
        log: Logger,
    ) -> None: ...

    def install_missing_dependencies(self, config: AppConfig) -> list[dict[str, Any]]: ...

    def update_all_dependencies(self, config: AppConfig) -> list[dict[str, Any]]: ...

    def prepare_reshade_runtime(self, config: AppConfig,
                                controller_dir: Path) -> dict[str, Any]: ...

    def sync_effective_reshade_ini(self, config: AppConfig,
                                   log: Logger) -> dict[str, Any]: ...


class ThirdParty(Protocol):
    """第三方组件（XXMI / EFMI / ReShade / 游戏目录）的检测与铺设。"""

    def resolve_hotkey_takeover(self, config: AppConfig) -> bool: ...

    def ensure_builtin_runtime(self, config: AppConfig,
                               progress: Progress) -> list[Any]: ...

    def detect_game_dir(self, config: AppConfig) -> Path | None: ...

    def detect_existing_reshade(self, config: AppConfig) -> dict[str, Any] | None: ...

    def ensure_injections(self, config: AppConfig) -> dict[str, Any]: ...

    def ensure_efmi_early_includes(self, config: AppConfig) -> bool: ...

    def check_integrity(self, config: AppConfig) -> dict[str, Any]: ...

    def repair_integrity(self, config: AppConfig, log: Logger) -> dict[str, Any]: ...

    def configure_dlss5_injection(self, config: AppConfig, enabled: bool) -> Any: ...

    def apply_minimal_injection(self, config: AppConfig, log: Logger) -> Any: ...

    def set_component_addons(self, config: AppConfig, component: str, enabled: bool) -> Any: ...

    def preflight_baseline(self, config: AppConfig, log: Logger) -> dict[str, Any]: ...

    def check_and_clean_pso(self, log: Logger) -> dict[str, Any]: ...

    def auto_clean_before_launch(self, config: AppConfig, log: Logger) -> dict[str, Any]: ...

    def injection_snapshot(self, config: AppConfig) -> set[str]: ...

    def ensure_touch_mod_in_library(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        """触摸形变 Mod（EndfieldJiggle）的**识别 + 归一 + 本地收编**（不下载、不安装）。"""
        ...

    def import_manual_mods(self, config: AppConfig, log: Logger) -> dict[str, Any]:
        """收编手动放进 Mods 的 Mod。

        返回 `{"ok": bool, "guard": bool, "error": str, "result": dict}`：
        `guard=True` 表示"staging 与 Mod 库重叠，拒绝执行"（硬规则，只记日志不中断），
        其余失败为普通错误。用例据此决定写哪一条日志 —— 异常类型不出接口层。
        """
        ...

    def deploy_panel(self, config: AppConfig, controller_dir: Path, log: Logger) -> Any: ...

    def ensure_xxmi_available(self, config: AppConfig) -> dict[str, Any]: ...

    def ensure_xxmi_game_folder(self, config: AppConfig, log: Logger) -> dict[str, Any]: ...

    def usable_launcher(self, config: AppConfig) -> Path | None: ...

    def xxmi_command(self, config: AppConfig, *, nogui: bool) -> list[str]: ...


class Observe(Protocol):
    """观测出口：启动日志、阶段文案、快照、注入时间线、进程/崩溃监视。"""

    def log(self, config: AppConfig, message: str) -> None: ...

    def set_stage(self, text: str) -> None: ...

    def begin_launch(self, config: AppConfig, mode: str, game_dir: Path | None) -> None: ...

    def log_runtime_snapshot(self, config: AppConfig, game_dir: Path | None) -> None: ...

    def record_injection_timeline(self, config: AppConfig, phase: str) -> None: ...

    def start_process_monitor(self, config: AppConfig, game_dir: Path | None,
                              timeout: float) -> None: ...

    def start_secondary_motion_injection(self, config: AppConfig, log: Logger) -> None:
        """乳摇（sbm.dll）由控制器直接注入：后台等待游戏进程与 IL2CPP，再远程线程 LoadLibraryW。

        与 `start_process_monitor` 同一处启动（拉起 XXMI 之后），**不阻塞启动**：
        注入失败/超时只记日志与状态，绝不拦启动、不弹框。
        """
        ...

    def start_crash_watch(self, config: AppConfig, log: Logger) -> None: ...


class Ports(Protocol):
    """组合根注入给用例的一整组端口（只声明形状；载体由接口层提供，不反向依赖本层）。"""

    processes: Processes
    environment: Environment
    files: Files
    thirdparty: ThirdParty
    observe: Observe
