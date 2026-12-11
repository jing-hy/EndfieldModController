// SPDX-License-Identifier: AGPL-3.0-only
// 界面格式化（纯函数）：单位与人话数字只在这里算，页面不再各写一份。
// ⚠️ 行为必须与旧实现一致（别"顺手优化"）：这些数字在测速、进度、日志里反复出现。

/** 人类可读的字节数（B / KB / MB）。 */
export function humanSize(bytes: unknown): string {
  const n = Number(bytes) || 0;
  if (!Number.isFinite(n) || n <= 0) return "0 B";
  if (n >= 1048576) return (n / 1048576).toFixed(1) + " MB";
  if (n >= 1024) {
    // 10 KB 以下保留一位小数：整数截断会让 1.4 KB/s 显示成 1 KB/s，慢速时看不出还在动。
    const kb = n / 1024;
    return (kb >= 10 ? kb.toFixed(0) : kb.toFixed(1)) + " KB";
  }
  // ⚠️ 必须取整到一位：速度是浮点 EMA，直接拼字符串会把一长串小数印到界面上。
  return n.toFixed(1) + " B";
}

/** 秒数 → mm:ss（进度条与倒计时用）。 */
export function fmtTime(seconds: unknown): string {
  const s = Math.max(0, Math.floor(Number(seconds) || 0));
  const m = Math.floor(s / 60);
  return `${String(m).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}
