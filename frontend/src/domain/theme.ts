// SPDX-License-Identifier: AGPL-3.0-only
// 主题的**领域判断**：白名单与归一规则只在这里写一次。
//
// 为什么要收敛：同一份白名单原先存在于三处（后端 `config/defaults.py`、前端 `store.js`、
// 首屏内联脚本 `index.html`），改一处漏两处 = 用户选的配色存不住、下次启动被静默改回浅色。
// 现在前端只有这一个真源，首屏脚本与后端白名单靠一条守护测试对齐。

/** 底色白名单（唯一真源；顺序即设置页下拉顺序）。 */
export const THEME_BASES = ["light", "dark"] as const;

/** 强调色白名单（唯一真源）。 */
export const THEME_ACCENTS = ["blue", "amber", "cyan", "violet", "emerald"] as const;

export type ThemeBase = (typeof THEME_BASES)[number];
export type ThemeAccent = (typeof THEME_ACCENTS)[number];

/** 旧版把强调色当整套主题存（`mc-theme=amber`）；遇到就迁移成「深色 + 该强调色」。 */
const LEGACY_THEMES: Readonly<Record<string, ThemeAccent>> = {
  amber: "amber",
  cyan: "cyan",
  violet: "violet",
  emerald: "emerald",
};

/**
 * 归一化主题：任何输入都变成 (底色, 强调色) 两个合法值。
 *
 * 非法值一律回落到默认（浅色 + 蓝），与旧行为一致——**不抛错**：
 * 主题是显示用，配置脏了也要能把界面画出来。
 */
export function normalizeTheme(base: unknown, accent: unknown): [ThemeBase, ThemeAccent] {
  const rawBase = String(base ?? "").toLowerCase();
  let rawAccent = String(accent ?? "").toLowerCase();
  let nextBase: string = rawBase;
  const legacy = LEGACY_THEMES[rawBase];
  if (legacy) {
    rawAccent = legacy;
    nextBase = "dark";
  }
  const safeBase = (THEME_BASES as readonly string[]).includes(nextBase)
    ? (nextBase as ThemeBase)
    : "light";
  const safeAccent = (THEME_ACCENTS as readonly string[]).includes(rawAccent)
    ? (rawAccent as ThemeAccent)
    : "blue";
  return [safeBase, safeAccent];
}
