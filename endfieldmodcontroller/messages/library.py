# SPDX-License-Identifier: AGPL-3.0-only
"""文案片段：Mod 库 / 分类 / 激活与中转 / 原版基线 / 游戏目录净化。

键是 `域.语义`（点分小写）；`{名字}` 是 `msg()` 的占位符。加条目时写一句注释说明用在哪。
"""
from __future__ import annotations

MESSAGES: dict[str, str] = {
    # ── 公共（跨域复用）──────────────────────────────────────────────────
    # 基线 / 净化 / ReShade 注入都按这一句报"探测不到游戏目录"。
    "common.game_dir_not_found": "没有找到游戏目录",

    # ── 官方基线：官方接口与对话（baseline/upstream.py、usecases/baseline/official.py）
    "baseline.api_http_error": "官方接口返回 {code}（{reason}）",
    "baseline.api_request_error": "请求官方接口失败: {error}",
    # fetch_official 里 got["message"] 为空时的兜底（不带错误详情）。
    "baseline.api_request_failed": "请求官方接口失败",
    "baseline.api_bad_json": "官方接口返回的不是 JSON",
    "baseline.api_not_object": "官方接口返回的不是对象",
    "baseline.no_download_base": "没有下载基址",
    "baseline.cdn_file_missing": "官方 CDN 上没有这个文件",
    "baseline.file_missing": "文件不存在",
    "baseline.size_mismatch": "大小 {actual_size} ≠ 官方 {official_size}",
    "baseline.md5_mismatch": "md5 与官方不一致",
    "baseline.sha256_mismatch": "sha256 与官方不一致",
    "baseline.file_missing_path": "文件不存在: {path}",
    "baseline.read_error": "读不出来: {error}",
    "baseline.not_json_object": "顶层必须是 JSON 对象",
    "baseline.no_useful_fields": "没读到任何有用字段（需要 anchors 或 files）",
    "baseline.official_write_failed": "写 official.json 失败: {error}",
    "baseline.official_imported": "已导入官方清单（{count} 个文件）",
    "baseline.no_file_path": "官方响应里没有 file_path（拿不到单文件下载基址）",
    "baseline.official_fetched": "已获取官方基线（版本 {version}）",

    # ── 官方基线：采集 / 清理 / 修复 / 状态（usecases/baseline/）
    "baseline.read_failed": "读不到: {error}",
    "baseline.base_dir_failed": "建基线目录失败: {error}",
    "baseline.manifest_write_failed": "写基线清单失败: {error}",
    "baseline.captured": "已记录 {count} 个系统模块的基线指纹（不保存文件副本）",
    "baseline.purge_failed": "清理旧备份失败: {error}",
    "baseline.legacy_backup_removed": "已清理 {names}",
    "baseline.legacy_backup_none": "没有旧的本地备份副本",
    "baseline.official_unavailable": "拿不到官方基线",
    "baseline.official_unavailable_hint": "{reason}（断网时会这样；稍后再试，或先用官方启动器修复）",
    "baseline.official_unreadable": "官方基线写盘后读不回来",
    "baseline.no_download_base_hint": "没有官方下载基址（先获取官方基线）",
    "baseline.download_incomplete": "{path} 下载不完整（{written} / {expected_size} B）",
    "baseline.download_cancelled": "已取消下载 {path}",
    "baseline.download_failed": "下载 {path} 失败: {error}",
    "baseline.restored": "已还原 {path}（{size} B）",
    "baseline.no_manifest": "没有原版基线 —— 先用官方启动器「校验 / 修复游戏文件」，再备份基线",
    "baseline.not_in_manifest": "基线里没有 {relative}（它可能是用户没备份过的模块）",
    "baseline.not_in_official": "官方基线里没有 {relative}（原版可能不包含该文件）",
    "baseline.global_server_notice": "当前游戏目录疑似国际服（GRYPHLINK），官方基线校验仅支持国服接口，请勿按国服差异直接替换文件",
    "baseline.probe_failed_summary": "有 {count} 个官方文件拉取/核对失败，无法确认是否与官方一致",
    "baseline.download_failed_plain": "下载 {relative} 失败",
    "baseline.digest_mismatch": "官方下载的 {relative} 与基线指纹不一致（拒绝使用）",
    "baseline.restored_short": "已还原 {relative}",
    "baseline.anchor_md5_missing": "拿不到 game_files 的 md5（本地或官方缺一项），无法核对版本",
    "baseline.anchors_match": "游戏目录与官方基线一致（版本 {version}）",

    # ── 激活与中转：依赖去重 / 拒绝 staging（usecases/activation/）
    "activation.known_bad_skipped": "已知会导致游戏崩溃，已自动跳过（{bad_reason}）",
    "activation.dedupe_same_side": "{side}优先：同一侧有多份，只启用最后安装的「{name}」",
    "activation.dedupe_blocked": "{side}优先：已屏蔽{drop_side}的「{name}」",
    "activation.staging_refused": "拒绝 staging：{conflict}。这会动到你的 Mod 库，已中止（库内文件一个都没动）。\n请到设置页把「Staging Mods 目录」改成**不在 Mod 库里、也不包含 Mod 库**的位置（默认的内置 XXMI 就是安全的：runtime\\builtin\\XXMI\\EFMI\\Mods），Mod 库（{library_root}）保持原样。",
    "activation.clearing_refused": "拒绝清空 staging：{conflict}。这会动到你的 Mod 库，已中止（库内文件一个都没动）。",

    # ── 游戏目录净化（usecases/gameclean/）
    "gameclean.baseline_read_failed": "读原版基线失败: {error}",
    "gameclean.already_clean": "游戏目录已经是干净的（没有发现非原版文件）",
    "gameclean.dry_run_plan": "预演：将备份并移走 {count} 项",
    "gameclean.moved_to_backup": "已备份并移走 {count} 项；备份在 {backup_dir}",
    "gameclean.detect_failed": "检测失败：{error}",
    "gameclean.ngx_injector_absent": "未检测到第三方 NGX 注入器",
    "gameclean.ngx_injector_gone": "第三方注入器已不在游戏目录",
    "gameclean.ngx_conflict_reason": "OptiScaler 截获 NGX 调用，导致 DLSS5 的神经渲染无法生效（成功NR帧 0 / 0xBAD00001）",
    "gameclean.ngx_injector_moved": "已把第三方 NGX 注入器（OptiScaler）备份并移走：{names} → {backup_dir}",
    "gameclean.ngx_injector_nothing": "没有需要处理的文件",
    "gameclean.prelaunch_switch_off": "设置里关掉了「启动前清除第三方注入」",
    "gameclean.prelaunch_game_running": "游戏正在运行，跳过启动前净化",
    "gameclean.no_backups": "没有找到任何游戏目录备份",
    "gameclean.no_restorable_backups": "没有找到可还原的备份（仅有冲突隔离备份，已拒绝把冲突文件放回游戏目录）",
    "gameclean.backup_stamp_missing": "找不到 stamp 为 {stamp} 的备份。可用的是：{stamps}",
    "gameclean.manifest_corrupt": "备份清单损坏: {error}",
    "gameclean.game_dir_missing": "原游戏目录不存在: {game_dir}",
    "gameclean.restored": "已从 {stamp} 的备份还原 {count} 项",
    "gameclean.restored_partial": "已从 {stamp} 的备份还原 {count} 项，但有 {failed} 项失败",
    "gameclean.backup_dir_failed": "创建备份目录失败: {error}",
    "gameclean.files_backed_up": "已备份 {count} 个文件到 {stamp}",
    "gameclean.nothing_to_backup": "游戏目录里没有需要备份的文件",
    "gameclean.plugin_payload_disabled": "已被停用的插件副本（残留，同样不是原版）",
    "gameclean.plugin_payload_injected": "会被加载器代理注入游戏进程",

    # ── Mod 库：分类说明 / 触摸形变 Mod 收编（usecases/library/）
    "library.default_description": "角色外观替换/切换",
    "library.adopt_blocked": "不搬 {source}：{reason}",
    "library.adopt_failed": "把 {name} 收进 Mod 库失败: {error}",
    "library.jiggle_adopted": "已把旧的 EndfieldJiggle 目录收进 Mod 库（以后由「辅助 Mod」页统一开关）",
    "library.jiggle_in_library": "EndfieldJiggle 已在 Mod 库",
    "library.jiggle_optional_no_download": "这是可选 Mod：到上游仓库下载后拖进 Mod 库即可被识别（本程序不再代为下载）",
    "library.jiggle_optional": "这是可选 Mod：到上游仓库下载后拖进 Mod 库即可被识别",
    "library.jiggle_in_library_hint": "已在 Mod 库（「辅助 Mod」页勾选它，一键启动会按普通 Mod 铺进 EFMI\\Mods）",
}
