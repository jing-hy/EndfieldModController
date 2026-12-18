# SPDX-License-Identifier: AGPL-3.0-only
"""组件清单与"要不要装"的判断（**清单与判断，不碰 IO**）。

依赖页、一键启动、自检读的是同一份清单与同一条"要不要联网"的判据 ——
所以它住在这里，接口层与门面都只是 re-export。

⚠️ 本模块只用 `config`（数据模型）与自己声明的端口：
文件在不在、进程开没开、日志怎么写，一律 `ports.*`。
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ...config import AppConfig

from . import ports as _ports


@dataclass
class BuiltinResult:
    """一个组件的安装结果（`ensure_all` 与依赖页共同的结构）。"""

    key: str
    status: str
    message: str = ""
    version: str = ""
    path: str = ""


@dataclass(frozen=True)
class Component:
    """一个内置组件 —— **清单只写在这里**：key / display 名 / 离线包键。

    离线键与 key 目前同名，但仍然显式写出来：离线包的 `manifest.json` 是外部契约，
    哪天它改了键名，改这一处即可，不用去三个安装器里找。
    """

    key: str
    display: str
    offline_key: str


COMPONENTS: tuple[Component, ...] = (
    Component("XXMI", "XXMI Launcher", "XXMI"),
    Component("XXMI-Libs", "XXMI Libraries (d3d11.dll)", "XXMI-Libs"),
    Component("EFMI", "EFMI Package", "EFMI"),
    Component("EFF", "EFF (Endfield Framework)", "EFF"),
    Component("Poser", "Endfield Poser (摆姿 / MMD 播放)", "Poser"),
    Component("Streamline", "Streamline 运行库（多帧生成）", "Streamline"),
)
BY_KEY: dict[str, Component] = {component.key: component for component in COMPONENTS}


def points_at_builtin(config: AppConfig, value: str) -> bool:
    """这个字段"还是我们自动填的"吗？—— 空值、或路径落在内置 runtime 下都算。

    用途：区分「用户自己指定了外部 XXMI」与「我们上一轮自动填的内置路径」。
    只有前者之外的情况才允许被安装流程改写：用户明确填了外部 XXMI 时**绝不能覆盖**
    （issue #4：他刚改好的路径会在每次内置组件更新后被改回内置，表现为"设置自己变回去"）。
    相对路径（`runtime/builtin/...`）按数据根解析，所以内置写法同样判为 True。
    """
    if not str(value or "").strip():
        return True
    try:
        resolved = Path(config.resolve_path(value))
    except (OSError, ValueError):
        return False
    try:
        resolved.relative_to(config.builtin_runtime_path)
        return True
    except ValueError:
        return False


def auto_update_enabled(config: AppConfig) -> bool:
    """用户有没有打开「自动更新依赖」。

    ⚠️ 关着的时候**一律不自动下载**（2026-10-03 用户：「自动更新应该弹窗跳转到依赖页下载」）——
    只如实报告"有新版本"，由前端弹窗引导他去依赖页手动更新。
    """
    return bool(getattr(config, "auto_update_dependencies", False))


def xxmi_target_root(ports: _ports.Ports, config: AppConfig) -> tuple[Path, bool]:
    """**更新要打进哪个 XXMI 根目录**，第二个值是"这是用户自己那份（外部）吗"。

    用户 2026-10-16 原话：「**只要指向的 xxmi 就也包含更新**」。

    ⚠️ 为什么非改不可（反馈者诊断包 `diagnostics-20261015-233155`）：`xxmi_launcher`
    指向外部那份时，我们**一直只更新内置副本** `runtime\\builtin\\XXMI`（那是 issue #4
    的约定：不许劫持他指定的路径）。于是依赖页显示「XXMI 已安装 v2.4.7」，而他启动游戏
    用的是 `D:\\XXMI`（里面记着 `deployed_version = 2.4.1`）—— 更新了 58 MB，
    **他实际在跑的那份一点没变**，用户看到的结论就是「更新不了 / 更新了没用」。

    判据：`xxmi_launcher` 留空或落在内置 runtime 下 ⇒ 内置那份；否则用**他指定的 exe
    所在的那棵 XXMI 树**（便携布局是 `<根>\\Resources\\Bin\\XXMI Launcher.exe`）。
    """
    builtin = config.builtin_runtime_path / "XXMI"
    if points_at_builtin(config, config.xxmi_launcher):
        return builtin, False
    launcher = config.xxmi_launcher_path
    if launcher is None:
        return builtin, False
    launcher = Path(launcher)
    # 逐级上溯找那棵"像 XXMI 根"的目录（`Resources\\` 或根部的 `XXMI Launcher Config.json`）
    for parent in (launcher.parent.parent.parent, launcher.parent.parent, launcher.parent):
        if ports.targets.looks_like_xxmi_root(parent):
            return parent, True
    return launcher.parent, True


def efmi_target_root(ports: _ports.Ports, config: AppConfig, xxmi_root: Path, *,
                     external: bool) -> Path:
    """EFMI 包要装进哪个目录 —— **他实际在用的那个**（XXMI 配置里的 `importer_folder`）。

    EFMI 的落点**不一定是** `<XXMI 根>\\EFMI`：反馈者把 EFMI 装在了 `D:\\EFMI`
    （XXMI 配置 `EFMI.importer_folder = 'D:/EFMI'`，staging 也指向 `D:\\EFMI\\Mods`）。
    所谓"更新 EFMI"只有打进那个目录才算数。

    保守判据（拿不准就退回 `<XXMI 根>\\EFMI`）：目录存在、不在 Mod 库里、且**像 EFMI**
    （有 `d3d11.dll` 或 `Core\\EFMI\\main.ini`）—— 配置被指到 Mod 库那类现场不会把
    安装包铺进用户库（`library/` 只读是红线）。
    """
    fallback = xxmi_root / "EFMI"
    if not external:
        return fallback
    try:
        state = ports.launcher.importer_folder(config)
        folder = state.get("path")
        if folder is None:
            return fallback
        folder = Path(folder)
        if not ports.files.is_dir(folder):
            return fallback
        if not (ports.files.is_file(folder / "d3d11.dll")
                or ports.files.is_file(folder / "Core" / "EFMI" / "main.ini")):
            return fallback
        if ports.files.library_conflict(config.library_path, folder):
            return fallback
        return folder
    except Exception:  # noqa: BLE001 - 读不到配置就按默认布局装
        return fallback


def skip_online_check(
    ports: _ports.Ports,
    config: AppConfig,
    key: str,
    marker: dict,
    path: object,
    local_version: str,
    progress: _ports.Progress = None,
    index: int = 0,
    *,
    force: bool = False,
) -> BuiltinResult | None:
    """「自动更新依赖」关着 + 本地就位 ⇒ **一次网络都不发**，直接算"已是最新"。

    ⚠️ 2026-10-03 用户实测（原话：「为什么真正启动这么慢，在干什么，日志也没有」）：
    点一次「一键启动」花了 **62 秒**，日志里是

        23:37:00 builtin XXMI: start → checking → up_to_date   （1.8s）
        23:37:02 XXMI-Libs                                     （1.4s）
        23:37:03 EFMI                                          （1.3s）
        23:37:05 builtin Poser: start
        23:37:59 builtin Poser: installed                      ← **54 秒在下载新版**

    而他的「自动更新依赖」是**关着**的 —— `ensure_xxmi` 早就尊重这个开关（只报告不下载），
    可 `ensure_xxmi_libs` / `ensure_efmi` / `ensure_poser` **都没写这条判断**，
    于是上游一发新版，启动流程就**静默下载几十 MB**，用户看到的就是"卡住、日志也不动"。

    现在统一：**关着自动更新 + 本地已就位 ⇒ 一个请求都不发**。
    想检查有没有新版：依赖页的「检查状态（不下载）」（`updates.check_updates`）才联网；
    用户在依赖页亲手点「一键更新全部组件」走 `force=True`，照旧真的更新。
    """
    if force:
        return None                      # 显式更新：一律照旧（真的联网、真的下载）
    if auto_update_enabled(config):
        return None
    message = (f"{key}：本地已就位（{local_version or '未知'}）"
               f"—— 未开启自动更新，跳过联网检查（想查新版去依赖页）")
    ports.launcher.log(config, message)
    if progress:
        progress(index + 1, 3, key, "up_to_date")
    return BuiltinResult(key, "up_to_date", "already current", local_version, str(path))


def needs_download(
    ports: _ports.Ports,
    config: AppConfig,
    key: str,
    detail: str,
    path: object,
    progress: _ports.Progress = None,
    index: int = 0,
    *,
    total: int = 3,
) -> BuiltinResult:
    """本地**根本没有**这份组件：如实报"要下载"，**绝不在启动流程里下**。

    ⚠️ 2026-11-28 用户现场：一键启动卡在 `builtin XXMI-Libs: checking`、界面十几分钟一动不动。
    日志里是**启动流程自己去下 58 MB 的 XXMI**（`XXMI: installed`）再接着查 XXMI-Libs 的上游。
    他的要求：「**一键启动要是要安装应该调到下载安装，而不是卡在那**」。

    所以职责这么分（与 `ensure_streamline` 的既有写法一致）：
      * `force=True`（依赖页「下载并补齐组件」/「检查并补齐」）⇒ 真的下载；
      * 启动流程（`force=False`）遇到"本地没有" ⇒ 只报 `update_available`，由前端把用户
        送到「下载」页 —— 那边有线路切换、实时进度、可暂停、失败重试。
    """
    message = f"{key}：本机还没有（{detail}）—— 到「下载」页点「下载并补齐组件」才会下载"
    ports.launcher.note(config, message)
    if progress:
        progress(index + 1, total, key, "update_available")
    return BuiltinResult(key, "update_available", message, "", str(path))


def streamline_download_required(ports: _ports.Ports, config: AppConfig) -> bool:
    """当前是不是"必须下载才能用"（本地一份都没有）。"""
    return not ports.files.is_file(config.runtime_path / "streamline" / "nvngx_dlssg.dll")


def xxmi_libs_text() -> str:
    """离线包里 XXMI-Libs 需要的清单文件名（写在这里而不是散在两个分支里）。"""
    return "Manifest.json"