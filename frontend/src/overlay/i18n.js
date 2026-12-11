// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层自己的 i18n 小工具。
//
// 为什么不直接 import `../lib/i18n.js`：那个模块为了写盘会 import `lib/bridge.js`，
// 而那条桥**失败会弹系统对话框**（覆盖层是透明置顶窗口，弹框会穿透到游戏画面）。
// 面板只需要"读字典 + 翻译"，这里自己读同一份英文片段，顺带把这块依赖挡在窗口外。
//
// 语言来源与主界面一致：localStorage 的 `mc-lang`（主界面 applyLang 写的同一份）。
// 面板不提供语言开关（那是设置页的事），下次呼出面板就会跟上。
import EN from "../lib/i18n/en/zz-overlay.js";

function initialLang() {
  try {
    return localStorage.getItem("mc-lang") === "en" ? "en" : "zh";
  } catch (e) {
    return "zh";
  }
}

const lang = initialLang();

/** 中文原文 ⇒ 当前语言文案（翻不到就原样返回中文）。 */
export function t(key) {
  const text = String(key == null ? "" : key);
  if (!text) return "";
  if (lang !== "en") return text;
  return EN[text] || text;
}
