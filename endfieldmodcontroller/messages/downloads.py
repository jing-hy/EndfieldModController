# SPDX-License-Identifier: AGPL-3.0-only
"""文案片段：下载器 / 网络线路 / 商城 / Mod 下载任务 / 组件与依赖 / DLSS5。

键是 `域.语义`（点分小写）；`{名字}` 是 `msg()` 的占位符。加条目时写一句注释说明用在哪。
"""
from __future__ import annotations

MESSAGES: dict[str, str] = {
    # ── pack：分卷解压与原子落位（assets/packing.py）────────────────────────
    # 压缩流没读到结尾（分卷缺失/被截断）
    "pack.incomplete_stream": "压缩流不完整（分卷缺失或被截断）",
    # 解出来的大小与清单不符
    "pack.size_mismatch": "解压大小不符：得到 {written:,} B，清单要求 {expected_size:,} B",
    # 解出来的内容哈希与清单不符
    "pack.sha256_mismatch": "sha256 校验失败（得到 {actual}…，期望 {expected}…）",

    # ── archive：解包（deps/archive.py）───────────────────────────────────
    # 外部解压器超时（10 分钟）
    "archive.timeout": "{archive}: 解压超时（600 秒）",
    # 外部解压器起不来
    "archive.tool_failed": "{archive}: 无法调用解压器 {exe}：{exc}",
    # 7z/rar 但机器上既没有 7-Zip 也没有 tar.exe
    "archive.tool_missing": "{archive}: 解压 7z/rar 需要 7-Zip（放 tools/7zip/7z.exe 或装到 PATH）或 Windows 自带的 tar.exe，两者都没找到",

    # ── builtin：内置组件（XXMI / XXMI-Libs / EFMI / Poser / Streamline）──
    # 解包后一个文件都没有
    "builtin.extract_empty": "解压结果为空",
    # 离线依赖包里的文件与清单哈希不符
    "builtin.offline_sha256_mismatch": "{asset}: 离线包里的文件 sha256 不符（期望 {expected}…，实际 {actual}…）",
    # 上游 release 里没有 x64 的 streamline-sdk 资产
    "builtin.streamline_no_x64_asset": "{repo}: 没有找到 x64 的 streamline-sdk 资产",
    # 上游资产缺下载地址
    "builtin.streamline_asset_no_url": "{repo}: 资产没有下载地址",
    # XXMI Launcher 正在运行，不能硬覆盖
    "builtin.xxmi_running": "XXMI Launcher 正在运行 —— 先把它关掉再更新（它的文件被系统占用，硬覆盖会留下半新半旧的 XXMI）",
    # XXMI-Libs 的离线包里少了 Manifest.json
    "builtin.offline_missing_manifest": "离线依赖包里缺 Manifest.json（XXMI Libraries 需要它）",
    # Poser 安装包解压后没有 plugin\poser.dll
    "builtin.poser_dll_missing": "解压后没找到 plugin\\poser.dll —— 上游安装包结构可能变了，请到上游 Release 页手动下载",
    # EFF 安装包解压后没有 plugin\eff.dll
    "builtin.eff_dll_missing": "解压后没找到 plugin\\eff.dll —— 上游安装包结构可能变了，请到上游 Release 页手动下载",
    # 安装器没有返回 BuiltinResult
    "builtin.install_no_result": "{key}: 安装没有返回结果",
    # 安装器返回了失败状态
    "builtin.install_failed": "{key}: 安装失败（{status}）",
    # Streamline SDK 包里没有 bin\x64 下的运行库
    "builtin.streamline_no_libs_in_archive": "{asset}: 包里没找到 bin\\x64 下的运行库（结构可能变了）",
    # 部署时本地还没有 Streamline 运行库
    "builtin.streamline_missing_libs": "还没下载 Streamline 运行库（缺 {names}…）",
    # 找不到游戏目录（部署运行库要用）
    "builtin.game_dir_missing": "没有找到游戏目录 —— 先用「一键启动」跑一次，或到设置页填游戏目录",
    # 游戏目录里的运行库已经与源一致
    "builtin.streamline_already_current": "运行库已是最新（与原版一致或已替换过）",
    # 预演：将要替换几个运行库
    "builtin.streamline_would_replace": "将要替换 {count} 个运行库（含备份）",
    # 备份没落盘 ⇒ 中止替换
    "builtin.streamline_backup_failed": "备份失败，已中止替换（游戏目录未改动）：{error}",
    # 替换成功
    "builtin.streamline_deployed": "已替换 {count} 个运行库（原版已备份，可一键还原）",
    # 一个文件都不需要替换
    "builtin.streamline_nothing_replaced": "没有任何文件被替换",
    # 依赖页：更新会打到用户自己在用的那份 XXMI
    "builtin.xxmi_external_update_note": "更新会打到你正在用的那份：{root}",
    # 轻量版不含 Streamline
    "builtin.streamline_lite_skipped": "轻量版不含 Streamline",
    # 一键启动遇到本地缺失 Streamline（不静默下载大包）
    "builtin.streamline_needs_download": "本机还没有 Streamline 运行库（约 263 MB）—— 到依赖页点它才会下载",
    # 组件批量更新：开关已关闭
    "componentupdate.switch_off": "开关已关闭",
    # 组件批量更新：上游查询未拿到下载地址
    "componentupdate.no_download_url": "未拿到下载地址（上游查询可能失败）",
    # 组件批量更新：未查到上游版本
    "componentupdate.upstream_missing": "未查到上游版本（请检查网络）",
    # 离线包版本低于已装版本，避免静默降级
    "builtin.offline_older_kept": "已保留较新的本地版本 {current}（离线包为 {offline}）",

    # ── assets：随包资产（基线 / 资产包 / 导入 / 修复）─────────────────────
    # 运行库偏离基线意味着什么、怎么修（接在 message 后面）
    "assets.baseline_hint_dlssnr": "；这是 DLSS5 神经渲染(NR)用的**签名运行时**，缺了/被换过就会「NR feature 未绑定、成功 NR 帧恒为 0、最新 NR NGX 结果 0xBAD00001」。删掉该文件后点「一键启动」会重新展开；若它反复消失，把 runtime\\dlss5 加进杀毒软件白名单",
    # 随包文件不在位
    "assets.baseline_missing": "{name} 不在 runtime\\dlss5（随包基线 {expected:,} 字节）{hint}",
    # 随包文件大小与基线不符
    "assets.baseline_size_mismatch": "{name} 是 {actual:,} 字节，随包基线 {expected:,} 字节 —— 可能被别的整合包替换或手动升级过{hint}",
    # 随包文件大小对但哈希不符
    "assets.baseline_hash_mismatch": "{name} 大小对但内容与基线不一致（sha256 不符）",
    # dlss5-feed 不在已知可用版本里
    "assets.feed_unknown_version": "{feed} 是 {size:,} 字节，**不在已知可用的版本**里（随包 {baseline:,} = 0.1.0；上游 1.18.0-beta.1 = 332,800、1.18.0-beta.2 = 344,064）—— 若面板「成功NR帧」长期为 0，点「一键安装/更新全部组件」换回上游版",
    # dlss5-feed 大小对但内容被改过
    "assets.feed_hash_mismatch": "{feed} 大小对但内容被改过（sha256 与随包基线不一致）",
    # 运行时清单：目录都不存在
    "assets.dlss5_dir_missing": "（runtime\\dlss5 目录不存在）",
    # 本地已经有一整套 assets
    "assets.bundle_present": "本地已有 assets",
    # 上次成功过、这次没找到资产包
    "assets.bundle_previous_ok_skipped": "上次已成功展开过内置资产；本次未找到资产包，已跳过（可点重试强制重新拉取）",
    # 24 小时冷却内再次要求拉取
    "assets.bundle_recently_attempted": "24 小时内已尝试过，跳过",
    # 查 Release 失败
    "assets.bundle_release_query_failed": "查询 Release 失败：{error}",
    # Release 里没有资产包附件
    "assets.bundle_no_asset": "Release {tag} 里没有 {pattern}.zip（发布时需把 assets 目录压成该附件一起上传）",
    # 资产包下载失败
    "assets.bundle_download_failed": "下载资产包失败：{error}",
    # 资产包解包失败
    "assets.bundle_extract_failed": "解包资产包失败：{error}",
    # 资产包里没有 assets 内容
    "assets.bundle_no_assets_content": "资产包里没有 assets\\ 内容，已忽略",
    # 资产包解出多少个文件
    "assets.bundle_extracted": "已下载并解出 {count} 个文件",
    # 展开失败时把资产名与状态补成一句
    "assets.expand_asset_status": "{name}: {status}",
    # 状态缺失时的兜底词
    "assets.status_missing": "缺失",
    # 导入：文件都不存在
    "assets.import_file_not_found": "找不到这个文件：{path}",
    # 导入：zip 打不开
    "assets.import_zip_unreadable": "这个 zip 打不开（{error}）。文件：{path}",
    # 导入：zip 是空的
    "assets.import_zip_empty": "这个 zip 是空的。文件：{path}",
    # 导入：轻量版拒收含 ReShade 组的资产包
    "assets.import_lite_bundle_rejected": "轻量版不含 ReShade：这个资产包里带着 {groups} 组，导入会把 ReShade 资产落盘。\n请改用轻量版的 assets-bundle-lite.zip（只含 RabbitFX 等非 ReShade 资产）。",
    # 导入：轻量版拒收裸运行库
    "assets.import_lite_runtime_rejected": "轻量版不含 ReShade：这个包是 DLSS 神经渲染运行库（nvngx_dlssnr），本版本不需要它。",
    # 导入：zip 读不出来
    "assets.import_zip_corrupt": "这个 zip 读不出来（{error}）。\n文件：{path}",
    # 导入：有 assets 目录但没有 manifest.json
    "assets.import_no_manifest": "这个 zip 里有 assets 目录，却没有 assets/<组>/manifest.json ——\n程序没法确认它是**依赖的随包资产**，所以不导入。\n\n文件：{path}\n目标位置：{assets_dir}\n\n（依赖的随包 zip = 完整的 assets-bundle.zip，必须带 manifest.json 与它列出的全部分卷。若这是 Mod 压缩包，请到 Mod 库导入，不是这里。）",
    # 导入：资产包不完整（缺分卷）
    "assets.import_incomplete": "这个 zip 是依赖的随包资产，但**不完整**，导入只会留下半截资产：\n{detail}{more}\n\n文件：{path}\n（重新拿一份完整的 assets-bundle.zip 再导入；本地没有 assets\\ 时一键启动也会自动拉取。）",
    # 导入：解包失败
    "assets.import_extract_failed": "解包失败（{error}）。\n文件：{path}\n应解到：{assets_dir}",
    # 导入：解出来没有 assets 内容
    "assets.import_no_assets_content": "zip 里没有可用的 assets\\ 内容。\n文件：{path}\n应解到：{assets_dir}",
    # 导入：解了但 manifest 没落到程序会读的位置
    "assets.import_manifest_not_landed": "解包执行了，但 `{assets_dir}` 下没找到任何 manifest.json —— 资产可能没落到程序会读的位置。\n文件：{path}",
    # 导入：资产包导入成功
    "assets.import_bundle_ok": "已导入依赖的随包资产：{count} 个文件（含 {groups} 组）（来自 {name}）。下一步点「一键安装/更新全部组件」或直接一键启动即可。",
    # 导入：目标目录建不出来
    "assets.import_mkdir_failed": "无法创建目标目录（{error}）。\n文件：{path}\n目标目录：{dest_dir}",
    # 导入：读运行库失败
    "assets.import_runtime_read_failed": "读这个运行库失败（{error}）。文件：{path}",
    # 导入：认不出运行库的架构
    "assets.import_runtime_unknown_arch": "认不出这份运行库的架构（它内含 {archs}）——不是 NVIDIA 的 DLSS 神经渲染运行库。\n文件：{path}",
    # 架构读不到时的兜底词
    "assets.import_arch_unreadable": "读不到",
    # 导入：写入失败
    "assets.import_write_failed": "写入失败（{error}）。\n文件：{path}\n目标目录：{dest_dir}",
    # 导入：单份运行库导入成功
    "assets.import_runtime_ok": "已导入 DLSS 神经渲染运行库，识别为变体 **{variant}**（内含架构 {archs}）。{deploy_note}",
    # 导入：单份运行库导入后尚未落位时的补充提示
    "assets.import_runtime_next_step": "下一步点「一键安装/更新全部组件」让它按你的显卡落位。",
    # 导入：既不是资产包也不是运行库
    "assets.import_not_asset_bundle": "这个 zip 里既没有 assets\\ 目录、也没有 nvngx_dlssnr*.dll —— 不是随包资产包。\n文件：{path}\n（随包资产包应含 assets/…；单份运行库 zip 应含 nvngx_dlssnr.dll）",
    # 修复：没有需要修的随包组件
    "assets.repair_no_targets": "没有需要自动修复的随包组件",
    # 修复：结论是空的时候的兜底词
    "assets.repair_nothing_to_do": "无需修复",

    # ── download：下载引擎 / 网络线路 / 任务清单 ─────────────────────────
    # 用户点了暂停/终止（各处共用同一句）
    "download.cancelled_pause": "用户暂停/终止",
    # 读取正文期间被叫停
    "download.cancelled_pause_reading": "用户暂停/终止（读取期间）",
    # 用户点了终止
    "download.cancelled_user": "用户终止",
    # 分块长度与请求的区间不符
    "download.chunk_length_mismatch": "分块长度不符：{actual} != {expected}",
    # 同一块重试 4 次仍失败
    "download.chunk_retries_exhausted": "分块 {begin}-{end} 重试 4 次仍失败：{last_error}",
    # 同一个目标文件已经有别的任务在下
    "download.destination_busy": "同一个文件已经在另一个下载任务里了（避免两个任务共写同一个临时文件）—— 等它下完再试",
    # 香蕉网 Mod 页没有可下载的文件
    "download.gamebanana_no_file": "GameBanana mod {mod_id} 没有可下载文件（file_name_contains={contains!r} 没匹配上，也没有标 Main File 的文件；页面上的文件：{available}）",
    # 上面那句里"页面上的文件"为空时的用词
    "download.gamebanana_no_file_listed": "无",
    # 下完的字节数与期望不符
    "download.incomplete_bytes": "下载不完整：{actual:,} / {expected:,} 字节",
    # 失败但保留了半成品（网络断线）—— 提示可以接着下
    "task.failed_kept_partial": "（已下的部分留着，点「继续」能接着下）",
    # 连接建立后一直没有数据
    "download.no_data_after_connect": "连接建立后 {waited}s 内没有收到任何数据（线路不通）",
    # 探测速度低于可用线，放弃这条线路
    "download.probe_too_slow": "探测速度仅 {mbps:.2f} MB/s（低于 {dead} MB/s 可用线），放弃这条线路",
    # 连接探测什么也没拿到（超时/断线）：换线路，不碰已有半成品
    "download.probe_unreachable": "连接探测没有拿到任何数据（线路暂时不可用）",
    # 读取正文超时
    "download.read_timeout": "读取 {url} 超时（{waited:.0f}s 无数据）",
    # 落位前 sha256 不符，连同工作文件一起丢弃
    "download.sha256_mismatch_discarded": "sha256 校验失败（期望 {expected}…，实际 {actual}…），已丢弃下载内容",
    # 内存下载的 sha256 不符
    "download.sha256_mismatch_memory": "sha256 校验失败（内存下载）：期望 {expected}…，实际 {actual}…",
    # 没有 token 的直连太慢 → 换线路抢块
    "download.slow_direct_no_token": "直连上次实测只有 {mbps:.2f} MB/s（低于 {slow} MB/s 可用线）且没有 token → 不在这儿单连接磨，换线路抢块",
    # 下载中心：Mod 下载任务标题
    "download.task_title_mods": "Mod 下载",
    # 下载中心：依赖/组件任务标题
    "download.task_title_deps": "依赖 / 组件下载",
    # 下载中心：官方文件修复任务标题
    "download.task_title_official": "官方文件修复",
    # 下载中心：角色立绘任务标题
    "download.task_title_avatars": "角色立绘",
    # 工作文件在落位前消失
    "download.workfile_vanished_before_move": "工作文件在落位前不见了（{name}）—— 可能是杀软隔离或并发清理；本次重新下载",
    # 工作文件在下载过程中消失
    "download.workfile_vanished_midway": "工作文件在下载过程中不见了（{name}）—— 可能是杀软隔离或并发清理；已作废进度，换线/重试会从头下",

    # ── net：线路选择与取正文 ────────────────────────────────────────────
    # 所有线路都取不到
    "net.all_lines_failed": "所有线路都取不到 {url}：{last_error}",
    # 镜像下拉：自动
    "net.line_hint_auto": "直连优先，慢或不通时自动换镜像（推荐）",
    # 镜像下拉：仅直连
    "net.line_hint_direct": "不走任何镜像（有加速器时用）",

    # ── moddl：香蕉网适配 ────────────────────────────────────────────────
    # 香蕉网返回的不是对象
    "moddl.gamebanana_invalid_payload": "返回的不是有效数据",
    # 香蕉网 Mod 页没有可下载文件
    "moddl.gamebanana_no_downloadable_file": "这个页面里没有可下载的文件",

    # ── deps：依赖落点与批量更新 ─────────────────────────────────────────
    # 某一项下载失败
    "deps.download_failed": "{key}: 下载失败",
    # install_dir 为空
    "deps.install_dir_empty": "install_dir 为空",
    # install_dir 是绝对路径或含 ..
    "deps.install_dir_unsafe_path": "install_dir 不允许绝对路径或 ..：{name!r}",
    # install_dir 跑到 Mod 库外面去了
    "deps.install_dir_outside_library": "install_dir 必须位于 Mod 库之内：{name!r}",
    # install_dir 在库里但不在 _deps 之下
    "deps.install_dir_not_under_deps": "install_dir 只允许位于 <Mod 库>\\_deps\\ 之内（不能是库里的普通 Mod 目录）：{name!r}",

    # ── store：商城 ──────────────────────────────────────────────────────
    # 详情返回的不是对象
    "store.detail_not_object": "详情返回的不是对象",
    # 取图拿到空响应
    "store.image_empty_response": "空响应",
    # 取图重试完仍失败
    "store.image_fetch_failed": "取图失败：{last}",
    # 索引正在重建
    "store.index_refreshing": "索引正在刷新，请稍后再试",
    # 返回正文解析不成 JSON
    "store.invalid_response": "返回的不是有效数据：{error}",
    # 远端索引里找不到这个 Mod
    "store.mod_missing_remote": "远端找不到这个 Mod（可能被作者删除或隐藏）",
    # 搜索词为空
    "store.search_query_empty": "搜索词不能为空",

    # ── dlss5：在线组件（ReShade 底座 / DLSS5-Feeder / iMMERSE / 运行库变体）
    # 已就位，跳过这一项
    "dlss5.already_present_skip": "已就位，跳过",
    # 某一项安装失败
    "dlss5.install_failed": "{key}: 安装失败",
    # ReShade 底座更新提示
    "dlss5.reshade_update_note": "官方新版可能与 DLSS5 插件不兼容（本方案实测版本为 6.8.0），更新前自动备份旧底座。",
    # iMMERSE 按 main 最新提交比对
    "dlss5.immersse_commit_note": "仓库没有 release，按 main 分支最新提交比对。",
    # 查 ReShade 版本失败
    "dlss5.reshade_version_query_failed": "查询 ReShade 版本失败: {error}",
    # 底座已是当前版本
    "dlss5.already_latest_no_download": "已是 {current}（最新 {latest}），无需下载",
    # 安装器里没有 ReShade64.dll
    "dlss5.reshade_dll_missing_in_setup": "安装器里没有 ReShade64.dll",
    # 安装器不是 ZIP 结构
    "dlss5.reshade_setup_not_zip": "该 ReShade 安装器不是 ZIP 结构，需要 7z.exe 才能解包（请手动替换 d3d12.dll）",
    # 下载或替换底座失败
    "dlss5.download_replace_failed": "下载/替换失败: {error}",
    # 装好某个版本
    "dlss5.installed_version": "已安装 {version}",
    # 底座的回退提示
    "dlss5.reshade_rollback_note": "如 DLSS5 失效，把 d3d12.dll.bak-* 改回 d3d12.dll 即可回退。",
    # 查 DLSS5-Feeder release 失败
    "dlss5.feeder_release_query_failed": "查询 DLSS5-Feeder release 失败: {error}",
    # release 里没有 Feeder 的 zip
    "dlss5.feeder_no_zip": "release 里没有 DLSS5-Feeder 的 zip",
    # Feeder 已是最新
    "dlss5.already_latest_tag": "已是最新 {tag}",
    # 压缩包里缺需要的成员
    "dlss5.member_missing_in_archive": "压缩包里没有 {name}",
    # 下载或解包失败（通用）
    "dlss5.download_unpack_failed": "下载/解包失败: {error}",
    # 查 iMMERSE 仓库失败
    "dlss5.immersse_query_failed": "查询 iMMERSE 仓库失败: {error}",
    # iMMERSE 拿不到最新提交
    "dlss5.immersse_no_commit": "查不到 iMMERSE 的最新提交",
    # iMMERSE 已是最新
    "dlss5.already_latest_revision": "已是最新（{revision}）",
    # 压缩包里没有匹配的 shader/贴图
    "dlss5.no_matching_shader_texture": "压缩包里没有找到匹配的 shader/贴图",
    # iMMERSE 装好多少个文件
    "dlss5.installed_files": "已安装 {count} 个文件（{revision}）",
    # 未知的运行库变体
    "dlss5.unknown_runtime_variant": "未知的运行库变体：{variant}",
    # 运行库已是这个变体
    "dlss5.runtime_in_place": "已就位（{variant}，内含 sm_{want_sm}）",
    # 查镜像 release 失败
    "dlss5.mirror_release_query_failed": "查询镜像 release 失败（{tag}）: {error}",
    # 镜像里没有可用的 zip 资产
    "dlss5.mirror_no_zip_asset": "镜像里 {tag} 没有可用的 zip 资产（上游可能已变动）",
    # 资产没有下载地址
    "dlss5.asset_no_download_url": "{tag} 的资产没有下载地址",
    # 变体下载失败
    "dlss5.download_failed": "下载失败：{error}",
    # 包里没有 nvngx_dlssnr.dll
    "dlss5.archive_missing_dlssnr": "{tag} 的包里没有 nvngx_dlssnr.dll",
    # 解包失败
    "dlss5.unpack_failed": "解包失败：{error}",
    # 包里的架构与变体不符
    "dlss5.variant_mismatch": "这个包与变体 {variant} 不符：它内含 {archs}，缺少 sm_{want_sm}（镜像可能换了内容，已拒绝安装）",
    # 变体装好（附落位结论）
    "dlss5.installed_variant": "已安装 {variant} 变体（内含 sm_{want_sm}）；{note}",
    # 轻量版没有 ReShade 侧功能
    "dlss5.lite_no_reshade": "轻量版不含 ReShade 相关功能",
    # 未知组件键
    "dlss5.unknown_component": "未知组件: {key}",
    # 架构读不到时的兜底词
    "dlss5.arch_unreadable": "读不到的架构",
}
