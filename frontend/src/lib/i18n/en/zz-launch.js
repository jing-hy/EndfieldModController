// SPDX-License-Identifier: AGPL-3.0-only
// 英文词典片段：启动页重构新增的键（本轮 lane launch 加）。
// 约定：key = 中文原文，value = 英文；lib/i18n/en/*.js 由 i18n.js 自动合并
//（文件名 zz- 开头 ⇒ 排序在后，同键以本文件为准）。
export default {
  // ── 启动控制卡的状态行（本屏结论 + 下一步）────────────────────────────────
  "启动中": "Launching",
  "先跑初始化自检、重建 Mod 目录，再拉起 XXMI Launcher —— 过程中可以看下面的运行日志。":
    "It runs the init self-check and rebuilds the Mods folder first, then starts XXMI Launcher — watch the runtime log below while it works.",
  "正在热重载…": "Hot reloading…",
  "重铺配置后给游戏发 F10，让它重新读 Mod —— 游戏不用重启。":
    "Config is re-applied, then F10 is sent to the game so it re-reads your Mods — no game restart needed.",
  "热重载中": "Hot reloading",
  "这次启动没成功。": "This launch did not succeed.",
  "往下看运行日志的最后几行；常见原因是缺组件、杀毒拦截，或者第一次启动。":
    "Check the last few lines of the runtime log; the usual causes are missing components, antivirus blocking, or a first launch.",
  "启动失败": "Launch failed",
  "终末地正在运行。": "Endfield is running.",
  "改了 Mod 或配置就点「热重载」，不用重启游戏。":
    "After changing Mods or config, click \"Hot reload\" — no need to restart the game.",
  "游戏在跑": "Game running",
  "正在读取启动环境…": "Reading the launch environment…",
  "状态读完后这里会显示能干什么；现在也可以直接点一键启动。":
    "This area fills in once the state arrives; you can already click One-click Launch.",
  "等待状态": "Waiting for state",
  "就绪。": "Ready.",
  "点「一键启动」：先跑初始化自检（缺什么补什么），再拉起 XXMI Launcher。":
    "Click \"One-click Launch\": it runs the init self-check first (filling in whatever is missing), then starts XXMI Launcher.",
  "就绪": "Ready",

  // ── 运行日志卡 ────────────────────────────────────────────────────────────
  "还没有启动日志": "No launch log yet",
  "点「一键启动」之后，启动过程的每一行都会实时出现在这里。":
    "After you click One-click Launch, every line of the launch process shows up here in real time.",
  "实时跟随中": "Following live",
  "日志实时跟随中": "Log following live",
  "已停止跟随（点一键启动会继续）": "Follow stopped (click One-click Launch to resume)",
  "未开始": "Not started",

  // ── 缺系统模块 → 官方 CDN 补回 ────────────────────────────────────────────
  "缺少系统模块：": "Missing system module: ",
  "缺少系统模块": "Missing system module",
  "未知文件": "unknown file",
  " —— 已转到「下载」页从官方 CDN 补回，补完自动回来继续启动":
    " — switched to the Downloads page to fetch it from the official CDN; launching resumes automatically once it is back",
  "，已转到「下载」页补回": ", switched to the Downloads page to restore it",
  "，正在从官方 CDN 补回…": ", fetching it from the official CDN…",
};
