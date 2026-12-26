# SPDX-License-Identifier: AGPL-3.0-only
"""应用配置（**旧门面**）：`AppConfig` 单一类型 + 旧导出名 + 组合根。

分层（2026-12-08 v2 重构 · 卡「配置与路径」）：

    config.py            本文件：AppConfig（字段与注释原样）+ 旧门面 + 组合根 _ports()
            ↓ 只依赖
    usecases/config/     顺序与判断：加载 / 迁移 / 数据根自愈 / 留空补齐 / 校验 / 路径规则
            ↓ 只依赖
    usecases/config/ports.py   端口（Protocol，本层声明）
            ↑ 实现
    config_roots.py            根路径（frozen / _MEIPASS / 内置 XXMI）
    config_paths.py            纯路径推导（零 IO）
    config_defaults.py         纯数据（主题白名单 / 数据根相对字段）
    config_detect.py           盘符与四个探测 + 进程内缓存
    config_files.py            容错读 / 原子写 / 损坏隔离 / 空壳扫描
    adapters/config_ports.py   薄转发，零判断

为什么门面不薄：`AppConfig` 是**同一份类型**（200 多处 `from .config import AppConfig`），字段与它们
的注释必须待在一起（注释就是字段语义的一部分），所以字段区留在本文件；判断与 IO 全部下沉。

⚠️ 打桩点（改这个文件前先读）：`builtin_xxmi_launcher` / `auto_detect_*` 是**门面模块属性**，
`_ports()` 注入的闭包读的就是这里的当前值 —— 测试按 `config.builtin_xxmi_launcher` 打桩才会生效
（否则会读到本仓库真实装好的内置 XXMI，2026-11-28 因此把真实配置写过）。
"""
from __future__ import annotations

from dataclasses import MISSING, asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

from .adapters.config_ports import build_ports as _build_ports
from .config_defaults import (  # noqa: F401 —— 旧导出名（前端白名单测试按名取用）
    DATA_ROOT_MARKERS as _DATA_ROOT_MARKERS,
    DATA_ROOT_RELATIVE_FIELDS as _DATA_ROOT_RELATIVE_FIELDS,
    LEGACY_THEMES,
    THEME_ACCENTS,
    THEME_BASES,
    THEMES,
)
from .config_detect import (  # noqa: F401 —— 旧导出名（api mixins / crash 按名取用）
    _DETECT_CACHE,
    _scan_game_dir,
    _scan_migoto_loader,
    _scan_official_launcher,
    _scan_xxmi,
    auto_detect_game_dir,
    auto_detect_game_exe,
    auto_detect_migoto_loader,
    auto_detect_official_launcher,
    auto_detect_secondary_motion,
    auto_detect_xxmi,
    available_drives,
    cached_detect,
)
from .config_files import quarantine as _quarantine_broken_config
from .config_paths import (  # noqa: F401 —— 旧导出名（纯推导，测试按名取用）
    data_root_of as _data_root_of,
    data_root_split as _data_root_split,
    data_root_tail as _data_root_tail,
    store_relative as _store_relative,
    within as _within,
)
from .config_roots import (  # noqa: F401 —— 旧导出名（app / scripts / api 按名取用）
    DEFAULT_CONFIG_PATH,
    DEFAULT_DATA_ROOT,
    PROJECT_ROOT,
    _BUILTIN_XXMI_EXE_NAMES,
    _detect_project_root,
    builtin_xxmi_launcher,
    resource_root,
    resolve_dependency_manifest,
)
from .usecases.config import autofill as _autofill
from .usecases.config import load as _load
from .usecases.config import migrate as _migrate
from .usecases.config import paths as _uc_paths
from .usecases.config import persist as _persist
from .usecases.config import relocate as _relocate
from .usecases.config import staging as _uc_staging
from .usecases.config import validate as _validate


def _ports():
    """组合根：造一组端口。探测与内置布局走**本模块的当前属性**，打桩才生效。"""
    return _build_ports(
        builtin_xxmi_launcher=lambda root: builtin_xxmi_launcher(root),
        auto_detect_xxmi=lambda **kw: auto_detect_xxmi(**kw),
        auto_detect_migoto_loader=lambda **kw: auto_detect_migoto_loader(**kw),
        auto_detect_official_launcher=lambda **kw: auto_detect_official_launcher(**kw),
        auto_detect_secondary_motion=lambda: auto_detect_secondary_motion(),
        project_root=lambda: PROJECT_ROOT,
    )


# ── 旧私有入口（拆包前就在 config 里，测试与诊断脚本按名取用）───────────────
def _safe_save(cfg: "AppConfig", path: Path) -> bool:
    """保存配置，失败只记不抛 —— 配置目录只读（如装在 Program Files）不该让程序起不来。"""
    return _persist.safe_save(_ports(), cfg, path)


def _apply_gpu_defaults(cfg: "AppConfig") -> bool:
    """按显卡支持范围定 DLSS5 默认开关（规则见 usecases/config/migrate.py）。"""
    return _migrate.apply_gpu_defaults(_ports(), cfg)


def _apply_secondary_motion_policy(cfg: "AppConfig") -> bool:
    """乳摇改走 XXMI 注入库的一次性迁移（规则见 usecases/config/migrate.py）。"""
    return _migrate.apply_secondary_motion_policy(_ports(), cfg)


def _relocate_stale_paths(cfg: "AppConfig", config_path: Path) -> list[str]:
    """把旧数据根的绝对路径改回相对路径（三条判据见 usecases/config/relocate.py）。"""
    return _relocate.relocate_stale_paths(_ports(), cfg, config_path)


def _is_empty_shell(prefix: Path, limit: int = 200) -> bool:
    """这棵树是不是「只有空目录、一个文件都没有」的壳（判据见 usecases/config/relocate.py）。"""
    return _relocate._is_empty_shell(_ports(), prefix, limit)



