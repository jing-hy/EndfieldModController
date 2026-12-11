// SPDX-License-Identifier: AGPL-3.0-only
// 主题的**界面侧动作**：读本地存的偏好、把它落到文档上。
//
// 判断（白名单 / 归一）在 `domain/theme.ts`，这里只做"怎么落到 DOM 与 localStorage"。
// 后端配置仍是权威（`refreshState()` 回来会再校正一次），本地存储只负责首帧不闪。
import { normalizeTheme } from "../domain/theme";
import type { ThemeAccent, ThemeBase } from "../domain/theme";

const STORAGE_BASE = "mc-theme";
const STORAGE_ACCENT = "mc-theme-accent";

export interface ThemeChoice {
  base: ThemeBase;
  accent: ThemeAccent;
}

/** 从 localStorage 读（隐私模式下读不到就回默认）。 */
export function readStoredTheme(): ThemeChoice {
  try {
    const [base, accent] = normalizeTheme(
      localStorage.getItem(STORAGE_BASE) || "light",
      localStorage.getItem(STORAGE_ACCENT),
    );
    return { base, accent };
  } catch {
    return { base: "light", accent: "blue" };
  }
}

/**
 * 把主题落到文档上（两个 data 属性）+ 记进 localStorage。
 *
 * ⚠️ 首屏内联脚本（`index.html`）读的是同一组键与同一组白名单，
 * 改这里要同步那条脚本（有守护测试对齐）。
 */
export function applyThemeToDocument(base: unknown, accent: unknown): ThemeChoice {
  const [safeBase, safeAccent] = normalizeTheme(base, accent);
  if (typeof document !== "undefined") {
    document.documentElement.setAttribute("data-theme", safeBase);
    document.documentElement.setAttribute("data-theme-accent", safeAccent);
  }
  try {
    localStorage.setItem(STORAGE_BASE, safeBase);
    localStorage.setItem(STORAGE_ACCENT, safeAccent);
  } catch {
    /* 隐私模式忽略 */
  }
  return { base: safeBase, accent: safeAccent };
}
