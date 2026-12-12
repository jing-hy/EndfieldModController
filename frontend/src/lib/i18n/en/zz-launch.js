// SPDX-License-Identifier: AGPL-3.0-only
// 英文词典片段：启动页重构新增的键（本轮 lane launch 加）。
// 约定：key = 中文原文，value = 英文；lib/i18n/en/*.js 由 i18n.js 自动合并
//（文件名 zz- 开头 ⇒ 排序在后，同键以本文件为准）。
export default {
  // ── 启动控制卡的状态行（本屏结论 + 下一步）────────────────────────────────
  "启动中": "Launching",
  "正在热重载…": "Hot reloading…",
  "热重载中": "Hot reloading",
  "启动失败": "Launch failed",
  "终末地正在运行。": "Endfield is running.",
  "游戏在跑": "Game running",
  "正在读取启动环境…": "Reading the launch environment…",
  "等待状态": "Waiting for state",
  "就绪。": "Ready.",
  "就绪": "Ready",

  // ── 运行日志卡 ────────────────────────────────────────────────────────────
  "还没有启动日志": "No launch log yet",
  "实时跟随中": "Following live",
  "日志实时跟随中": "Log following live",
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
