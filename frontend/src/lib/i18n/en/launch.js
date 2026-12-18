// 英文词典片段：启动页（LaunchPage.vue）。
// 约定：key = 中文原文，value = 英文；lib/i18n/en/*.js 由 i18n.js 自动合并。
// 说明：以「：」结尾的 key 在英文值里带一个尾随空格，拼接变量时不会把词粘在一起；
//      「、」「：」是纯展示分隔符（列表顿号 / 组件名与版本号之间的冒号）。
export default {
  // ── 顶部按钮 / 启动进度 / 运行日志 ─────────────────────────────────────────
  "一键启动": "One-click Launch",
  "正在启动…": "Launching…",
  "热重载": "Hot reload",
  "热重载中…": "Hot reloading…",
  "运行日志": "Runtime log",
  "清空": "Clear",
  "清空启动日志": "Clear launch log",
  "保留日志": "Keep logs",
  "启动日志已清空": "Launch log cleared",

  // ── 热重载 ────────────────────────────────────────────────────────────────
  "热重载已发起": "Hot reload started",
  "热重载没成功": "Hot reload did not succeed",
  "热重载失败：": "Hot reload failed: ",

  // ── 注入开关 ──────────────────────────────────────────────────────────────
  "注入开关": "Injection switches",
  "已开启": "On",
  "已关闭": "Off",
  "（不可用）": "(unavailable)",
  "统一面板": "Unified panel",
  "Mod 快捷键锁定": "Mod hotkey locking",
  "DLSS5 神经渲染": "DLSS5 neural rendering",
  "第一人称视角": "First-person view",
  "皮肤 Mod": "Skin Mods",
  "EFF 资源替换框架": "EFF Framework",
  "部分 Mod 依赖 EFF 启动；开启后加载 EFF 类 Mod（游戏内按 Ins 呼出面板）。": "Some mods require EFF to launch; load EFF mods (press Ins in-game for panel).",
  "已勾选需要 EFF 的 Mod": "EFF-dependent mods selected",
  "以下已勾选的 Mod 依赖 EFF 框架才能生效，但当前启动时未开启 EFF：": "These selected mods require EFF to work, but EFF is currently turned off:",
  "部分 Mod 依赖 EFF 启动；不开 EFF 直接启动时这些 Mod 不会生效。": "Some mods require EFF to launch; they will not take effect if launched without EFF.",
  "开启 EFF 并启动": "Enable EFF and launch",
  "暂不开启，继续启动": "Keep off, launch anyway",
  "取消启动": "Cancel launch",
  "…等": "…and",
  "个": " more",
  "乳摇物理效果": "Jiggle physics",
  "摆姿 / MMD 播放": "Posing / MMD playback",

  // ── 渲染 API 状态 ─────────────────────────────────────────────────────────
  "上次启动：DirectX 11": "Last launch: DirectX 11",

  // ── 启动前异常状态预警 ────────────────────────────────────────────────────
  "检测到异常状态": "Abnormal status detected",
  "异常状态": "Abnormal status",
  "详情：": "Details: ",
  "（请先读完，": "(Please read first: the button unlocks in ",
  " 秒后按钮才可点）": " s)",
  "仍然启动": "Launch anyway",
  "已按你的选择还原配置，这次不启动。": "Config restored as you chose; not launching this time.",
  "已保持配置，这次不启动。": "Config kept; not launching this time.",
  "你选择了「仍然启动」，继续。": "You chose \"Launch anyway\", continuing.",

  // ── 启动前风险确认（资源冲突 / 崩溃记忆）────────────────────────────────────
  "发现 Mod 冲突风险": "Mod conflict risk detected",
  "这套组合以前崩过": "This combo has crashed before",
  "一组 Mod": "a group of Mods",
  "先去清理": "Clean up first",
  "已按提示先去清理冲突，这次不启动。": "Going to clean up the conflicts first; not launching this time.",

  // ── 文件守护 / 杀毒软件 ───────────────────────────────────────────────────
  "有文件被反复删除": "Files keep getting deleted",
  "（见日志）": "(see the log)",
  "继续提醒我": "Keep reminding me",
  "知道了": "Got it",
  "从隔离区还原": "Restore from quarantine",
  "已还原": "Restored",
  "个文件": "files",
  "有": "There are",
  "项需要联网下载：": "items to download: ",
  "、": ", ",
  "—— 已跳到「下载」页开始下载": "— switched to the Downloads page to start",
  "完整性检查发现": "Integrity check found",
  "项缺失，开始联网下载补齐…": "items missing, downloading them now…",

  // ── 完整性检查 / 修复 ─────────────────────────────────────────────────────
  "完整性检查失败": "Integrity check failed",
  "后端没有返回检查结果。": "The backend returned no check result.",
  "未知原因": "Unknown reason",
  "没有可检查的项。": "Nothing to check.",
  "完整性检查：": "Integrity check: ",
  "项缺失": "items missing",
  "其中": "Of these,",
  "项需要联网下载": "items need downloading",
  "才能补齐：": "to finish the fix:",
  "去下载页下载": "Go to Downloads page",
  "自动修复": "Auto repair",
  "先本地修复": "Fix locally first",
  "先不修": "Not now",
  "还有": "There are still",
  "项要联网下载": "items to download",
  "稍后自己弄": "I'll handle it later",
  "修复完成，还有": "Repair finished;",
  "项没修好": "items still failing",
  "完整性已修复": "Integrity repaired",
  "所有缺失项都已补齐。": "All missing items have been filled in.",
  "修复失败": "Repair failed",

  // ── 组件更新 ──────────────────────────────────────────────────────────────
  "个组件有新版本": "components have updates",
  "：": ": ",
  "去下载页更新": "Update on Downloads page",

  // ── 一键启动的收尾判定 ────────────────────────────────────────────────────
  "启动失败：": "Launch failed: ",
  "终末地没有起来": "Endfield did not start",
  "再次启动": "Launch again",
  "先不启动": "Don't launch yet",
  "按提示再来一次一键启动…": "Running one-click launch again as prompted…",

  // ── 底部按钮 / 通用 ───────────────────────────────────────────────────────
  "操作未完成": "Operation did not complete",
  "操作失败": "Operation failed",
};
