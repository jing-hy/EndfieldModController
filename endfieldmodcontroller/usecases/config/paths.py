# SPDX-License-Identifier: AGPL-3.0-only
"""配置的**路径规则**：需要问磁盘/探测才能回答的那几条（纯推导在 config_paths.py）。

为什么单列（2026-12-08 v2 重构 · 卡「配置与路径」）：这些属性表面上是「算个路径」，实际都在
回答「这东西到底在哪」——要问内置 XXMI 装没装、要不要回落到字段里的外部路径、包目录里是否
还有一份没部署的 dll。原先它们与字段定义、迁移、原子写挤在一个文件里，判据一改就得通读全文。

本模块只做判断与组装，**不自己碰磁盘**：存在性一律走 `ports.files`，探测走 `ports.detect`，
第三方布局走 `ports.layout`（端口由本层声明，见 `ports.py`）。

⚠️ 打桩点：`builtin_xxmi_launcher` 必须经 `ports.layout`（组合根注入的闭包读的是门面模块属性）
—— `tests/launch/test_launcher_api.py` 与 `tests/reshade-dlss/test_dlss5_preset_and_game_dir.py`
都按 `endfieldmodcontroller.config.builtin_xxmi_launcher` 打桩；绕过它就会读到本仓库真实装好的
那份内置 XXMI（2026-11-28 实际发生过：测试把真实 XXMI Launcher Config.json 的 game_folder 改成了
临时目录）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ...config_paths import data_root_tail, resolve_path, within


def xxmi_launcher_path(ports: Any, config: Any) -> Path | None:
    """XXMI Launcher 的 exe。

    用户 2026-10-01 反馈：「显示 xxmi 找不到卡死，**xxmi 如果留空应该就找内置正常会
    放的地方，没有就下载**」。所以这里不再「留空就返回 None 把锅丢给界面」，而是：

    ① 填了且文件在 → 用它；
    ② 填了但文件不在了（被删/被整合包挪走）→ 也走内置回落，而不是直接报「找不到」；
    ③ 留空 → 在内置运行环境里按已知布局找（`XXMI\\Resources\\Bin\\XXMI Launcher.exe`
       等）；
    ④ 都没有 → 返回 None，调用方（`launcher.ensure_xxmi_available`）据此**自动下载**
       内置 XXMI。
    """
    # ★★ 2026-11-28（用户口径「按开关走」）：`use_builtin_runtime` 开着就以**内置**为准。
    #
    #   现场（诊断包 225854）：用户界面上「使用内置 XXMI/EFMI」是**开着**的，可
    #   `xxmi_launcher` 字段里还留着外部路径 `D:\XXMI\...`，而原来的实现只判
    #   「填了且文件在就用它」、压根没看这个开关 ⇒ 实际一直跑的是**外部 XXMI + 外部 EFMI**
    #   （日志里的 `launch command` 与 `config_path` 都是 `D:\XXMI\...`）。
    #   界面写什么就该跑什么：开关开着先找内置，内置不在才回落到字段里的外部路径。
    if bool(getattr(config, "use_builtin_runtime", True)):
        builtin = ports.layout.builtin_xxmi_launcher(config.builtin_runtime_path)
        if builtin is not None:
            return builtin
    if config.xxmi_launcher:
        resolved = resolve_path(config.base_dir, config.xxmi_launcher)
        if ports.files.is_file(resolved):
            return resolved
    return ports.layout.builtin_xxmi_launcher(config.builtin_runtime_path)


def is_builtin_staging(config: Any) -> bool:
    """当前 staging 目录是不是「内置那份」（空值或落在内置 runtime 下都算）。"""
    value = str(getattr(config, "staging_mods_dir", "") or "").strip()
    if not value:
        return True
    try:
        resolve_path(config.base_dir, value).relative_to(config.builtin_runtime_path)
        return True
    except (OSError, ValueError):
        return False


def external_efmi_mods(ports: Any, config: Any) -> Path | None:
    """用户**自己那份** XXMI 的 `EFMI\\Mods`；内置那份不算「外部」，找不到返回 None。

    刻意不走 `efmi_dir`：那个属性内置优先兜底，会把「内置 EFMI」也返回回来，
    而这里要回答的是「用户到底有没有在用一份外部 XXMI」。
    """
    launcher = xxmi_launcher_path(ports, config)
    if launcher is None:
        return None
    for parent in launcher.parents:
        try:
            parent.relative_to(config.builtin_runtime_path)
            continue                      # 内置那份不算外部
        except ValueError:
            pass
        # ★ **2026-10-06 加**：**工作区里那份内置 XXMI 也不算「外部」**。
        #   以前只比 `builtin_runtime_path`（= 数据根下的 `runtime\\builtin`），
        #   于是在「数据根不是工作区」的场合（测试用的 tmp 数据根、或用户把 exe 放在
        #   别处），`PROJECT_ROOT\\runtime\\builtin\\XXMI` 会被**误判成用户自己的外部
        #   XXMI** ⇒ `staging_mods_dir` 被悄悄改成工作区里那份 ⇒
        #   ① 界面/清理动的是**真实工作区**的 staging（实测：测试环境里
        #      `runtime\\builtin\\XXMI\\EFMI\\Mods` 被写入又清理）；
        #   ② 用户的 Mod 被 stage 到不是他数据根的地方。
        try:
            parent.relative_to(ports.layout.project_root())
            continue                      # 我们自己带的（工作区/打包目录里那份）
        except ValueError:
            pass
        if ports.files.is_file(parent / "EFMI" / "d3d11.dll"):
            return parent / "EFMI" / "Mods"
    return None



def efmi_dir(ports: Any, config: Any) -> Path | None:
    r"""EFMI 目录：优先从 XXMI Launcher 路径上溯，再回退到内置 runtime。

    ⚠️ **判据是「EFMI 目录在不在」，而不是「`EFMI\d3d11.dll` 在不在」**（2026-10-02 修，
    由反馈者截图定位）：以前这里要求 `<XXMI>\EFMI\d3d11.dll` 已经存在才算找到 EFMI，
    于是「刚解压好、还没被 XXMI 部署过」的内置 XXMI（dll 此时只在
    `Resources\Packages\XXMI\d3d11.dll`）会被判成**根本没有 EFMI** →
    `efmi_dll_path` 返回 None → 每次启动都弹
    「发现缺失文件：EFMI d3d11.dll（注入用）是否自动修复?」，而点「继续」也修不好
    （判据是死结：修复链里没有任何一步能把它变「存在」），EFMI 的 d3d11.dll 也永远
    不会被写进注入库。放宽之后，`efmi_dll_path` 里那段「回退到包目录」的逻辑才真正
    生效 —— 那段回退 2026-09-29 就写了，却因为进不来而**永远走不到**。
    """
    candidates: list[Path] = []
    launcher = xxmi_launcher_path(ports, config)
    if launcher is not None:
        candidates.extend(launcher.parents)
    if bool(getattr(config, "use_builtin_runtime", True)):
        candidates.append(config.builtin_runtime_path / "XXMI")
    for parent in candidates:
        efmi = parent / "EFMI"
        if (ports.files.is_file(efmi / "d3d11.dll")
                or ports.files.is_dir(efmi / "Core")
                or ports.files.is_dir(efmi / "Mods")):
            return efmi
    return None


def efmi_dll_path(ports: Any, config: Any) -> Path | None:
    r"""EFMI 注入用的 `d3d11.dll`。

    XXMI 装好后这个 dll 可能在**两处**：已经部署过的 `EFMI/d3d11.dll`，或者
    包目录 `Resources/Packages/XXMI/d3d11.dll`（还没部署到 EFMI/ 时就只有这里）。
    实测空环境（2026-09-29）**只有后者**，而这里原先只找前者 → 一键启动报
    「注入失败」。
    """
    efmi = efmi_dir(ports, config)
    if efmi is None:
        return None
    direct = efmi / "d3d11.dll"
    if ports.files.is_file(direct):
        return direct
    # 回退：XXMI 自带的包目录（efmi 是 <XXMI>/EFMI，所以 parent 就是 <XXMI>）
    for rel in ("Resources/Packages/XXMI/d3d11.dll", "Resources/Packages/EFMI/d3d11.dll"):
        candidate = efmi.parent / rel
        if ports.files.is_file(candidate):
            return candidate
    return direct            # 两处都没有 → 返回原路径，供上层给出可读的报错


def secondary_motion_root(ports: Any, config: Any) -> Path | None:
    """乳摇工具根目录：配置里有就用配置的，留空则自动探测；只认「目录确实在」的。"""
    value = str(getattr(config, "secondary_motion_dir", "") or "") or ports.detect.secondary_motion_install()
    if not value:
        return None
    path = resolve_path(config.base_dir, value)
    return path if ports.files.is_dir(path) else None


def secondary_motion_exe(ports: Any, config: Any) -> Path | None:
    """乳摇管理器 exe：先在 `<根>/SecondaryMotion/` 下找，再认根目录里那份。"""
    root = secondary_motion_root(ports, config)
    if root is None:
        return None
    for candidate in (
        root / "SecondaryMotion" / "SecondaryMotion.Manager.exe",
        root / "SecondaryMotion.Manager.exe",
    ):
        if ports.files.is_file(candidate):
            return candidate
    return None


def secondary_motion_tool_dir(ports: Any, config: Any) -> Path | None:
    """乳摇工具目录（= Manager exe 所在的那层）。"""
    exe = secondary_motion_exe(ports, config)
    return exe.parent if exe is not None else None


def reshade_dll_path(ports: Any, config: Any) -> Path | None:
    """DLSS5 的 ReShade 底座（d3d12.dll）。留空时回退到内置 dlss5 目录。"""
    if config.reshade_dll:
        return resolve_path(config.base_dir, config.reshade_dll)
    candidate = config.dlss5_dll_path
    return candidate if ports.files.is_file(candidate) else None


def ensure_dirs(ports: Any, config: Any) -> None:
    """建出本程序要用的目录。

    ⚠️ **绝不在「数据根之外 + 当前不存在 + 长得像数据根布局」的位置建目录**：配置里
    残留的旧数据根绝对路径，会让这里把**一整条空目录树重建回旧位置** —— 用户看到
    的是「我没动它，它又给我新建了一个空白文件夹」（2026-10-02 群反馈，本地已复现：
    `staging_mods_dir` 指向旧根时会重建 `<旧根>\\runtime\\builtin\\XXMI\\EFMI\\Mods`）。
    数据根内的目录、以及用户真指定的**已存在**的外部目录，行为完全不变。
    """
    root = config.base_dir
    for path in (config.library_path, config.runtime_path, config.builtin_runtime_path,
                 config.staging_mods_path, config.reshade_runtime_path):
        if (not within(root, path) and not ports.files.is_dir(path)
                and data_root_tail(path)):
            continue
        ports.files.mkdir(path)


def migoto_loader_path(config: Any) -> Path | None:
    """3DMigoto loader（留空 = 没配，返回 None 由调用方提示手填）。"""
    return resolve_path(config.base_dir, config.migoto_loader) if config.migoto_loader else None


def official_launcher_path(config: Any) -> Path | None:
    """官方启动器（留空 = 没配）。"""
    return resolve_path(config.base_dir, config.official_launcher) if config.official_launcher else None


def game_exe_path(config: Any) -> Path | None:
    """游戏 exe（留空 = 还没定位到）。"""
    return resolve_path(config.base_dir, config.game_exe) if config.game_exe else None

