// SPDX-License-Identifier: AGPL-3.0-only
// 英文词典片段：游戏内覆盖层（统一面板）—— 第二基准轮重做时新增的键。
//
// 只放面板自己用到的键；与已有词典**同名的键沿用同一措辞**（"统一面板" / "共" / "项"
// 已在 launch.js / pages.js / settings.js 里，这里保持一致，不改动主界面文案）。
// 注意：灰行的原因由后端给（`unsupported_reason` 是一整句中文），不在这里翻。
export default {
  // ── 标题栏与状态点 ──
  "统一面板": "Unified panel",
  "项可切换": "switchable",
  "已连接": "Connected",
  "未连接": "Not connected",
  "重载中": "Reloading",
  "重载中…": "Reloading…",
  "收起": "Hide",

  // ── 主体三态 ──
  "正在读取动作清单…": "Reading the action list…",
  "动作清单读不出来": "Couldn't read the action list",

  // ── 两级列表 ──
  "共": "total",
  "项": "items",
  "未记录": "Not recorded",
  "不能从面板切换": "Can't be switched from the panel",

  // ── 底部与提示 ──
  "重载": "Reload",
  "正在重载 —— 松开 Alt 键后自动生效": "Reloading — applies once you release Alt",
  "游戏运行中": "Game is running",
  "已切换：": "Switched: ",
  "已保存：": "Saved: ",
  "切换失败": "Switch failed",
  "重载失败": "Reload failed",
  "已排队重载": "Reload queued",
  "说明没能记住，下次会再提示一次": "Couldn't save that; it will show once more next time",

  // ── 首次使用说明 ──
  "免责声明": "Disclaimer",
  "怎么用": "How to use",
  "游戏内按": "In game press",
  "一行就是一个档位，点一下切到下一档。": "One row is one option level — press it to switch to the next level.",
};
