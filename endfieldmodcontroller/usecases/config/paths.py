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


# ── 锁定所有路径（2026-12-13 用户要求；界面上叫「锁定所有路径」）─────────────────
#
# 原话：「自动管理路径应该是像内置 xxmi 一样把路径栏变成灰色不允许更改、同时改为默认，
# 这样可以更稳定」。「内置 xxmi」那一项同时改名为「锁定内置 XXMI」。
#
# 判据是「以程序自己算出来的为准」，而**不是简单的"清空 = 留空自动"**：清空之后
# `xxmi_launcher_path` 第一档会落到「内置那份」，内置还没装时（用外部 XXMI 的现场）
# 它会回落去找**已经清空**的外部路径 ⇒ 反而变成"找不到启动器"。把「内置那份在不在」
# 作为唯一选路条件，锁路径之后的行为才与"没填过任何路径 + 内置已就位"完全一致。
#
# 字段口径：路径字段一律回到 dataclass 默认值（相对数据根的相对路径）；**默认值为空**
# 的那几个（游戏本体 / 外部启动器 / 乳摇 / 摆姿 / 底座）保持留空，由探测自己找。

#: 锁路径时要**覆盖掉用户旧值**的路径字段（顺序即日志顺序）。
AUTOPATH_KEYS: tuple[str, ...] = (
    "library_dir",
    "runtime_dir",
    "mod_backup_dir",
    "builtin_runtime_dir",
    "staging_mods_dir",
    "dlss5_dir",
    "reshade_dll",
    "xxmi_launcher",
    "migoto_loader",
    "official_launcher",
    "game_exe",
    "secondary_motion_dir",
    "poser_dir",
    "eff_dir",
    "jiggle_efmi_dir",
    "dlss5_source_dir",
    "nvngx_assets_dir",
    "dependency_manifest",
)

#: 锁路径时一起钉住的开关（与路径一样按"程序算的那份"覆盖）。
AUTOPATH_PINNED: dict[str, Any] = {
    "use_builtin_runtime": True,
    "reshade_injection": "xxmi_extra",
}


def autopath_enabled(config: Any) -> bool:
    """「锁定所有路径」开着 = 所有路径由程序自己算，界面收起、也不接受手填。"""
    return bool(getattr(config, "auto_manage_paths", False))


def apply_autopath(ports: Any, config: Any) -> list[str]:
    """把所有路径**覆盖成程序自己算的那份**（幂等；返回这次真的改掉的字段名）。

    只改配置值，不碰磁盘：建目录照旧交给 `ensure_dirs`。
    """
    changed: list[str] = []

    def put(name: str, value: Any) -> None:
        if getattr(config, name, None) != value:
            setattr(config, name, value)
            changed.append(name)

    defaults = getattr(config, "path_defaults", None)
    wanted = defaults() if callable(defaults) else {}
    builtin = ports.layout.builtin_xxmi_launcher(config.builtin_runtime_path)
    # 内置那份不在时留空 —— 让 `xxmi_launcher_path` 自己去回落/去下载，
    # 而不是钉一个"指向不存在文件"的确定值。
    wanted["xxmi_launcher"] = (
        ports.files.store_path(config.base_dir, builtin) if builtin is not None else ""
    )
    for name in AUTOPATH_KEYS:
        if name in wanted:
            put(name, str(wanted[name] or ""))
    for name, value in AUTOPATH_PINNED.items():
        put(name, value)
    return changed


def autopath_blocks(key: str) -> bool:
    """锁着时，这个设置键**不接受界面写入**（后端再拒一次，不信前端）。"""
    return key in AUTOPATH_KEYS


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
    # ★ 2026-12-13「自动管理路径」：把开关与「内置那份在不在」合起来当一个判据 ——
    #   锁路径之后不许再落到字段里那份（那时字段里是程序自己写的相对路径，不是用户选择）；
    #   这一条同时覆盖「开关关着、内置在、字段为空」的老现场：选路只看内置。
    if autopath_enabled(config) or bool(getattr(config, "use_builtin_runtime", True)):
        builtin = ports.layout.builtin_xxmi_launcher(config.builtin_runtime_path)
        if builtin is not None:
            return builtin
    if config.xxmi_launcher and not autopath_enabled(config):
        resolved = resolve_path(config.base_dir, config.xxmi_launcher)
        if ports.files.is_file(resolved):
            return resolved
    return ports.layout.builtin_xxmi_launcher(config.builtin_runtime_path)


# ⚠️ 2026-12-13：「staging 是不是内置那份」「外部 XXMI 的 EFMI\\Mods 在哪」这两条判据
#   已经**迁走并合并**成一条（`usecases/config/staging.py`：中转 = 生效 EFMI 的 `Mods`）。
#   原来的两条是单向跟随、而且只认 `<XXMI>\\EFMI\\d3d11.dll` —— 既挡不住"开内置后中转
#   还钉在外部"，也认不出"EFMI 单独装在 XXMI 树外（importer_folder 指树外）"这种合法分装。
#   别再在这里加回第二条判据：一个概念只留一处。



def is_builtin_staging(config: Any) -> bool:
    """当前 staging 目录是不是「内置那份」（空值或落在内置 runtime 下都算）。

    ⚠️ 这里只回答**配置形态**（"这个值是内置默认还是用户填的"），**不回答"该用哪份
    EFMI"** —— 后者唯一判据是 `usecases/config/staging.py`（转中 = 生效 EFMI 的 `Mods`）。
    两件事别再混用：2026-12-13 的现场就是"按形态判断"当成了"按生效判断"。
    """
    value = str(getattr(config, "staging_mods_dir", "") or "").strip()
    if not value:
        return True
    try:
        resolve_path(config.base_dir, value).relative_to(config.builtin_runtime_path)
        return True
    except (OSError, ValueError):
        return False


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
    if autopath_enabled(config) or bool(getattr(config, "use_builtin_runtime", True)):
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
        # ★ 2026-12-13：**锁路径时不建任何"数据根之外"的目录**（流路径下每个路径都是程序自己
        #   算的，外面那些只可能是配置里还没被覆盖的残留）。
        if (not within(root, path) and not ports.files.is_dir(path)
                and (data_root_tail(path) or autopath_enabled(config))):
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

