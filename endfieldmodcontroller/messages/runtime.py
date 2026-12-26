# SPDX-License-Identifier: AGPL-3.0-only
"""文案片段：启动编排 / 覆盖层与面板 / 乳摇与摆姿 / ReShade / 自更新 / 组件更新。

键是 「域.语义」（点分小写）；「{名字}」是 msg() 的占位符。加条目时写一句注释说明用在哪。
"""
from __future__ import annotations

MESSAGES: dict[str, str] = {
    # ── 公共（跨域复用；不重复定义已有键）────────────────────────────────
    # 「探测不到游戏目录」的另一种说法（与 library.common.game_dir_not_found 那句不同）。
    "common.game_dir_unresolved": "未定位到游戏目录",
    # 轻量版没有 ReShade 时的统一理由（launch / reshade / 组件更新共用）。
    "common.lite_no_reshade": "轻量版不含 ReShade",
    # 非 Windows 平台的统一拒绝理由（杀毒隔离区还原等）。
    "common.not_windows": "非 Windows 平台",
    # 下载地址为空时的统一失败原因（自更新 / 组件更新共用）。
    "common.no_download_url": "没有拿到可用的下载地址",
    # 压缩包不存在（Poser / 乳摇安装包导入共用）。
    "common.archive_missing": "压缩包不存在: {path}",
    # 解包/搬迁失败后的统一收尾（Poser / 乳摇安装包导入共用）。
    "common.update_failed": "更新失败: {error}",
    # 组件键不认识（启动编排的插件开关 / 会话层的组件表共用）。
    "common.unknown_component": "未知组件: {key}",
    # 没配 XXMI Launcher（启动编排 / 诊断摘要共用）。
    "common.xxmi_not_configured": "未配置 XXMI Launcher",

    # ── 公告（alerts.py）─────────────────────────────────────────────
    "alerts.response_not_object": "alerts.json 的响应不是对象",
    "alerts.content_unparsable": "alerts.json 内容无法解析：{error}",
    "alerts.content_missing": "alerts.json 里既没有 content 也没有 alerts 列表",
    "alerts.top_level_not_object": "alerts.json 顶层必须是一个对象",
    # 公告没写标题时的兜底标题。
    "alerts.default_title": "公告",
    "alerts.raw_invalid": "raw 路线拿到的不是合法的 alerts 文档",
    # 「还原配置」完成 / 撤销时的三句。
    "alerts.safe_mode_restored": "已还原配置：注入开关全部关闭、游戏目录第三方文件已备份移走",
    "alerts.safe_mode_partial": "还原配置未全部完成（开关已关闭，请查看日志确认哪一步失败）",
    "alerts.no_restore_point": "没有找到还原点（可能没执行过还原配置）",
    "alerts.switches_restored": "注入开关已恢复；如游戏仍在运行，退出后可从备份还原游戏目录",
    "alerts.switches_and_game_restored": "注入开关与游戏目录备份已一并恢复",

    # ── 杀毒隔离区还原（antivirus.py）──────────────────────────────────
    "antivirus.restore_needs_admin": "需要管理员权限才能从隔离区还原",
    "antivirus.mpcmdrun_missing": "找不到 MpCmdRun.exe（{path}）",
    "antivirus.non_admin_exclusions_unreadable": "非管理员权限无法读取 Defender 白名单（不代表白名单缺失）",
    "panel.overlay_disabled": "统一面板已关闭",
    "nr_autostart.dlss5_disabled": "DLSS5 插件已关闭",

    # ── 组件更新（componentupdate/、usecases/componentupdate/）───────────
    # 本机 DLSS5 运行库变体 + 架构，形如 official（RTX 50 系（sm_120））。
    "component.dlssnr_variant_tag": "{variant}（{label}）",
    # 读不出架构时的占位。
    "component.sm_unsupported": "不支持",
    "component.reshade_update_note": "官方新版可能与 DLSS5 插件不兼容（本方案实测版本为 6.8.0），更新前会备份旧底座。",
    "component.rabbitfx_note": "终末地 Mod 的共享 shader 特效前置；全库只能有一份（多份会崩）。",
    "component.eff_note": "部分 Mod 依赖 EFF 框架启动；开启后在游戏目录加载 EFF 类 Mod（游戏内按 Ins 呼出面板）。",
    "component.lite_no_reshade_base": "轻量版不含 ReShade 底座，无法更新它",
    "component.dlss5_dir_missing": "DLSS5 目录不存在: {path}",
    "component.reshade_setup_unpack_failed": "解包 ReShade 安装器失败：它不是标准 ZIP，且这台机器上没有 7z.exe",
    "component.unpack_failed": "解包失败: {detail}",
    "component.reshade_dll_missing_in_setup": "安装器里没有 ReShade64.dll",
    "component.download_replace_failed": "下载/替换失败: {error}",
    # 底座更新成功后的回退说明。
    "component.reshade_rollback_note": "如 DLSS5 神经渲染失效，把 .dll.bak-* 备份改回 d3d12.dll 即可回退。",
    # 下载失败（乳摇 / Poser 组件更新）。
    "component.download_failed": "下载失败: {error}",

    # ── 自更新（usecases/appupdate/）───────────────────────────────────
    "appupdate.replacing": "正在替换为 v{tag}，程序会自动重启。",
    # 拿不到版本号时的占位。
    "appupdate.new_version_fallback": "新版",
    "appupdate.download_failed": "下载失败：{error}",
    "appupdate.payload_too_small": "更新包异常小（{size} 字节），已放弃",
    "appupdate.payload_hash_mismatch": "更新包 sha256 校验失败（期望 {expected}…，实际 {actual}…），已删除",
    "appupdate.payload_not_exe": "更新包不是有效的 Windows 可执行文件，已删除",
    "appupdate.payload_unreadable": "读不到已下载的包：{error}",
    "appupdate.payload_size_stale": "已下载的包是 {actual_size:,} 字节，而 v{latest} 是 {expected_size:,} 字节（多半是更早版本留下的旧包）",
    "appupdate.payload_digest_stale": "已下载的包与 v{latest} 的 sha256 不一致（内容不是这一版）",
    "appupdate.ineffective_beta": "上一次安装的就是这一份，但装完版本号没有变 —— 说明发布出来的这个版本自身带了 beta 标识，重复安装也没用",

    # ── 启动编排（launch/、usecases/bootstrap.py）──────────────────────
    # 创建 _disabled 目录失败（统一管理器 / 喂帧组件共用）。
    "launch.disabled_dir_failed": "创建 _disabled 失败: {error}",
    "launch.unified_panel_confirmed": "统一管理器状态已确认",
    "launch.extra_copy_cleanup_failed": "清理多余副本 {name} 失败: {error}",
    "launch.move_failed": "移动 {name} 失败: {error}",
    # 喂帧组件的三句结果 + 两个动作词（{action} 由动作词填）。
    "launch.feed_addon_moved": "已{action}喂帧组件（{files}）",
    "launch.feed_addon_cleaned": "已清掉 {count} 个多余副本（{files}），状态已到位",
    "launch.feed_addon_noop": "喂帧组件无需{action}（已经到位）",
    "launch.feed_action_restore": "放回",
    "launch.feed_action_stop": "停用",
    "launch.dlss5_base_missing": "DLSS5 ReShade 底座不存在: {dll}",
    "launch.xxmi_path_missing": "XXMI Launcher 路径未配置",
    "launch.xxmi_config_missing": "找不到 XXMI Launcher Config.json",
    # ── 中转 Mod 目录必须跟着"生效的那个 EFMI"走（usecases/config/staging.py）──
    # 现场：开了「使用内置」但中转还指着外部 EFMI 的 Mods ⇒ Mod 铺了一处、游戏读另一处。
    "config.staging_efmi_aligned": "中转 Mod 目录已跟随当前使用的 EFMI 改成 {after}（原来是 {before}；两者不是同一个目录，Mod 不会显示）",
    "config.staging_efmi_empty": "（空 / 自动）",
    "config.staging_efmi_library_conflict": "不能把中转 Mod 目录自动改到 {wanted}：{conflict}。请把 Mod 库或 EFMI 的 Mods 目录挪开，两者不能相同或互相包含",
    "config.staging_efmi_mismatch": "中转 Mod 目录是 {current}，而当前使用的 EFMI 只读 {wanted} —— 两边不是同一个目录，Mod 不会在游戏里显示",
    "config.staging_efmi_unknown": "找不到当前生效的 EFMI 目录，无法确认中转 Mod 目录该放哪；请先装好 XXMI / EFMI（或把「使用内置」打开）",
    "launch.efmi_folder_check_failed": "检查 XXMI 的 EFMI 运行目录失败: {error}",
    "launch.efmi_loader_deploy_failed": "提前部署 EFMI loader 失败（{error}）—— 注入库可能会列到错的那份",
    "launch.xxmi_config_exists": "XXMI 配置已存在",
    "launch.xxmi_start_failed": "启动 XXMI 失败：{error}",
    "launch.xxmi_first_run_hint": "第一次启动：已临时拉起 XXMI 生成它的配置文件，随后已关闭。**请再点一次「一键启动」**，这一次才会真正进入游戏。",
    "launch.xxmi_config_timeout": "等了 {seconds}s 仍没等到 XXMI 写出配置",
    "launch.official_launcher_still_running": "官方启动器（Hypergryph Launcher / Games.exe）没能关掉。XXMI 接管启动前必须先关它，否则会报 Failed to stop already running GRYPHLINK launcher process Games.exe。请手动关掉启动器（连同托盘图标一起退出）后再点「一键启动」。",
    "launch.stale_process_holding_runtime": "旧游戏或 loader 进程仍占用 runtime 文件（WinError 32）。请手动关闭 Endfield.exe / migoto_loader2.exe 后重试。",
    "launch.multi_instance_blocked": "检测到终末地已在运行（{processes}）：同时开两个实例会让 Mod 与 ReShade 互相干扰，请先关闭正在运行的那个再启动。",
    "launch.multi_instance_none": "没有检测到正在运行的终末地",
    "launch.no_game_reshade_dxgi": "没有检测到游戏目录 ReShade，无法切换 dxgi→d3d12 模式。",
    "launch.dxgi_switch_failed": "切换 dxgi→d3d12 失败: {error}",
    "launch.signing_crypto_missing": "缺少 cryptography，无法生成 XXMI 签名密钥：{error}",
    "launch.signing_key_exists": "XXMI 签名密钥与 user_signature 均已存在",
    "launch.signing_no_username": "取不到当前登录用户名，无法生成 XXMI 的 user_signature",
    "launch.signing_key_generate_failed": "生成 XXMI 签名密钥失败：{error}",
    "launch.signing_key_generated": "已生成 XXMI 签名密钥并写入 user_signature（{dir}）",
    "launch.signing_crypto_missing_apply": "缺少 cryptography，无法为 XXMI 设置签名（pip install cryptography）",
    "launch.signing_key_missing": "找不到 XXMI 私钥: {key_file}",
    # XXMI 要管理员权限（spawn 那条带「自动提权会丢工作目录」的解释）。
    "launch.xxmi_needs_admin": "XXMI Launcher 需要管理员权限。请关闭本控制器，{hint}后重试 —— 自动提权会让它丢失工作目录，导致游戏进不去。",
    # XXMI 要管理员权限（启动编排那条短版）。
    "launch.xxmi_needs_admin_short": "XXMI Launcher 需要管理员权限。请关闭本控制器，{hint}后重试。",
    "launch.elevated_target_missing": "目标不存在：{exe}",
    "launch.elevated_only_exe": "只允许管理员启动 .exe，收到的是 {name}",
    "launch.elevated_untrusted_path": "这个路径既不是内置 XXMI、也不是你配置里的启动器：{exe}\n（配置的是：{configured}）—— 出于安全，未以管理员身份启动它。",
    "launch.elevated_refused": "拒绝以管理员身份启动 —— {reason}",
    "launch.elevate_request_failed": "请求管理员权限失败，ShellExecuteW 返回 {result}",
    "launch.xxmi_unavailable_builtin_off": "没有可用的 XXMI Launcher：当前关掉了「使用内置 XXMI/EFMI」，程序不会自动下载 —— 请在设置页填上你自己的 XXMI Launcher 路径，或者把「使用内置 XXMI/EFMI」打开",
    "launch.xxmi_builtin_download_failed": "内置 XXMI 缺失且自动下载失败：{error}（可到「依赖」页点「自动安装/更新」重试）",
    "launch.xxmi_builtin_exe_missing": "内置 XXMI 装完却找不到 Launcher exe（安装包结构可能变了），请到「依赖」页重新安装",
    "launch.xxmi_builtin_installed": "已自动安装内置 XXMI：{path}",
    "launch.xxmi_config_read_failed": "读取 XXMI 配置失败：{error}",
    "launch.xxmi_config_bad_format": "XXMI 配置格式异常",
    "launch.xxmi_already_pointed": "XXMI 已指向游戏目录（{name}）",
    "launch.xxmi_config_write_failed": "写入 XXMI 配置失败：{error}",
    "launch.xxmi_config_write_unverified": "已尝试写入 XXMI 配置，但回读不一致 —— 多半是有 XXMI 实例正开着（它退出时会覆盖）。请关掉 XXMI 再点一次「一键启动」。",
    "launch.xxmi_config_reread_failed": "回读 XXMI 配置失败：{error}",
    "launch.xxmi_pointed": "已让 XXMI 指向游戏目录（{fields}）",
    "launch.system_modules_missing": "缺少系统模块：{modules}（游戏目录里已被净化移走，需要从官方 CDN 补回）",
    "launch.elevated_hint_exe": "右键 EndfieldModController.exe 选「以管理员身份运行」",
    "launch.elevated_hint_source": "右键 run.bat（或 run.vbs）选「以管理员身份运行」",
    "launch.xxmi_launcher_missing": "找不到可用的 XXMI Launcher。到「依赖」页点「自动安装/更新」装好内置 XXMI，或在设置页填上你自己的 XXMI Launcher 路径。",
    "launch.xxmi_opened_default": "已以系统默认方式（等同双击）打开 XXMI Launcher；请在它的 EFMI 界面里启动游戏。",
    "launch.builtin_components_missing": "缺少内置组件：{names}。已停止启动（不在启动流程里下载）—— 到「下载」页点「下载并补齐组件」装好再启动。",
    "launch.integrity_failed": "完整性检查失败: {detail}",

    # ── 摆姿（poser.py）──────────────────────────────────────────────
    "poser.pack_download_failed": "Poser 安装包下载失败: {error}",
    "poser.pack_not_ready": "Poser 安装包未就位（{status}）",
    "poser.pack_dir_missing": "找不到 Poser 安装包目录：{path}",
    "poser.deploy_script_missing": "安装包里没有 tools\\deploy.ps1：{path}",
    "poser.wizard_timeout": "Poser 向导超时（{seconds} 秒未结束）",
    "poser.wizard_start_failed": "启动 Poser 向导失败: {error}",
    "poser.wizard_failed": "Poser 向导执行失败（exit {code}）：{detail}。手动兜底：双击安装包里的「安全安装.bat」，选含 Endfield.exe 的游戏目录。",
    "poser.wizard_done": "Poser 向导 {action} 完成",
    "poser.already_enabled": "Poser 已经是启用状态",
    "poser.not_installed_cannot_enable": "还没装 Poser（先在依赖页安装），没法启用",
    "poser.enable_failed": "启用失败（游戏在运行时文件会被占用，先退出游戏）: {error}",
    "poser.enabled": "已启用 Poser",
    "poser.already_disabled": "Poser 已经是停用状态",
    "poser.not_installed_no_disable": "还没装 Poser，无需停用",
    "poser.disable_failed": "停用失败（游戏在运行时文件会被占用，先退出游戏）: {error}",
    "poser.disabled": "已停用 Poser（下次进游戏不再加载）",
    "poser.pack_not_ready_hint": "Poser 安装包未就位（{path}）——依赖页点「自动安装/更新」，或直接点「一键启动」会自动下载",
    "poser.game_running_install": "游戏正在运行（PID {pid}）—— Poser 安装向导要求先完全退出游戏再装",
    "poser.game_running_uninstall": "游戏正在运行（PID {pid}）—— 请先完全退出游戏再卸载 Poser",
    "poser.archive_unreadable": "压缩包无法读取: {error}",
    "poser.archive_not_poser": "压缩包里没有 plugin\\poser.dll，不像 Endfield Poser 安装包",
    "poser.browser_open_failed": "打不开浏览器: {error}",
    "poser.web_ui_opened": "已在浏览器打开 Poser 摆姿页",
    "poser.web_ui_not_ready": "游戏还没在跑（或面板未就绪）：先启动游戏并进入可操作角色的场景，再打开摆姿页。（{reason}）",
    # 读不到 18923 端口的兜底理由。
    "poser.web_ui_port_unreadable": "读不到 18923 端口",

    # ── EFF（eff.py / usecases/eff/）────────────────────────────────────
    "eff.pack_download_failed": "EFF 安装包下载失败: {error}",
    "eff.pack_not_ready": "EFF 安装包未就位（{status}）",
    "eff.pack_missing": "找不到 EFF 安装包（{path}）—— 请先在依赖页下载补齐",
    "eff.already_enabled": "EFF 已经是启用状态",
    "eff.not_installed_cannot_enable": "还没装 EFF（先在依赖页安装），没法启用",
    "eff.enable_failed": "启用失败（游戏在运行时文件会被占用，先退出游戏）: {error}",
    "eff.enabled": "已启用 EFF",
    "eff.already_disabled": "EFF 已经是停用状态",
    "eff.not_installed_no_disable": "还没装 EFF，无需停用",
    "eff.disable_failed": "停用失败（游戏在运行时文件会被占用，先退出游戏）: {error}",
    "eff.disabled": "已停用 EFF（下次进游戏不再加载，你的 EFF 配置与 Mod 仍保留）",
    "eff.pack_not_ready_hint": "EFF 安装包未就位（{path}）—— 依赖页点「自动安装/更新」，或直接点「一键启动」会自动下载",
    "eff.archive_unreadable": "压缩包无法读取: {error}",
    "eff.archive_not_eff": "压缩包里没有 plugin\\eff.dll，不像 EFF 安装包",
    "eff.deploy_failed": "部署 EFF 文件到游戏目录失败: {error}",

    # ── 覆盖层门禁（usecases/overlay/）───────────────────────────────
    "overlay.gate_game_not_running": "终末地没在运行",
    "overlay.gate_waiting_stable": "正在等终末地稳定运行",
    "overlay.gate_delay": "终末地刚启动，等够 {seconds} 秒再显示面板",
    "overlay.gate_no_launch_intent": "这次不是从管理器启动的游戏（没有一键启动记录）",
    "overlay.gate_running_before_launch": "游戏在点「一键启动」之前就已经在跑了",
    "overlay.gate_xxmi_not_seen": "本次启动没有拉起过 XXMI（不是从管理器启动的）",
    "overlay.gate_not_injected": "进程里没有 EFMI 的 d3d11.dll（XXMI 没注入成功）",
    "overlay.gate_waiting_injection": "正在等 XXMI 把 d3d11.dll 注进进程（最多再等 {seconds} 秒）",
    "overlay.gate_ready": "管理器启动 + XXMI 已注入",
    "overlay.gate_ready_unreadable": "管理器启动 + 已拉起 XXMI（反作弊导致读不到进程模块，按已注入处理）",

    # ── 统一面板（usecases/panel/）──────────────────────────────────
    "panel.send_f10_failed": "发 F10 失败：{error}",
    "panel.bad_action_id": "动作号不合法：{wire_id!r}",
    "panel.action_not_found": "没有这个动作：{wire_id}",
    "panel.throttled": "点太快了，稍等一下",
    "panel.reload_game_not_running": "终末地当前没有运行，无法重载",
    "panel.reload_queued": "已排队重载",
    "panel.not_created": "面板还没创建",
    "panel.drag_failed": "拖动失败：{error}",
    "panel.not_ready": "面板还没就绪",
    "panel.save_failed": "保存失败：{error}",
    "panel.host_not_ready": "面板宿主还没就绪",
    "panel.hide_failed": "收起面板失败：{error}",
    "panel.action_not_switchable": "这个动作不能从面板切换",
    "panel.write_user_ini_failed": "写 d3dx_user.ini 失败（文件可能被游戏占用）：{error}",
    "panel.reload_failed": "重载失败：{error}",
    "panel.unsupported_command": "按下即复位，没有可保存的档位",
    "panel.unsupported_no_variables": "解析不出可切换的变量",
    "panel.unsupported_empty_values": "候选档位为空",
    "panel.unsupported_count_mismatch": "多个变量的档位数不一致，无法合并切换",
    "panel.unsupported_targets_misaligned": "目标变量与档位对不齐",
    "panel.unsupported_info": "此 Mod 没有可调开关（外观会直接生效）",
    "panel.unsupported_hold": "按住类操作，面板里不可切换",
    "panel.unsupported_eff": "这是 EFF 专用 Mod，EFMI 不会加载；请安装 EFF 框架（v2.0.15+）",
    "panel.manifest_no_actions": "动作清单里没有 actions 数组",
    "panel.manifest_not_generated": "动作清单还没生成：{path}（先在管理器里准备好 Mod，再打开面板）",
    "panel.manifest_unreadable": "动作清单读不出来：{path}（{error}）",
    "panel.manifest_bad_format": "动作清单格式不对：{path}",

    # ── ReShade 注入与运行时（usecases/reshade/）──────────────────────
    "reshade.loader_proxy_detail": "第三方加载器 DLL：转发系统导出并注入 plugin/*.dll",
    "reshade.plugin_payload_detail": "会被加载器代理注入游戏进程的插件 DLL",
    "reshade.no_injection_manifest": "没有找到注入清理记录",
    "reshade.manifest_read_failed": "读取清单失败: {error}",
    "reshade.overlay_backend": "统一面板由外部覆盖层承载（panel_backend={backend}），不再向 ReShade 目录写 addon",
    "reshade.font_switch_off": "面板字体开关已关闭",
    "reshade.ini_missing": "没有 {path}",
    "reshade.no_cjk_font": "系统里找不到中文字体（msyh/simhei/…）",
    "reshade.ini_read_failed": "读取失败: {error}",
    "reshade.ini_write_failed": "写入失败: {error}",
    "reshade.manifest_no_target": "还原清单里没有记录目标路径（global_reshade_apps.json 不完整），未做任何改动",
    # 备份文件不见了（附手动修法；反引号包住 Apps= 那一行）。
    "reshade.backup_missing_manual": "找不到备份文件，**没有做任何改动**：\n  {backup}\n\n你可以手动编辑 {target}，把 Endfield.exe 加回 `Apps=` 那一行（或直接删掉这一行让 ReShade 自己重新收集）。\n清单已保留，修好备份后可以再点一次还原。",
    "reshade.restore_target_failed": "还原 {target} 失败: {error}",

    # ── 乳摇（usecases/sbm/）─────────────────────────────────────────
    "sbm.game_dir_already_recorded": "乳摇管理器的游戏目录已记录",
    "sbm.settings_write_failed": "写入 settings.json 失败: {error}",
    "sbm.game_dir_recorded": "已记录乳摇管理器的游戏目录: {path}",
    "sbm.manager_exe_missing": "未找到 SecondaryMotion.Manager.exe —— 去依赖页装一下乳摇工具（默认装到 <主路径>/runtime/secondary_motion）",
    "sbm.launch_failed": "启动失败: {error}",
    "sbm.manager_data_warning": "管理器已打开，但插件数据没补齐（它会要求你重新选游戏目录）: {error}",
    "sbm.disabled_config_missing": "注入成功，但插件自报 DISABLED_SAFE：**它读不到自己的配置**（plugin/sbm_log.txt 里写着 runtime/config.json missing/invalid）—— 多半是数据根不对：插件按 sbm.dll 的位置往上两级找 SecondaryMotion/，管理器写的那份不在那里。把 plugin/sbm_log.txt 发出来即可定位是哪一侧（不是注入太早，重进游戏也不会变）",
    "sbm.disabled_not_il2cpp": "注入成功，但插件自报 DISABLED_SAFE（它把自己关掉了）—— 常见原因：进程里还没有 GameAssembly.dll 就注入，或插件数据不完整（见 plugin/sbm_log.txt）",
    "sbm.tool_dir_create_failed": "无法创建工具目录 {path}: {error}",
    "sbm.archive_no_manager": "压缩包里没找到 SecondaryMotion.Manager.exe",
    # 用例层的组合根说明（只在被误用时抛出）。
    "sbm.ports_composition_root": "组合根在 adapters/sbm_ports.py；用例层只声明形状",

    # ── 热重载：抢前台失败时的"此刻前台是谁"（只用于诊断日志）─────
    "hot_reload.foreground_none": "（没有前台窗口）",
    "hot_reload.foreground_unreadable": "（读取失败）",
    "hot_reload.foreground_desc": "{process}[{cls}] {title!r} {width}x{height}（{mark}）",
    "hot_reload.foreground_is_game": "游戏主窗口",
    "hot_reload.foreground_other_window": "其他程序窗口",
    "hot_reload.not_foreground_note": "热重载: 游戏窗口没抢到前台（F10 仍然照发）；此刻前台 = {foreground}",
    "hot_reload.panel_hide_retry": "面板重载：游戏窗口没抢到前台 —— 先收起面板再发一次 F10",
    "hot_reload.keys_windows_only": "发键只支持 Windows",
    "hot_reload.keys_window_missing": "没找到可发键的游戏窗口（按进程名 Endfield.exe 找、并会跳过覆盖层）",
    "hot_reload.keys_bad_wire": "动作号不合法：{wire_id!r}",
    "hot_reload.keys_send_failed": "面板切档发键失败: {error}",

    # ── 设备结论 / 文件看守 / PE 依赖（deviceinfo / filewatch / pedeps）──
    "deviceinfo.verdict_rtx_unreadable": "检测到 RTX 显卡但**读不出架构**（型号串里没有可识别的数字）→ 请以游戏面板的「成功NR帧」为准，并把诊断包发我们（`deviceinfo` 需要补一条型号规则）",
    "deviceinfo.verdict_not_rtx": "检测到 NVIDIA 显卡但**不是 RTX 系列**（GTX 10 系及以下 / GTX 16 系 / MX 等）→ 这些卡没有 tensor core，DLSS5 神经渲染跑不起来（硬件不支持，不是配置问题）",
    "deviceinfo.verdict_no_nvidia": "**未检测到 NVIDIA 显卡**（AMD / Intel / 核显 / 无独显）→ DLSS5 神经渲染在此机器上无法启用，属于硬件不支持、不是配置问题",
    "deviceinfo.verdict_multi": "检测到多张可用显卡：{listing} → **按架构最高的那张（{best}）** 准备运行库（变体 `{variant}`）；请让游戏用这张卡跑",
    "deviceinfo.verdict_single": "检测到 {best} → 具备 DLSS5 神经渲染的硬件前提（运行库变体：`{variant}`；若实际不出帧，看诊断包的「运行库指纹」段）",
    # ⚠ 这段会被前端 showModalDialog 用 textContent 原样显示，**不能写 markdown**。
    "filewatch.missing_files_note": "这些文件本来是在的，最近连续几次启动却不见了（补上以后又没了）。\n最常见的原因是被安全软件当成威胁隔离了（Windows Defender / 360 / 火绒），其次是被「清理垃圾 / 优化」类工具删掉。\n建议把下面的目录加入杀毒软件的「白名单 / 排除项」。如果用的是 Windows Defender，也可以用下面的按钮一键加。",
    "pedeps.not_pe": "不是 PE 文件或读不出来",
    "pedeps.no_import_table": "没有静态导入表（或解析失败）",

    # ── 启动脏环境防御（launch/fs.py、usecases/bootstrap.py）─────────────
    "launch.json_encoding_invalid": "编码异常: {error}",
    "launch.json_not_object": "顶层必须是 JSON 对象",
    "launch.stage_failed": "重建 Mod 目录失败（请确认游戏与 XXMI 已关闭，且文件未被占用或杀毒软件拦截）：{error}",
    "launch.reshade_prepare_failed": "准备 ReShade 底座与游戏内面板失败（请检查运行目录权限或文件是否被占用）：{error}",
    "launch.ensure_injections_failed": "铺设注入组件失败（请检查 XXMI 配置是否损坏或文件被占用）：{error}",
    "launch.spawn_xxmi_failed": "拉起 XXMI 启动器失败（请确认路径有效、未被杀毒软件拦截且权限足够）：{error}",

    # ── 桌面运行提示 / 暂存原语（desktop_root.py、staging/files.py）───────
    "desktop.dismiss_save_failed": "记不下「已忽略」：{error}",
    "desktop.dismiss_saved": "已记住：以后不再提醒",
    "staging.dest_exists": "目标目录已存在: {path}",
}