@dataclass
class AppConfig:
    # 默认值一律用**相对 PROJECT_ROOT 的相对路径**，这样配置被清空后一键启动
    # 也能直接指向工作区里的内嵌组件（见 autofill()）。
    library_dir: str = "library"
    runtime_dir: str = "runtime"
    # **Mod 备份仓**（用户 2026-10-01 要求）：「在根目录下放一个文件夹做 mod 备份，这个
    # 文件夹只增不减，只要见到新 mod，就打包 zip 放进去」。默认与 `library/` 平级、
    # 就放在数据根下，用户一眼能看到、能自己拷到别处；程序**只往里加，从不删**。
    mod_backup_dir: str = "mod-backup"
    # **Mod 备份总开关**（用户 2026-10-02 要求：「给 mod 备份做一个开关，默认开，关了就不备份」）。
    # 默认 True = 老行为（库里每见到一个新 Mod 就整份复制进备份仓）；关掉 = **一个字节都不复制**、
    # 连备份目录都不会创建；**已有的备份一个都不动**（"只增不减"这条红线不受开关影响）。
    mod_backup_enabled: bool = True
    # **依赖去重与内外优先级**（用户 2026-10-02 要求：「加个去重，在设置里加个内部
    # RabbitFX 优先，默认开，开的话如果还有外部 RabbitFX 就把外部的屏蔽掉，没开就把
    # 内部屏蔽掉、就算外部优先，如果外部有多个，按最后安装的优先」）。
    # True（默认）= 优先用控制器自己维护的 `<库>\_deps\<名字>` 那份，屏蔽你手动放进库的；
    # 关掉 = 反过来（外部优先）。无论哪种，同一依赖**只允许一份进 staging** ——
    # RabbitFX 作者在发布页写死过"多个实例会导致异常行为与游戏崩溃"。
    prefer_internal_dependencies: bool = True
    builtin_runtime_dir: str = "runtime/builtin"
    use_builtin_runtime: bool = True
    staging_mods_dir: str = "runtime/builtin/XXMI/EFMI/Mods"
    xxmi_launcher: str = ""
    migoto_loader: str = ""
    official_launcher: str = ""
    game_exe: str = ""
    reshade_dll: str = ""
    # xxmi_extra = 由 XXMI 注入 DLSS5 的 d3d12.dll（本方案唯一推荐方式）
    # none       = 不注入 ReShade/DLSS5，只跑服装 Mod
    reshade_injection: str = "xxmi_extra"
    # 内置 DLSS5 / 第一人称 ReShade 目录（d3d12.dll + ReShade.ini + 两个 addon + reshade-shaders）
    dlss5_dir: str = "runtime/dlss5"
    # ★★ **禁用所有 ReShade 注入**（2026-10-09 用户要求：「在注入开关最上边做一个和其他
    #   不一样一点、明显一点的，写禁用所有 reshade 注入，详情写明阻止所有 reshade 注入，
    #   会导致…不可用，但能大幅提升账号安全性（风险不为零）」）。
    #   它是**总闸**：开了之后一个 ReShade 底座 / addon 都不注入，并把游戏目录里已经存在的
    #   ReShade 痕迹清出去（只移动、有备份、可撤销）。
    #   代价：所有依赖 ReShade 的功能不可用 —— DLSS5 神经渲染 / 第一人称视角 /
    #   统一管理器面板（含面板快捷键）；
    #   换来的是账号安全性大幅提升（风险不为零，只是把这一整档注入面去掉）。
    #   ⚠️ **与那些功能双向互斥**：开任一 ReShade 功能会自动关掉本闸
    #   （与 `api.set_component_addon` 同一套做法）。
    #   ★ **默认开**（2026-10-13 用户定：「默认状态是开关 reshade 防护开，reshade 管的关，
    #     其他都开」）。这是**安全默认**：新配置先不给游戏注入任何 ReShade，要用 DLSS5 /
    #     第一人称 / 统一管理器时，由用户自己把这道总闸关掉。
    reshade_disabled: bool = True
    dlss5_injection: bool = True
    # 底座下两个插件可独立启停（同一 ReShade 底座，靠移动 addon 文件实现）
    dlss5_addon_enabled: bool = True          # RenoDX-DLSS5 神经渲染
    # ★ **DLSS5 神经渲染：启动就开**（2026-10-06 定为默认）。
    # 用户 2026-10-06 原话：「**nr 我不是改了吗，现在应该是不用管 hook**，另外超分开不开没关系」。
    # 此前默认是"启动前把 `NeuralUplift` 压成 0 → 等 `Camera controls installed.`
    # → 由 `nr_autostart` 替用户按一次 NR 键"。问题在于 **enhancer 只在第一人称启用
    # （`CameraFirstPerson=1`）时才去装相机 hook** ⇒ 不用第一人称的用户**永远等不到那句话**
    # ⇒ NR 永远打不开（反馈者那台：面板「成功NR帧 4」「超分: 请求ON|活动OFF」，
    # 日志里 `NeuralUplift=0` —— 他看到的其实是游戏自己的 DLSS 输出）。
    #   ① `CameraFirstPerson=1`：2026-10-05 实测定案"NR 启动就开与相机 hook **可以共存**"；
    #   ② `CameraFirstPerson=0`：根本没有 hook 要保护；
    # ⇒ 两种情况都该**启动就开**。
    start_dlss5_nr_immediately: bool = True

    # **（保守方案：仅当上面为 `False` 时才有意义）延迟到「相机 hook 装好之后」再打开**。
    # 为什么：NR 若抢在第一人称插件装相机 hook 之前激活，那个 hook 会 `error 8`
    # （分配 trampoline 失败）装不上 ⇒ 面板报「不支持相机控制」。压成 0 让相机 hook 先上，
    # 再由 `nr_autostart` 在游戏里替用户按一次 NR 快捷键补开 ⇒ 两者共存、用户零操作。
    # 见 `initialize._check_defer_nr_until_camera_hook` 与 `nr_autostart`。
    auto_enable_nr_after_camera_hook: bool = True
    firstperson_addon_enabled: bool = True    # Endfield Enhancer 第一人称
    # ★ **「统一管理器」开关**（2026-10-06 用户定名与语义，原话：
    #   「**那个开关就要叫统一管理器，不要讲那么多，默认开，如果这个不开，锁快捷键强制关，
    #     如果开锁快捷键，这个强制开**」）。
    #   它管的是「**ReShade 底座 + 统一管理器面板**要不要在游戏里」：
    #     * 开（默认）：面板 `endfieldmodcontroller.addon64` 留在 `runtime\dlss5\`；
    #       ReShade 底座是否注入由 `reshade_integration.reshade_base_wanted()` 判；
    #     * 关：面板移进 `_disabled`，并**强制关掉「Mod 快捷键锁定」** —— 没有面板就没有
    #       替代的换装入口，锁着键等于把用户的 Mod 按键直接拿走。
    #   它**不动其它插件**（DLSS5 / 第一人称 / 汉化 / 喂帧各按自己的开关）。
    #   实现在 `launcher.apply_minimal_injection()`（字段名沿用 `minimal_injection`，
    #   老配置零迁移；界面上叫「统一管理器」）。
    #   ★ **默认关**（2026-10-13 用户定：「…reshade 管的关，其他都开」）—— 它正是
    #     「ReShade 管的」那一档：默认打开的总闸（`reshade_disabled=True`）与它互斥，
    #     再默认开就会出现"开关显示开着、其实点不开、总闸一动就被强制关掉"的自相矛盾。
    minimal_injection: bool = False
    # 是否把 EFMI 的 d3d11.dll（服装 Mod 引擎）也写进 XXMI 注入库
    # ⚠️ **语义已改（2026-10-02 用户实测后的要求）**：这个开关**不再**控制"要不要注入
    #    EFMI 的 `d3d11.dll`"，而是**"要不要加载皮肤 Mod"**。
    #    原因（用户原话）：①「**efmi 关了直接终末地拉不起来**」—— 注入库空了 XXMI 就认不了
    #    游戏；②「**我手动关了所有皮肤 mod 就可以进了**」—— 真正该关的是**皮肤**，不是注入。
    #    现在关掉它的效果：**EFMI 照常注入**（否则游戏起不来），但 staging 里**一个皮肤都不放**
    #    （`effective_selected_mods` 返回空 → `stage_and_prepare(selected_ids=[])` 清空 Mods）。
    #    字段名保留（老配置零迁移），但**别再按字面理解成"EFMI 注入开关"**。
    efmi_injection: bool = True
    # DLSS5 素材目录（缺文件时从这里补齐），留空则自动探测
    dlss5_source_dir: str = ""
    # 随包分发的运行库资产目录（assets/nvngx，内含 manifest.json 与压缩分卷）。
    # **一般不用改**：留空即自动探测（工作区 / exe 旁边 / PyInstaller 解包目录）。
    # 首次启动会把缺失的 nvngx_dlss*.dll 从这里展开到 dlss5_dir。
    nvngx_assets_dir: str = ""
    # 下载加速：auto=平时单连接，慢/抖时才临时上并发；always=强制并发；never=只用单连接。
    # 下载线路：auto=直连优先，不通才临时换镜像；direct=只直连；mirror=只用镜像。
    # 两者都是"按需临时启用、用完即放"，不常驻、不改系统（见 fastnet）。
    download_boost: str = "auto"
    download_line: str = "auto"
    # **GitHub 镜像源**（2026-11-18 用户要求「加一下 github 镜像表」，界面上照
    # 「选择源」那种单选列表呈现）：留空 = 自动（直连优先、慢/断才换镜像，镜像内部按
    # 实测速度排序）；"direct" = 仅直连；填某条镜像的域名 = 优先用它（其余仍作兜底）。
    # ⚠️ 与 `download_line` 不是一回事：那个决定"要不要用镜像"，这个决定"用哪一条"。
    download_mirror: str = ""
    # 下载用的代理（留空 = 自动：环境变量 → 系统代理 → 直连）。
    # 用户 2026-10-02 实测：VPN 只对浏览器生效时，本程序是**直连**，于是出现
    # "浏览器秒下、程序慢得动不了" ⇒ 让他把代理地址填这儿（如 http://127.0.0.1:7890）。
    download_proxy: str = ""
    # 防多开：检测到终末地已在运行时**阻止**再启动一个实例。
    # 两个游戏实例同时被注入，Mod/ReShade 会互相抢资源，表现为随机崩溃或 Mod 不生效。
    prevent_game_multi_instance: bool = True
    # 工具自身单实例：已有控制器在跑时，第二个实例直接提示并退出（避免两个进程同时改
    # 注入库/staging 造成互相踩踏）。关掉它就能开多个窗口。
    single_instance: bool = True
    # 新手引导是否已完成/已跳过（用户 2026-10-01 要求把"首次使用提示"做成分步引导）
    onboarding_done: bool = False
    # 是否把内置的新版 DLSS 运行库（nvngx_dlss / nvngx_dlssnr）部署进游戏目录。
    # 默认 False：替换游戏原版的 nvngx_dlss.dll 有让游戏起不来的风险，而 DLSS5 的 NR
    # 签名运行时本来就不在游戏目录（由 addon 从 `<数据根>\runtime\dlss5` 加载），
    # 所以默认不去动游戏目录；打开后才会在大小不符时替换/补齐并锁存 `*.game_original`。
    deploy_new_nvngx: bool = False
    # 乳摇/次级运动管理器（第三方 SecondaryMotion 工具）所在目录，留空则自动探测
    secondary_motion_dir: str = ""
    # 启动前自动补齐乳摇插件的注入（两个 proxy + plugin\sbm.dll）
    secondary_motion_injection: bool = True
    # 乳摇插件（`sbm.dll`）**由谁加载** —— 这是"切割"的唯一开关：
    # 留空 = 旧方式（把 `d3dcompiler_47.dll` / `vulkan-1.dll` 换成 loader proxy，会顶替
    #        游戏目录里的系统模块，正是 2026-11-29 那串崩溃的现场条件）；
    # 填了路径（如 `sbm/sbm.dll`）= 由 XXMI 注入库（`extra_libraries`）在进程启动时注入，
    #        游戏目录**一个文件都不动**。相对路径按数据根解析。
    # ★ 2026-12-02 用户拍板「切割」：默认值由下面的一次性迁移填成 `sbm/sbm.dll`；
    #   想回退就把这个字段清空（回到 proxy 方式），不需要别的开关。
    secondary_motion_dll: str = ""
    # 上一条迁移是否已执行过（一次性；用户之后自己清空不会被改回来）。
    secondary_motion_dll_policy_applied: bool = False
    # Endfield Poser（摆姿 / MMD 播放插件）安装包目录，留空 = <主路径>/runtime/poser。
    # 包本体不随我们分发（上游 AGPL-3.0），由依赖页/一键启动从官方 Release 下载到这里。
    poser_dir: str = ""
    # 启动前自动补齐 Poser 的注入（d3dcompiler_47 proxy + plugin\poser.dll）。
    # 默认 True —— 与 DLSS5 / EFMI / 乳摇三个组件一致：装不上就报可读原因，不静默。
    poser_injection: bool = True
    # 控制器**自己补 loader** 时是否也铺 `vulkan-1.dll` proxy（2026-12-03 用户拍板：「做成开关，默认不铺」）。
    # 为什么默认关：2026-12-03 重装实测（1671 文件 / 67.91 GB）游戏目录里**根本没有**
    #   `vulkan-1.dll`（旧版启动器/更新包才放它）——铺进去等于凭空给游戏目录添加一个系统模块，
    #   而且 `game_original` 基线里没有它的原版可还原（想撤只能直接删）。
    # ⚠️ 2026-12-06 更正（用户指出）：**这个开关只管 `poser.ensure_loader` 那一步**。
    #   Poser 自己的安装向导 `tools/deploy.ps1` 把 `$loaderNames` 写死成
    #   `d3dcompiler_47.dll` + `vulkan-1.dll`，每次 Install 都会铺 vulkan-1.dll（现场：
    #   开关为 False、游戏目录里仍有 35,328 B 的 vulkan-1.dll，`plugin/poser-install.json`
    #   也把它记成 owned file）—— 想真正不铺，只能在向导跑完后还原/移走。
    poser_loader_vulkan: bool = False
    # 老版本给 EndfieldJiggle（触摸形变 Mod）留的组件目录（默认 <主路径>/runtime/jiggle_efmi）。
    # ⚠️ 2026-12-12（卡 #40）：本程序**不再往这里下载/落盘任何东西** —— 它现在只是一个
    # **本地收编源**：老版本留在 `_payload/EndfieldJiggleEFMI` 的那份会被无网络搬进 Mod 库，
    # 搬完就没了。字段保留只为读得到那个位置（旧配置里也可能自己指过路径）。
    jiggle_efmi_dir: str = ""
    # ⚠️ 2026-10-19：`jiggle_efmi_injection` 字段已删除 —— EndfieldJiggle（触摸形变 Mod）
    # 用户要求「移出自带、自动识别进辅助 mod」，现在它是 **Mod 库里的一条普通辅助 Mod**：
    # 开关就是辅助 Mod 页上那个勾选，一键启动按普通 Mod 流程 stage。
    # 旧 config.json 里残留的这个键会被 `load()` 的 known 过滤丢掉，不需要迁移。

    theme: str = "light"
    # 强调色（与明暗底色分开）：blue / amber / cyan / violet / emerald。
    theme_accent: str = "blue"
    # Mod 商城 R18 三档（show / blur / hide）：要**跨页面、跨重启**记住
    # （2026-11-28 用户：「mod商城的r18选择需要记忆」）。
    mod_store_nsfw: str = "blur"
    # 界面语言（zh / en；默认中文）。2026-11-28 用户要求英文版本 + 设置页语言切换。
    language: str = "zh"
    # ── 界面外观 / 运行日志 / 本机 Web 服务（2026-11-28 用户要求，参考 MaaEnd）──
    # 自定义背景图：留空 = 不显示；选图后由后端把路径存成"数据根相对路径"（搬目录也跟随）。
    ui_background_image: str = ""
    # 背景不透明度（0-100）：背景图铺在页面底色之上、卡片之下。
    ui_background_opacity: int = 80
    # 启动时自动清理运行日志（只动 runtime\logs 下超过保留天数的文件）。
    auto_clear_logs: bool = True
    # 运行日志保留天数（0 = 不按时间清理）。
    log_retention_days: int = 14
    # 本机 UI 自动化 / 无障碍 HTTP 服务：**默认关闭**（用户 2026-11-28：
    # 「那个 api 接口要留个开关，默认关闭」）。关闭时不监听任何端口。
    ui_api_enabled: bool = False
    # 端口：0 = 每次启动随机（推荐）；填固定值便于脚本记住地址。
    ui_api_port: int = 0
    last_tab: str = "library"
    # 「角色视图」开关（用户 2026-10-07 要求）：
    #   关（默认）= 现在这样（一屏 Mod 卡片）；
    #   开 = 角色墙：先看所有角色（头像 + 名字 + 各自 Mod 数），**点进去才是该角色的 Mod**。
    # ⚠️ 用**布尔**而不是布局名：用户明确「角色视图应该是一个开关而不是按钮」——
    #    开关就该是布尔，起个 `library_layout` 字符串值反而要在 UI 上做映射。
    library_character_view: bool = False
    inject_reshade_ui: bool = True
    # **「整合 Mod 快捷键」总开关**（2026-10-01 落地，取代旧的"面板还没做好"状态）。
    # True = 把每个 Mod 的 `[Key*]` 统一改写成 `VK_F24`，操作改到游戏内的统一面板
    # （自研 ReShade addon，按 Home 打开）—— 用户原话：「开了要锁 mod 快捷键，注入 reshade」。
    # **默认 True**（2026-10-01 用户要求：「把快捷键整合设为默认开启」）：零配置用户装完
    # 直接就有统一面板，不必先去设置页找开关。
    # ⚠ 打开后**面板是必须存在的**：`launcher.resolve_hotkey_takeover` 会先确认面板真的
    #   躺在 ReShade 会读的目录、且 ReShade 注入可用，否则**拒绝锁键**（2026-10-01 的事故
    #   就是"键锁死了、面板却不存在"，见 lesson `0muovz4ap`）—— 所以"默认开"不会造成
    #   任何"键没了、面板也没有"的后果，最多是"开关看着是开的、键还没锁"。
    hotkey_takeover: bool = True
    # **「自动收编 XXMI 里的外来 Mod」**（2026-10-06 用户要求，默认开）。
    #
    # 用户原话：「**设置加个按钮，xxmi 自动清理非管理器插件，默认开，如果 xxmi 中有其他 mod，
    # 就反向同步到库里，然后直接删掉**」。
    #
    # 含义：`EFMI\Mods\` 只该放"本程序的产物"（`MC_*` / `EndfieldModControllerManaged`）。
    # 里面出现**别的目录**时（用户手动丢进去的、别的整合包留下的）：
    #   ① **先反向同步进 Mod 库**（库里已有就只标记，不重复拷）—— 绝不凭空丢掉用户的 Mod；
    #   ② **再从 `Mods\` 删掉**（否则它会和本程序随后 stage 的 `MC_<角色>_<名字>` 构成
    #      「**同角色成对**」，EFMI 同时加载同角色两个 Mod 会**直接崩游戏**——踩过两次）；
    #   ③ 同步进来的那些**自动勾选**，界面上直接显示为开启。
    #
    # 关掉它 = 保留原样（`Mods\` 里的外来目录不动），给"我有特殊摆法"的用户留退路。
    # 实现见 `activation.import_manual_mods()`（能力本来就有，这个开关只是给它加闸）。
    auto_adopt_manual_mods: bool = True
    # **默认值迁移标记**：`hotkey_takeover` 从 False 改成 True 时，老配置文件里存的是显式的
    # `false`，改默认值对它们不生效 → 所以做**一次性**迁移（见 `load()`）。这个字段为 True
    # 表示"这份配置已经跟过新默认"，之后用户自己关掉不会再被改回来。
    hotkey_default_applied: bool = False
    # **按显卡代次决定 DLSS5 默认开关的迁移标记**（2026-10-01 用户要求：「开启时检测机器，
    # 如果不是 50 系就默认关 dlss5，开启 dlss5 的时候弹窗说明拒绝」）。
    # 为 True = 这份配置已经按机器代次定过默认值，之后用户手动设的不会被改回来。
    dlss5_gpu_default_applied: bool = False
    # **支持范围扩大后的第二次迁移标记**（2026-10-05 用户要求：「去掉所有对非 50 系的锁，
    # 换成对 a 卡和 10 系及以下和核显」）。
    # 旧判据"只支持 RTX 50 系"曾把 40/30/20 系机器的开关**写成 False** —— 光改判据不够，
    # 那些配置里的 False 得被重新打开，否则老 40 系用户升级后依然用不了 DLSS5。
    # 为 True = 已按新范围处理过；之后用户自己关掉的不再改回来。
    dlss5_gpu_scope_applied: bool = False
    # **面板的中文字体**：ReShade 默认字体（ProggyClean）没有中文字形，面板里的中文含义
    # 会显示成方块。True（默认）= 打开「整合 Mod 快捷键」时，若 `ReShade.ini` 的
    # `[STYLE] Font=` 还是空的，就自动指向系统中文字体（`msyh.ttc` 等，写前备份）。
    # ImGui 1.92（ReShade 6.8 用的那版）是**动态字体**，字体文件里有字就能画出来。
    reshade_panel_font: bool = True
    # **统一面板的载体**（2026-11-29 用户要求：「把统一管理器从 ReShade 中移出来」）。
    #   * `overlay`（默认）= 管理器自己的透明置顶窗口，Lite / 完整版都能用，不依赖 ReShade；
    #   * `reshade`        = 旧的游戏内 addon 面板，留作回退（回退一版后删除）；
    #   * `off`            = 完全不提供面板。
    # 两种载体的动作来源完全一致（都读 controller_dir/actions.json），区别只是"谁把按钮画出来"。
    # **统一面板开关**（2026-11-29 用户要求：「lite 版里也要统一面板和 mod 锁定的选项」）。
    # True（默认）= 启动时创建游戏内覆盖层窗口并注册热键；False = 不创建（游戏内没有面板）。
    # 与 ReShade 无关：两版都生效；改完要**重启管理器**才生效（窗口在启动时建）。
    panel_enabled: bool = True
    # **首次使用提示页是否看过**（2026-11-29 用户要求：「第一次使用这个统一面板应该先在开游戏后
    # 用同一面板弹一个提示窗口，免责和使用方法展示这种」）。
    # False = 游戏运行时第一次呼出面板，先显示免责 + 用法说明；点「知道了」后置 True 并落盘。
    panel_intro_seen: bool = False
    # **面板窗口位置**（2026-11-29 用户要求能拖动：「统一管理器还是不能移动」）。
    # 0/0 = 还没拖过，按屏幕右侧贴边自动摆放；拖动一次后记住，下次呼出还在原处。
    panel_x: int = 0
    panel_y: int = 0
    panel_backend: str = "overlay"
    # 覆盖层面板全局热键。
    panel_hotkey: str = "Ctrl+Alt+F9"
    # 覆盖层面板缩放（1.0 = 360×640）。高分屏可调大。
    panel_scale: float = 1.0
    # **强行关闭角色 Mod 互斥**（用户 2026-10-01 要求：「设置…拨钮…强行关闭角色 mod 互斥，
    # 这个可以禁用互斥功能，介绍写便于部分同角色但不冲突的 mod」）。
    # True = 勾选时不再自动取消同角色的其它 Mod，控制器生成时也不再按角色去重 ——
    # 用于"同角色但资源不冲突"的搭配（例如一个改服装、一个只改贴图）。
    # 默认 False：同角色两个 Mod 同时生效**常会崩游戏**，只在确认不冲突时才开。
    allow_same_character_mods: bool = False
    # **乳摇（SBM）角色参数的拉取来源**：留空 = 上游默认（支持 `owner/repo` 或 `owner/repo@分支`）。
    # 只补缺失的角色，不覆盖已调过的数值。
    sbm_data_source: str = ""
    # **游戏自带 DLSS 时，自动停用「喂帧组件」（`dlss5-feed.addon64`）**（用户 2026-10-01 要求，
    # 原话：「你把 2 做了，然后在设置留个这个开关，默认开启自动停用」）。
    # 理由：`dlss5-feed` 自己的日志写着「this game runs NVIDIA Streamline … it has DLSS of its
    # own … This project is for games WITHOUT DLSS — remove dlss5-feed.addon64」——
    # 自带 DLSS 的游戏上它多余，且会与游戏自己的 DLSS（以及 OptiScaler 这类第三方 NGX
    # 注入器）抢同一条 NGX 链路。停用 = 把文件移进 `runtime\dlss5\_disabled\`（**可逆**：
    # 关掉这个开关，下次自检会自动放回）。默认 True。
    #
    # ⚠️ **判据是「文件 + 运行时证据」两条**（2026-10-03 修）：
    # 只看游戏目录里有没有 `sl.interposer.dll` / `nvngx_dlss.dll` **不够** ——
    # XXMI/EFMI 会强制 `-force_d3d11`，那时游戏**根本建不出 DLSS 特性**
    # （`Player.log` 里是 `Forcing GfxDevice: Direct3D 11`），喂帧组件反而是 DLSS5 的
    # **必需**环节，停掉它等于把 DLSS5 彻底关掉。所以现在还要 `detect_render_api()` 判定
    # **运行时确实跑在 D3D12**（读的是游戏自己的 Player.log）才停用；d3d11 / unknown 一律
    # **保持启用**，并且会把被误停用的自动放回。
    auto_disable_feed_on_native_dlss: bool = True
    dependency_manifest: str = "dependencies.json"
    launch_extra_args: list[str] = field(default_factory=list)
    # ⚠️ 2026-10-03 回滚开关：写 `runtime\reshade\ReShade.ini` 时用**绝对路径**
    # （= 我改动之前的写法）。用户实测"开 DLSS5 或第一人称就崩"，需要一次判定
    # 是不是"我把绝对路径改成相对路径"造成的；默认 True = 回到改动前。
    reshade_use_absolute_paths: bool = True
    # ⚠️ **2026-10-04 定案：这条 `d3d11.dll` 必须列，而且必须排在 `d3d12.dll` 之后**。
    #
    # 机理（两个用户现场 + XXMI 自己的日志一起定出来的）：
    #   * XXMI 的注入列表 = **它自己的 EFMI loader** + 我们写的 `extra_libraries`；
    #   * 但只要我们的列表里**已经有** `d3d11.dll`，它就**不再自己补**那一份 ⇒ **顺序完全由我们决定**；
    #   * 不列它 ⇒ XXMI 把自带那份**补到最前面** ⇒ 变成「EFMI 先、ReShade 后」——
    #     **顺序反了游戏起不来**（用户 2026-10-04 实测：改动前 122 秒能玩、改动后 25 秒就退；
    #     这与 2026-09-27 那条"ReShade 先注入才修好崩溃"是同一条机理）；
    #   * 列**错的那一份**（用户装外部 XXMI 时列了内置那份）⇒ XXMI 去重不掉
    #     ⇒ `Inject('d3d11.dll, d3d12.dll, d3d11.dll')` ⇒ 第二次注入必然失败
    #     ⇒ 「注入额外库 … 失败：DLL 注入失败！」**并中断整个启动**（2026-10-04 第二个用户）。
    #
    # ⇒ 所以：**列，但只列"当前生效 XXMI 自己的那份 loader"** —— 由 `launcher.active_efmi_loader()`
    #   从 XXMI 配置的 `Importers.<active>.Importer.importer_folder` 解析出来。
    extra_libraries_include_efmi_dll: bool = True
    # 这条策略改过两版（True → False → True），老配置里躺着显式值 ⇒ 需要**一次性迁移**到新策略
    # （同 `hotkey_default_applied` 的做法：迁过一次就不再动用户后来的选择）。
    efmi_dll_order_applied: bool = False
    # **热重载**（2026-10-04 用户要求）找游戏窗口用的标题关键字（逗号分隔；留空 = 用默认那组）。
    # 终末地的窗口标题随语言/启动方式变化，所以做成可配置 + 一组宽松默认值；
    # 命中不了就会明确报"没找到游戏窗口"，而不是静默什么都不做。
    game_window_keywords: str = ""
    # ⚠️ **一键启动前自动净化游戏目录**（2026-10-04 用户要求，**默认开**）。
    #
    # 原话：「在设置做个开关，一键还原终末地清除所有第三方注入，**默认开**，
    # 开了之后**不管是不是管理器注入的，都要去掉（要备份）**」。
    #
    # 语义：只要游戏目录里出现**原版不会有的**注入痕迹（proxy DLL、`plugin\*.dll`、
    # 别的工具留下的 `d3dx.ini` / `ShaderFixes\` / OptiScaler / ReShade 残留…），
    # 一律**先备份再移走**、并把系统原版补回去；随后自检按**当前开关**把我们自己
    # 要用的那一份重新铺好 —— 于是"清干净"与"功能还在"不再互斥。
    # 备份落在 `runtime\game_backup\<时间戳>\`，随时可一键还原。默认 True。
    clear_game_injections_on_launch: bool = True
    # **一键启动用「无界面」方式拉游戏**（`XXMI Launcher.exe --nogui --xxmi EFMI <game>`）。
    #
    # 2026-11-29 曾因「`--nogui` 下 XXMI 仍弹模态框、失败无可见输出」**默认关**；
    # ★ 2026-12-03 用户拍板**改回默认开**（原话：「把无窗口启动改成默认开」）——
    #   少点一次 Start，注入与启动在一条链上跑完，便于复现/对照。
    # ⚠️ 已知限制：Mods 里有「无限资源槽触发器」类 Mod 时 XXMI 会弹「性能提示」，
    #   `--nogui` 下没有主窗口承载它、流程会卡住（表现是「点了没反应」）；此时把
    #   这个开关关掉、回到可见窗口点 Start 即可。
    launch_nogui: bool = True
    # ⚠️ **自动把游戏目录 / 数据根加进 Windows Defender 白名单**（2026-10-04 用户要求，
    # **默认开**：原话是「3 默认开，在设置留个开关」）。
    #
    # 为什么需要：安全软件把文件当威胁隔离掉，是这个项目**已知的问题类** ——
    # 表现是「明明修好了，第二天又缺文件 / 玩着玩着游戏起不来了」；而这次反馈者的退出码正是
    # `0xC0000135 STATUS_DLL_NOT_FOUND`（有 DLL 没加载起来），"杀毒隔离"是最吻合的机制之一。
    # 与其每次弹窗让用户自己去点，不如默认替他加好 —— 用户一贯的判据是
    # 「**能自动补齐的就别让他手动**」。
    #
    # ⚠️ 代价（用户已知情并选择默认开）：这些目录下的文件不再被 Defender 实时扫描。
    # ⚠️ **对 360 / 火绒这类第三方杀毒无效** —— 它们没有通用的命令行排除接口，
    #    那种情况只能继续用弹窗引导用户手动加白名单。
    defender_exclusions_enabled: bool = True
    selected_mods: list[str] = field(default_factory=list)
    auto_update_dependencies: bool = False
    # **程序更新通道**（2026-12-05 用户要求：「设置加个项，更新正式版或预览版，
    #   预览版指向 prelatest」+「默认保持正式版」）：
    #   * `stable`（默认）= GitHub 的 `releases/latest`，只含正式版 —— 普通用户永远撞不上测试包；
    #   * `preview` = 同时查**最新预发布**（beta）与正式版 latest，按版本号取更高者；
    #     任一条查不到时回退另一条。
    update_channel: str = "stable"
    # 默认为 True：XXMI Launcher 的 exe 要求管理员权限（非管理员启动会直接报
    # WinError 740），而用户要的是「零配置启动即用」，所以默认就按管理员处理。
    require_admin: bool = True
    # **上次运行时的数据根**（= config.json 所在目录；打包后就是 exe 所在目录）。
    # 用途（2026-10-02 群反馈修）：把程序目录**改名 / 搬到别的路径**之后，配置里那些
    # "旧数据根的绝对路径"会失效 —— 界面一直显示旧目录、灰色的又改不了，还会在旧位置
    # 重建出一整条空目录树（反馈原话：「我把主路径改了文件名，然后他没识别出来」
    # 「又重新给我新建了一个空白文件」）。加载时拿它跟当前数据根一比，就能把这些残留
    # 路径**自动改写回相对路径**（见 `_relocate_stale_paths`）—— 用户什么都不用做。
    data_root: str = ""

    _config_path: str = field(default="", init=False, repr=False)
    # 最近一次加载时被自动纠正的路径字段（"字段: 旧值 -> 新值"），供日志留痕。
    _relocated: list[str] = field(default_factory=list, init=False, repr=False)

    # ★★ **锁定所有路径**（2026-12-13 用户要求：「像内置 xxmi 一样把路径栏变成灰色不允许更改、
    #   同时改为默认」）。开着 = 上面整排路径全部由程序按内置布局算（`paths.apply_autopath` 每次
    #   加载/保存覆盖一遍），设置页路径栏置灰收起；关着 = 完全回到原行为。
    #   ⚠️ 默认 **False**；必须追加在类末尾（字段顺序守护要求老字段一个字不动）。
    auto_manage_paths: bool = False
    eff_dir: str = ""                         # EFF 安装包目录，留空 = <主路径>/runtime/eff
    eff_injection: bool = True                # 启动前自动补齐并注入 EFF（Lite 与完整版均保留）
    eff_hotkey: str = ""                      # EFF 唤起热键；留空保留 eff.ini 原值（界面默认显示 INSERT）
    # 切换 Mod 时不自动发 F10 重载（用户 2026-12-26 要求默认开启：改配置即可切换，更快；
    # 若个别老 Mod 不生效，可在设置页关闭或点面板「重载」按钮）。必须追加在类末尾。
    panel_skip_auto_reload: bool = True

    # ---------------------------------------------------------------
    # Persistence
    # ---------------------------------------------------------------
    @classmethod
    def load(cls, path: Path | None = None) -> "AppConfig":
        """读配置：默认路径在这里解析，顺序与判断在 usecases/config/load.py。

        兼容 str 入参：这里的类型标注是 Path，但传字符串时原先会直接 AttributeError
        （str 没有 `.is_file()`）—— 单元测试都传 Path 所以一直没暴露
        （2026-10-01 实测：`EndfieldModControllerApi("...config.json")`）。
        """
        return _load.load(cls, Path(path) if path else DEFAULT_CONFIG_PATH, _ports())

    def path_defaults(self) -> dict[str, str]:
        """每个路径字段的出厂默认值（相对数据根；没默认值的字段是空串）。

        「锁定所有路径」开着时 `usecases/config/paths.apply_autopath` 按它覆盖。
        直接读 dataclass 默认值，别在这里再抄一份 —— 两份默认值迟早会对不上。
        """
        result: dict[str, str] = {}
        for item in fields(self):
            if item.name.startswith("_") or item.default is MISSING:
                continue
            if isinstance(item.default, str):
                result[item.name] = item.default
        return result

    def apply_autopath(self) -> list[str]:
        """「锁定所有路径」开着 ⇒ 路径覆盖成程序算的那份（判据见 `usecases/config/paths.py`）。"""
        return _uc_paths.apply_autopath(_ports(), self)

    def autofill(self, *, deep: bool = True) -> list[str]:
        """把留空的关键路径按内嵌组件补齐（浅/深两条路径见 usecases/config/autofill.py）。"""
        return _autofill.autofill(_ports(), self, deep=deep)

    # ── 「有未落盘的改动」标记（2026-10-06）────────────────────────────────────
    # 为什么需要：`api.EndfieldModControllerAPI.config` 这个 property 会在磁盘 mtime 变化时
    # **整份重新 load 并替换内存对象**（为了让"用户在设置页改配置"对运行中的进程即时生效）。
    # 但若此时内存里**有还没 save 的改动**，那次 reload 会把改动整份丢掉 —— 随后 save()
    # 再把旧值写回磁盘，用户看到的就是"开关关掉之后过一会又自己打开了"。
    # 这里让配置对象自己记住这个状态，判据就不必依赖每个调用方守规矩。
    def __setattr__(self, name: str, value: Any) -> None:
        object.__setattr__(self, name, value)
        # 下划线开头的是运行期缓存（`_config_path` / `_relocated` …），不参与落盘
        if not name.startswith("_"):
            object.__setattr__(self, "_has_unsaved_changes", True)

    def has_unsaved_changes(self) -> bool:
        """内存里有没有**还没写进磁盘**的改动（见 `__setattr__` 的说明）。"""
        return bool(getattr(self, "_has_unsaved_changes", False))

    def save(self, path: Path | None = None) -> None:
        """保存配置（原子写 + 清脏标记）；失败语义见 usecases/config/persist.py。"""
        _persist.save(_ports(), self, path)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        return {k: v for k, v in data.items() if not k.startswith("_")}

    # ---------------------------------------------------------------
    # Path helpers
    # ---------------------------------------------------------------
    @property
    def base_dir(self) -> Path:
        if not (cp := self._config_path): return PROJECT_ROOT
        if (c := getattr(self, "_base_dir_cache", None)) and c[0] == cp: return c[1]
        object.__setattr__(self, "_base_dir_cache", (cp, r := Path(cp).resolve().parent)); return r

    def resolve_path(self, value: str | Path) -> Path:
        raw, path = str(value), Path(value).expanduser()
        base = None if path.is_absolute() else self.base_dir
        if (cache := getattr(self, "_resolve_cache", None)) is None: cache = {}; object.__setattr__(self, "_resolve_cache", cache)
        if (hit := cache.get((base, raw))) is not None: return hit
        return cache.setdefault((base, raw), (cache.clear() if len(cache) >= 256 else None) or (path.resolve() if base is None else (base / path).resolve()))

    @property
    def library_path(self) -> Path:
        return self.resolve_path(self.library_dir)

    @property
    def effective_selected_mods(self) -> list[str]:
        """**真正要 stage 的 Mod**：所有"游戏里会加载什么"的入口都必须走这里。

        * 「皮肤 Mod」总开关（`efmi_injection`）关掉时 → **一律空**。
          注意这**不是**"不注入 EFMI"（那会让终末地直接起不来，用户 2026-10-02 实测：
          「efmi 关了直接终末地拉不起来」），而是"一个皮肤都不加载"—— 注入照旧、
          `Mods` 目录清空。用户原话：「**我手动关了所有皮肤 mod 就可以进了**」。
        * 开关开着时 = 用户在库里勾选的那些。

        为什么要收成一个入口：这个项目里决定 staging 的调用点有 8 处（一键启动、生成控制器、
        自检补齐、检查修复…），各写各的就会出现"某个入口把皮肤又装回去了"（多入口一致性，
        2026-10-01 issue #6 的教训）。
        """
        if not self.efmi_injection:
            return []
        return list(self.selected_mods or [])

    @property
    def runtime_path(self) -> Path:
        return self.resolve_path(self.runtime_dir)

    @property
    def builtin_runtime_path(self) -> Path:
        return self.resolve_path(self.builtin_runtime_dir)

    @property
    def staging_mods_path(self) -> Path:
        return self.resolve_path(self.staging_mods_dir)

    @property
    def dependency_manifest_path(self) -> Path:
        return resolve_dependency_manifest(self.dependency_manifest, self.base_dir)
    @property
    def xxmi_launcher_path(self) -> Path | None:
        """XXMI Launcher 的 exe（四条回落规则与 2026-11-28 的开关口径见 usecases/config/paths.py）。"""
        return _uc_paths.xxmi_launcher_path(_ports(), self)

    @property
    def migoto_loader_path(self) -> Path | None:
        return _uc_paths.migoto_loader_path(self)

    @property
    def official_launcher_path(self) -> Path | None:
        return _uc_paths.official_launcher_path(self)

    @property
    def game_exe_path(self) -> Path | None:
        return _uc_paths.game_exe_path(self)

    @property
    def reshade_dll_path(self) -> Path | None:
        """DLSS5 的 ReShade 底座（d3d12.dll）。留空时回退到内置 dlss5 目录。"""
        return _uc_paths.reshade_dll_path(_ports(), self)

    @property
    def dlss5_path(self) -> Path:
        return self.resolve_path(self.dlss5_dir)

    @property
    def dlss5_dll_path(self) -> Path:
        return self.dlss5_path / "d3d12.dll"

    @property
    def dlss5_ini_path(self) -> Path:
        return self.dlss5_path / "ReShade.ini"

    @property
    def dlss5_enhancer_addon_path(self) -> Path:
        return self.dlss5_path / "renodx-endfield-enhancer.addon64"

    @property
    def staging_auto_value(self) -> Path:
        r"""**给界面/打开目录用**的中转目录：生效 EFMI 的 `Mods`（判据见 usecases/config/staging.py）。

        为什么不是那个字段：`staging_mods_dir` 是用户在某个时刻存下来的值，开「使用内置」
        之后它可能还指着外部 EFMI 的 `Mods` —— 用户点「打开中转目录」看到的是一份 Mod，
        游戏实际加载的是另一份（2026-12-13 现场）。这里一律给"游戏真正读的那个"。

        ⚠️ 必须**把端口注进去**算（`_ports()`）：直接用 `self` 会绕开出题里的
        `builtin_xxmi_launcher` 打桩点，读到的就不是"生效的那份"了。
        """
        return Path(_uc_staging.staging_auto_value(_ports(), self))

    @property
    def efmi_dir(self) -> Path | None:
        """EFMI 目录（判据是「目录在不在」而不是「d3d11.dll 在不在」，见 usecases/config/paths.py）。"""
        return _uc_paths.efmi_dir(_ports(), self)

    def _is_builtin_staging(self) -> bool:
        """当前 staging 目录是不是「内置那份」（空值或落在内置 runtime 下都算）。"""
        return _uc_paths.is_builtin_staging(self)

    def _external_efmi_mods(self) -> Path | None:
        """用户**自己那份** XXMI 的 `EFMI\\Mods`；内置那份不算「外部」（见 usecases/config/paths.py）。"""
        return _uc_paths.external_efmi_mods(_ports(), self)

    @property
    def efmi_dll_path(self) -> Path | None:
        """EFMI 注入用的 `d3d11.dll`（含回退到 XXMI 包目录那段，见 usecases/config/paths.py）。"""
        return _uc_paths.efmi_dll_path(_ports(), self)

    @property
    def secondary_motion_root(self) -> Path | None:
        return _uc_paths.secondary_motion_root(_ports(), self)

    @property
    def secondary_motion_exe(self) -> Path | None:
        return _uc_paths.secondary_motion_exe(_ports(), self)

    @property
    def secondary_motion_tool_dir(self) -> Path | None:
        return _uc_paths.secondary_motion_tool_dir(_ports(), self)

    @property
    def poser_path(self) -> Path:
        """Poser 安装包目录：默认 `<主路径>/runtime/poser`。

        包本体不随我们分发（上游 AGPL-3.0），由依赖页 / 一键启动从官方 Release
        下载到这里；它自己的安装向导再把这几个文件复制进游戏目录。
        """
        value = self.poser_dir.strip()
        return self.resolve_path(value) if value else self.runtime_path / "poser"

    @property
    def eff_path(self) -> Path:
        """EFF 安装包目录：默认 `<主路径>/runtime/eff`。"""
        value = self.eff_dir.strip()
        return self.resolve_path(value) if value else self.runtime_path / "eff"

    @property
    def jiggle_efmi_path(self) -> Path:
        """老版本组件目录：默认 `<主路径>/runtime/jiggle_efmi`。

        ⚠️ 2026-12-12（卡 #40）：这个目录**不再由本程序写入**。它现在唯一的作用是
        「本地收编」—— 老版本留在 `_payload/EndfieldJiggleEFMI` 的那份被搬进 Mod 库
        （见 `usecases/library/touch_mod.py`）。新版用户根本不会有这个目录。
        """
        value = self.jiggle_efmi_dir.strip()
        return self.resolve_path(value) if value else self.runtime_path / "jiggle_efmi"

    @property
    def reshade_runtime_path(self) -> Path:
        return self.runtime_path / "reshade"

    @property
    def user_ini_path(self) -> Path:
        return self.staging_mods_path.parent / "d3dx_user.ini"

    @property
    def managed_mods_path(self) -> Path:
        return self.staging_mods_path / "EndfieldModControllerManaged"

    @property
    def controller_dir(self) -> Path:
        return self.staging_mods_path / "MC_Controller"

    def store_path(self, value: str | Path) -> str:
        """把「程序自己算出来的路径」按配置该有的存法归一化（规则见 config_paths.store_relative）。

        * 落在**数据根里**的 → 存**相对路径**：数据根改名/搬家后天然跟随；
        * 落在数据根外的（你自己那份 XXMI、游戏目录、外部 Mod 库…）→ **原样保留**绝对路径。

        凡是「把程序算出来的路径写进配置」的地方都该过这一道，别再直接写 `str(path)`。
        """
        return _store_relative(self.base_dir, value)

    def normalize_blank_paths(self) -> list[str]:
        """把「留空 = 自动」的路径字段补回默认值（规则见 usecases/config/autofill.py）。"""
        return _autofill.normalize_blank_paths(self)

    def ensure_dirs(self) -> None:
        """建出本程序要用的目录，但绝不在数据根之外的历史残留位置凭空建（见 usecases/config/paths.py）。"""
        _uc_paths.ensure_dirs(_ports(), self)

    def validate(self) -> list[str]:
        """返回拦住启动的问题清单（四条路径 + staging 与库重叠，见 usecases/config/validate.py）。"""
        return _validate.validate(_ports(), self)
