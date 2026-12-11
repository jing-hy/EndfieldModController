// SPDX-License-Identifier: AGPL-3.0-only
// 工具函数：**照抄旧 app.js 的实现**（行为必须一致，别"顺手优化"）。
export function escapeHtml(value) {
  return String(value == null ? "" : value)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
}

// 单位与人话数字的实现在纯函数领域层 `domain/format.ts`（可单测），这里只做兼容再导出。
export { humanSize, fmtTime } from "../domain/format";

// `await sleep(ms)` —— 等一会儿再继续（各页面原本各写一份，DepsPage 那份甚至**漏了定义**，
// 于是 `await sleep(300)` 抛 ReferenceError 被外层 catch 吞掉）。这里是唯一实现。
export function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// 站点/网址可点直接打开（用户 2026-10-01：「程序内所有给网址做了打开键的，全部去掉，
// 点击网址就可以直接打开了」）—— 点击由全局委托交给后端 open_external。
//
// ⚠️ 2026-10-04 删除本文件里原来的 `openExternal(url)`：它与 `App.vue` 里那份重复，
// 而且**直接调 `window.pywebview.api`**（绕过了 `call()` 的"桥未就绪重试 + 失败弹窗"）。
// 唯一实现留在 `App.vue`（`openExternal` → `call("open_external")`）。