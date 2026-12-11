// SPDX-License-Identifier: AGPL-3.0-only
// 主题「底色 + 强调色」的**行为**断言：直接调 store.js，看 <html> 属性 / localStorage /
// 落盘调用 / 首屏脚本跑完的 DOM 状态，而不是去源码里找字符串（那正是要消灭的写法）。
//
// 取代 tests/frontend/test_theme_base_accent.py 里的源码断言：
//   * test_whitelists_match_frontend 的 "store.js 里有这两行 export" 那半；
//   * test_tokens_define_accent_and_soft_by_base（tokens.css 里有某个选择器）；
//   * test_first_paint_script_sets_both_attributes（index.html 里有某段代码）。
// 后端的白名单与旧配置迁移仍留在 pytest（那是 Python 侧行为）。
import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";
import { beforeAll, afterAll, beforeEach, describe, expect, it, vi } from "vitest";

// 模块作用域取文件（vitest 里 import.meta.url 只在模块顶层可靠）。
const readFrontend = (rel) => readFileSync(new URL("../" + rel, import.meta.url), "utf-8");

const calls = vi.hoisted(() => []);
vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    calls.push([method, ...args]);
    return {};
  }),
  bridgeReady: () => true,
  waitForBridge: async () => true,
  reportFrontendError: () => {},
}));

import {
  THEME_ACCENTS,
  THEME_BASES,
  applyTheme,
  currentAccent,
  currentTheme,
  normalizeTheme,
  setTheme,
  setThemeAccent,
  store,
} from "../src/store.js";

const html = () => document.documentElement;
const attr = (name) => html().getAttribute(name);
const cssVar = (name) =>
  window.getComputedStyle(html()).getPropertyValue(name).trim();

beforeEach(() => {
  store.theme = "light";
  store.themeAccent = "blue";
  store.state = { config: {} };
  html().removeAttribute("data-theme");
  html().removeAttribute("data-theme-accent");
  calls.length = 0;
});

describe("底色与强调色是两个独立维度", () => {
  it("applyTheme 把两个属性写到 <html> 并存进 localStorage（首屏脚本读它）", () => {
    expect(applyTheme("dark", "amber")).toEqual(["dark", "amber"]);
    expect(attr("data-theme")).toBe("dark");
    expect(attr("data-theme-accent")).toBe("amber");
    expect(localStorage.getItem("mc-theme")).toBe("dark");
    expect(localStorage.getItem("mc-theme-accent")).toBe("amber");
  });

  it("setTheme 是唯一入口：界面属性 + store + 落盘调用 + config 一起变，也能被读回", async () => {
    store.state = { config: { theme: "light" } };
    expect(await setTheme("dark")).toBe("dark");

    expect(attr("data-theme")).toBe("dark");
    expect(store.theme).toBe("dark");
    expect(store.themeAccent).toBe("blue");
    expect(store.state.config.theme).toBe("dark");
    expect(store.state.config.theme_accent).toBe("blue");
    expect(calls).toEqual([["save_config", { theme: "dark", theme_accent: "blue" }]]);
    // 下次启动的回填走的是同一份 localStorage
    expect([currentTheme(), currentAccent()]).toEqual(["dark", "blue"]);
  });

  it("setThemeAccent 只换强调色，底色不动（两个下拉互不干扰）", async () => {
    applyTheme("dark", "amber");
    store.theme = "dark";
    store.themeAccent = "amber";

    expect(await setThemeAccent("emerald")).toBe("emerald");

    expect(attr("data-theme")).toBe("dark");
    expect(attr("data-theme-accent")).toBe("emerald");
    expect(store.theme).toBe("dark");
    expect(store.themeAccent).toBe("emerald");
    expect(calls).toEqual([["save_config", { theme: "dark", theme_accent: "emerald" }]]);
  });

  it("旧版六套主题值迁移成「深色 + 该强调色」，非法值回落到 light + blue", async () => {
    for (const legacy of ["amber", "cyan", "violet", "emerald"]) {
      await setTheme(legacy);
      expect([attr("data-theme"), attr("data-theme-accent")]).toEqual(["dark", legacy]);
      expect(store.theme).toBe("dark");
      expect(store.themeAccent).toBe(legacy);
    }
    expect(normalizeTheme("neon", "rainbow")).toEqual(["light", "blue"]);
    applyTheme("neon", "rainbow");
    expect([attr("data-theme"), attr("data-theme-accent")]).toEqual(["light", "blue"]);
  });

  it("白名单就是声明的两组值，并且每个值都真的生效（不会被子集回落掉）", () => {
    expect(THEME_BASES).toEqual(["light", "dark"]);
    expect(THEME_ACCENTS).toEqual(["blue", "amber", "cyan", "violet", "emerald"]);
    for (const base of THEME_BASES) {
      applyTheme(base, "blue");
      expect(attr("data-theme")).toBe(base);
    }
    for (const accent of THEME_ACCENTS) {
      applyTheme("dark", accent);
      expect(attr("data-theme-accent")).toBe(accent);
    }
  });
});

