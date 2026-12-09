# SPDX-License-Identifier: AGPL-3.0-only
"""诊断模块共享的**纯数据**（接口层，供 diag/* 与 usecases/diag/* 同时引用）。

这里只放常量：字段名、文件名、版本表、退出码常量。
用例层允许 import 本模块 —— 与 `net/constants.py`、`crash/constants.py` 同一约定：
**纯数据不算依赖实现**。
"""

from datetime import datetime

#: 本次进程的会话 id（日志文件名用它，进程生命周期内不变）。
#: ⚠️ 放在纯数据模块里而不是用例层的运行期状态：**适配器不许 import 用例层**，
#: 而会话日志路径要由接口层拼出来。
SESSION_ID = datetime.now().strftime("%Y%m%d-%H%M%S")

# 面板 addon 自己写的日志名（**不是** `endfieldmodcontroller.addon.log`，见 addon 的 addon_log_path()）
ADDON_LOG_NAME = "modecontroller.addon.log"
# 老名字保留：还能读懂以前导出的包
ADDON_LOG_LEGACY_NAMES = ("endfieldmodcontroller.addon.log",)
# ReShade 扫描 add-on 的两个后缀（同名同时存在 ⇒ 第二次注册必失败）
ADDON_SCAN_SUFFIXES = (".addon", ".addon64")

# `GetExitCodeProcess` 在"进程还活着"时返回的就是这个值（`STILL_ACTIVE`）。
# 进程监视靠"进程名消失"作为退出判据时会有竞态：可能刚好在它还没退干净的瞬间读码，
# 这时必须**把它当成"没读到"**而不是一个退出码（259 不是任何真实退出码）。
STILL_ACTIVE = 259

# 游戏**自带**的系统模块的**参考**大小。
# ⚠️ 只用来在诊断报告里标「与记录不一致」，**不是权威判据**：权威是 `game_original`
#    基线（sha256）。
# 2026-12-03 重装实测（1671 文件 / 67.91 GB）：游戏目录里**只有** `d3dcompiler_47.dll`
#    4,524,496 B，**没有** `vulkan-1.dll`（旧版启动器/更新包才放它；旧装实测过 1,695,280）。
#    所以这里不再列 vulkan-1 —— 列了只会让每一份诊断包都报一条假警报。
GAME_ORIGINAL_MODULE_SIZES = {
    "d3dcompiler_47.dll": 4_524_496,
}

# 「最近一次自检结论」留痕文件（相对 runtime 根）。
MOD_CONFLICT_STATE_NAME = "_state/mod_conflicts.json"

# 采集清单里"这次没抓到"的三种状态（`ok` / `missing` / `error`，见 manifest 渲染）。
CAPTURE_STATUSES = ("ok", "missing", "error")

# 单个 zip 条目的默认上限（超了收尾部并在包内注明被截断）。
ZIP_ITEM_MAX_BYTES = 8 * 1024 * 1024
