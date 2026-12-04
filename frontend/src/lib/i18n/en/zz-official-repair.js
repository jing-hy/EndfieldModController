// SPDX-License-Identifier: AGPL-3.0-only
// 「官方文件修复」相关的英文词条（2026-12-04 新增）。
// 独立成文件：i18n 用 import.meta.glob 合并 en/*.js，加词条不用改别人的片段。
export default {
  "官方文件修复": "Official file repair",
  "仍不一致：": "Still mismatched: ",
  "发现与官方不一致的文件": "Files that differ from the official build",
  "官方核对结果：": "Official check: ",
  "点「去下载」会从官方 CDN 补回这些文件，进度在下载页可见；下载完会自动复检。":
    "Click Download to fetch these files from the official CDN. Progress shows on the Downloads page; it re-checks automatically afterwards.",
  "去下载": "Download",
  "稍后再说": "Later",
  "已跳过下载；随时可在下载页重试": "Download skipped. You can retry anytime from the Downloads page.",
  "已开始补回官方文件": "Started restoring official files",
  "启动修复失败": "Failed to start the repair",
  "正在与官方核对文件大小…": "Comparing file sizes with the official build…",
  "游戏目录仍有非原版文件": "The game folder still has non-official files",
  "本次移走": "Moved this time:",
  "官方核对：": "Official check: ",
  "还有": "There are still",
  "项非原版文件没被移走（可能是正在被占用），请先退出游戏再试一次。":
    "non-official files that could not be moved (they may be in use). Please exit the game and try again.",
  "没有找到游戏目录": "Game folder not found",
  "拿不到官方基线": "Cannot reach the official baseline",
  "联网失败，稍后再试": "Network request failed, please try again later",
  "获取官方基线": "Fetch official baseline",
  "官方基线：未读取": "Official baseline: not loaded",
  "官方基线：还没有（点「获取官方基线」）": "Official baseline: none yet (click Fetch official baseline)",
  "官方基线：": "Official baseline: ",
  "版本": "version",
  " · 仍有旧的本地备份副本（可点「清理旧本地备份」）":
    " · legacy local copies still present (use Clean up legacy copies)",
  "清理旧的本地备份副本": "Clean up legacy local copies",
  "会删掉 game_original\\files 目录与 manifest.json（官方基线 official.json 保留）。":
    "Deletes game_original\\files and manifest.json (official.json is kept).",
  "清理": "Clean up",
  "不清了": "Not now",
  "清理旧本地备份": "Clean up legacy copies",
  "「还原游戏本体」先移走非原版文件，再与官方比大小，不一致的去下载页补回；不动你的 Mod 库；":
    "Restore vanilla removes non-official files, compares sizes with the official build, and downloads mismatches from the Downloads page. Your mod library is untouched;",
  "正在与官方核对文件大小…（不会下载内容）": "Comparing sizes with the official build (no downloads)…",
};
