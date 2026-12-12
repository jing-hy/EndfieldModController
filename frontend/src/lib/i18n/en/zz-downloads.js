// SPDX-License-Identifier: AGPL-3.0-only
// 「下载页」重写（第二基准轮 lane downloads）新增的英文词条。
// 独立成文件：i18n 用 import.meta.glob 合并 en/*.js，加词条不用改别人的片段。
export default {
  // 汇总卡的状态
  "状态读取失败": "Status unavailable",
  "正在读取下载状态…": "Reading download status…",
  // 队列卡
  "项在跑": "in progress",
  "已停滞": "Stalled for",
  "等待中": "Waiting",
  // 下载 Mod 卡
  // 官方文件修复链
  "个文件没补回，先不自动启动": "files still missing — not launching automatically",
};