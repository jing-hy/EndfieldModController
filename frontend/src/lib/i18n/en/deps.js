// 英文词典片段：依赖页（DepsPage.vue）—— 按钮、状态卡片、导入依赖包、下载失败/完成提示弹窗。
// 约定：key = 中文原文，value = 英文；新增片段放在 lib/i18n/en/ 下，i18n.js 会自动合并。
export default {
  // ---- 顶部按钮 / 状态卡片 -------------------------------------------------
  "重新扫描": "Rescan",
  "检查并补齐": "Check and fill in",
  "导入依赖包…": "Import dependency bundle…",
  "当前没有下载": "No active downloads",
  "组件状态": "Component status",
  "被引用的依赖名": "Referenced dependency names",
  "重新安装": "Reinstall",
  "下载并启用": "Download and enable",
  "更新到": "Update to",
  "最新": "latest",

  // ---- 导入依赖包 / 安装变体 -----------------------------------------------
  "没能导入依赖包": "Couldn't import the dependency bundle",
  "导入完成": "Import complete",
  "没能安装": "Couldn't install",
  "未知原因": "Unknown reason",
  "已安装": "Installed",

  // ---- 组件状态徽章（后端 status 原样送进 t()）-----------------------------
  "已就位": "Ready",
  "已是最新": "Up to date",
  "缺失": "Missing",
  "未知": "Unknown",

  // ---- 「更新到 vX」确认弹窗 -----------------------------------------------
  "更新": "Update",
  "当前：": "Current: ",
  "未装": "Not installed",
  "最新：": "Latest: ",
  "开始更新": "Start update",
  "先不更新": "Not now",
  "正在更新": "Updating",

  // ---- dry-run「检查状态」-------------------------------------------------
  "正在检查组件状态…（只检查，不下载）": "Checking component status… (check only, nothing is downloaded)",
  " 个：": ":",
  "没有缺失的组件。": "No missing components.",
  "有": "Found",
  " 个可以更新：": " to update:",
  "没有可更新的组件。": "No components to update.",
  "要装/要更新的话，点上面的「安装缺失依赖」或「一键安装/更新全部组件」。":
    "To install or update, use \"Install missing dependencies\" or \"Install / update all components\" above.",
  "知道了": "Got it",
  "检查失败": "Check failed",
  "已检查并补齐缺失组件": "Checked and filled in missing components",

  // ---- 「需手动解压」弹窗 --------------------------------------------------
  "…另有": "…and",
  " 个": " more",
  "（Mod 库目录）": "(Mod library folder)",
  "打开下载目录": "Open download folder",
  "打不开下载目录": "Couldn't open the download folder",

  // ---- 下载失败 / 太慢弹窗 -------------------------------------------------
  "Mod 下载失败": "Mod download failed",
  "没能下下来：": "couldn't be downloaded:",
  "建议：": "Suggestions:",
  "· 或者点上面的「继续」，它会从断点接着下，已下完的部分不用重来":
    "· Or click \"Resume\" above — it continues from where it stopped, so finished parts are not downloaded again",
  "下载失败：": "failed to download:",
  "（没有更多信息，详见右侧日志）": "(No further details — see the log on the right)",

  // ---- 暂停 / 终止 / 完成弹窗 ----------------------------------------------
  "（未命名）": "(unnamed)",
  "Mod 下载已暂停": "Mod download paused",
  "Mod 下载已终止": "Mod download stopped",
  "已停下（断点保留）。": "Paused (resume point kept).",
  "已终止（半成品已清理）。": "Stopped (partial files cleaned up).",
  "本次已经完成入库": "Successfully imported",
  "还有": "Still",
  "个没下完": "to finish",
  "点本页的「继续」会从断点接着下，已下的部分不用重来。":
    "clicking \"Resume\" on this page continues from where it stopped; parts already downloaded are not repeated.",
  "没下完的那几个可以在本页重新开始。": "You can restart the unfinished ones from this page.",
  "Mod 下载完成": "Mod download complete",
  "已下载并入库": "Downloaded and imported",
  " 个（列表已刷新）：": " (list refreshed):",
  "另有": "Additionally,",
  " 个失败，可在本页重试。": " failed — retry from this page.",
  "识别为": "recognized as",
  " 个没识别出角色（": " without a recognized character (",
  "、": ", ",
  "需要手动解压": "Manual extraction needed",
  "：": ": ",
  " —— ": " — ",

  // ---- 安装结束 toast ------------------------------------------------------
  "安装结束，但有": "Install finished, but",
  " 项失败 —— 详情见右侧安装日志": " items failed — see the installation log on the right",
  "安装结束，仍有": "Install finished, but still",
  " 项缺失 —— 详情见右侧安装日志": " items missing — see the installation log on the right",
  "安装失败：": "Install failed: ",
  "依赖安装/更新完成": "Dependencies installed / updated",
};