describe("tokens.css 真的给每套主题定了变量（靠 CSS 层叠验证，不是找选择器文本）", () => {
  let style;
  beforeAll(() => {
    style = document.createElement("style");
    style.textContent = readFrontend("src/styles/tokens.css");
    document.head.appendChild(style);
  });
  afterAll(() => style.remove());

  const accentAt = (base, accent) => {
    applyTheme(base, accent);
    return cssVar("--accent");
  };
  const softAt = (base, accent) => {
    applyTheme(base, accent);
    return cssVar("--accent-soft");
  };

  it("每个强调色推出不同的 --accent；淡底 --accent-soft 按底色分开定", () => {
    const values = THEME_ACCENTS.map((accent) => accentAt("light", accent));
    for (const value of values) expect(value).toMatch(/^#[0-9a-f]{6}$/i);
    expect(new Set(values).size).toBe(THEME_ACCENTS.length);

    for (const accent of THEME_ACCENTS) {
      expect(softAt("light", accent)).toMatch(/^#[0-9a-f]{6}$/i);
      expect(softAt("dark", accent)).toMatch(/^#[0-9a-f]{6}$/i);
      expect(softAt("light", accent)).not.toBe(softAt("dark", accent));
    }
    // 2026-12-11 视觉换版：5 套强调色都在深色底上**提亮**（旧实现只有 blue 分了明暗，
    // 其余在深色底偏暗、按钮与开关读不清）。契约改成"深色底更亮"，不钉具体色值：
    // 钉色值会让换视觉时必须改测试，而"深色要更亮"才是真正要守的东西。
    const luminance = (hex) => {
      const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    for (const accent of THEME_ACCENTS) {
      const light = accentAt("light", accent);
      const dark = accentAt("dark", accent);
      expect(light).toMatch(/^#[0-9a-f]{6}$/i);
      expect(dark).toMatch(/^#[0-9a-f]{6}$/i);
      expect(luminance(dark)).toBeGreaterThan(luminance(light));
    }
  });
});

describe("首屏内联脚本（在样式表之前生效，避免先闪一下默认色）", () => {
  /** 按真实入口把 index.html 跑一遍，返回它执行完内联脚本后 <html> 上的状态。 */
  const paint = (stored) => {
    const page = new JSDOM(readFrontend("index.html"), {
      url: "http://localhost/index.html",
      runScripts: "dangerously",
      beforeParse(win) {
        for (const [key, value] of Object.entries(stored)) win.localStorage.setItem(key, value);
      },
    });
    const root = page.window.document.documentElement;
    const result = [root.getAttribute("data-theme"), root.getAttribute("data-theme-accent")];
    page.window.close();
    return result;
  };

  it("回填两个属性：默认 light+blue、存过的原样恢复、旧值迁移成 dark、非法值回落", () => {
    expect(paint({})).toEqual(["light", "blue"]);
    expect(paint({ "mc-theme": "dark", "mc-theme-accent": "violet" })).toEqual(["dark", "violet"]);
    expect(paint({ "mc-theme": "amber" })).toEqual(["dark", "amber"]);
    expect(paint({ "mc-theme": "emerald" })).toEqual(["dark", "emerald"]);
    expect(paint({ "mc-theme": "neon", "mc-theme-accent": "rainbow" })).toEqual(["light", "blue"]);
  });
});
