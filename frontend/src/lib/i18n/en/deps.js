// 英文词典片段：依赖页（DepsPage.vue）—— 按钮、状态卡片、导入依赖包、下载失败/完成提示弹窗。
// 约定：key = 中文原文，value = 英文；新增片段放在 lib/i18n/en/ 下，i18n.js 会自动合并。
export default {
  // ---- 顶部按钮 / 状态卡片 -------------------------------------------------
  "重新扫描": "Rescan",
  "重新读取": "Reload",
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
  "待安装": "Not installed",
  "可更新": "Update available",
  "已更新": "Updated",
  "有更新": "Update ready",

  // ---- 组件显示名（后端 component_versions()[key].name 原样送进 t()）-------
  // 2026-12-13 用户：「依赖列表也还是有中文」—— 名字与备注都是后端写的中文，
  // 以前只翻了状态徽章，整列名字仍是中文。
  "XXMI / EFMI": "XXMI / EFMI",
  "XXMI 启动器": "XXMI Launcher",
  "XXMI Libs（库）": "XXMI Libs",
  "ReShade 底座 (d3d12.dll)": "ReShade base (d3d12.dll)",
  "RenoDX DLSS5 插件": "RenoDX DLSS5 addon",
  "第一人称插件 (Enhancer)": "First-person addon (Enhancer)",
  "DLSS 运行库 (nvngx)": "DLSS runtime (nvngx)",
  "乳摇插件 (SecondaryMotion)": "Jiggle plugin (SecondaryMotion)",
  "Endfield Poser (摆姿 / MMD 播放)": "Endfield Poser (posing / MMD)",
  "EFF (Endfield Framework)": "EFF (Endfield Framework)",
  "EFMI RabbitFX（前置）": "EFMI RabbitFX (prerequisite)",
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
  " 个：": ":",
  "有": "Found",
  "知道了": "Got it",
  "检查失败": "Check failed",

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
  "下载失败：": "failed to download:",

  // ---- 暂停 / 终止 / 完成弹窗 ----------------------------------------------
  "（未命名）": "(unnamed)",
  "Mod 下载已暂停": "Mod download paused",
  "Mod 下载已终止": "Mod download stopped",
  "已停下（断点保留）。": "Paused (resume point kept).",
  "已终止（半成品已清理）。": "Stopped (partial files cleaned up).",
  "本次已经完成入库": "Successfully imported",
  "还有": "Still",
  "个没下完": "to finish",
  "Mod 下载完成": "Mod download complete",
  "已下载并入库": "Downloaded and imported",
  " 个（列表已刷新）：": " (list refreshed):",
  "另有": "Additionally,",
  "识别为": "recognized as",
  " 个没识别出角色（": " without a recognized character (",
  "、": ", ",
  "需要手动解压": "Manual extraction needed",
  "：": ": ",
  " —— ": " — ",

  // ---- 安装结束 toast ------------------------------------------------------
  "安装结束，但有": "Install finished, but",
  "安装结束，仍有": "Install finished, but still",
  "安装失败：": "Install failed: ",
  "依赖安装/更新完成": "Dependencies installed / updated",
};
