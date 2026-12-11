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
  "点右上「收起」再呼出一次；还不行就回管理器重新生成一次控制器。":
    "Press Hide at the top right and open the panel again; if it still fails, regenerate the controller in the manager.",
  "这个角色还没有可切换的动作。": "This character has no switchable actions yet.",
  "先在管理器里准备好 Mod，再回到游戏。":
    "Get your mods ready in the manager, then come back to the game.",

  // ── 两级列表 ──
  "返回 Mod 列表": "Back to mod list",
  "共": "total",
  "项": "items",
  "未记录": "Not recorded",
  "这个动作不在清单里了": "This action is no longer in the list",
  "不能从面板切换": "Can't be switched from the panel",

  // ── 底部与提示 ──
  "重载": "Reload",
  "正在重载 —— 请松开 Alt 键": "Reloading — release the Alt key",
  "游戏运行中": "Game is running",
  "游戏未运行 · 改动下次启动生效": "Game not running · changes apply at next launch",
  "已切换：": "Switched: ",
  "已保存：": "Saved: ",
  "切换失败": "Switch failed",
  "重载失败": "Reload failed",
  "已排队重载": "Reload queued",
  "说明没能记住，下次会再提示一次": "Couldn't save that; it will show once more next time",

  // ── 首次使用说明 ──
  "首次使用 · 统一面板": "First run · Unified panel",
  "免责声明": "Disclaimer",
  "怎么用": "How to use",
  "· 这是第三方 Mod 管理工具的游戏内面板，与游戏官方、Mod 作者均无关联。":
    "· This is the in-game panel of a third-party mod manager; it is not affiliated with the game's publisher or mod authors.",
  "· Mod 由第三方作者提供，请自行确认来源与许可；使用 Mod 的风险由你自行承担。":
    "· Mods come from third-party authors. Check their source and licence yourself; you take the risk of using them.",
  "· 请勿用 Mod 破坏游戏公平（例如把付费内容替换成免费、或加入作弊功能）。":
    "· Don't use mods to break fair play (for example unlocking paid content for free, or adding cheats).",
  "游戏内按": "In game press",
  "呼出 / 收起面板（不需要 ReShade 注入）。": "to open / hide the panel (no ReShade injection needed).",
  "先按角色分组列出所有 Mod，点进去才是这个 Mod 的细分控制。":
    "All mods are listed grouped by character; open one to see its own controls.",
  "一行就是一个档位，点一下切到下一档。": "One row is one option level — press it to switch to the next level.",
  "切换后面板会让游戏重载一次配置，大约 1 秒生效；连点多下会合并成一次。":
    "After a switch the panel reloads the game config once (about 1 second); rapid presses are merged into one reload.",
  "灰掉的行不能从面板改（例如「按下即复位」），要在游戏里按 Mod 自己的键。":
    "Greyed-out rows can't be changed from the panel (for example press-to-reset ones) — use the mod's own key in game.",
  "面板不抢游戏焦点：开着的时候你还能继续走、转视角。":
    "The panel doesn't steal game focus: you can keep moving and turning the camera while it is open.",
  "我知道了，开始使用": "Got it, start using it",
};
