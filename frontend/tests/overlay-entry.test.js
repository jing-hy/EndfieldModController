// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层**入口**（overlay.html / main.js / base.css）的行为断言。
//
// 取代 tests/launch/test_overlay_window_move.py 里的源码文本断言：
//   * test_theme_attribute_is_not_pinned_on_body（overlay.html 的 body 标签里没有 data-theme）
//   * test_theme_is_set_on_document_element（overlay.html 里有 setAttribute("data-theme", …)）
//   * test_base_css_sets_panel_background（base.css 里有 #0c0e12）
//   * test_main_js_imports_base_after_tokens（main.js 里两个 import 的先后顺序）
// 做法：真的把入口页面跑一遍（JSDOM 执行内联脚本）、真的让样式表参与层叠，
// 看 DOM 属性与算出来的底色；产物（web/dist/overlay/overlay.html）仍由 pytest 断言。
import { readFileSync } from "node:fs";
import { JSDOM } from "jsdom";
import { afterAll, beforeEach, describe, expect, it, vi } from "vitest";

const readFrontend = (rel) => readFileSync(new URL("../" + rel, import.meta.url), "utf-8");

// 样式表的加载顺序只在这里用 mock 记录（真样式表由下面的层叠断言负责）。
const loadOrder = vi.hoisted(() => []);
vi.mock("../src/styles/tokens.css", () => { loadOrder.push("tokens"); return {}; });
vi.mock("../src/overlay/base.css", () => { loadOrder.push("base"); return {}; });
vi.mock("../src/overlay/OverlayApp.vue", () => ({
  default: { name: "OverlayAppStub", template: "<div class='ov-stub' />" },
}));
vi.mock("../src/overlay/bridge.js", () => ({
  call: vi.fn(async () => ({})),
  ready: () => true,
  waitReady: async () => true,
}));

/** 按真实入口把 overlay.html 跑一遍，返回它执行完内联脚本后的 DOM。 */
const paintOverlay = (stored = {}) => {
  const dom = new JSDOM(readFrontend("overlay.html"), {
    url: "http://localhost/overlay.html",
    runScripts: "dangerously",
    beforeParse(win) {
      for (const [key, value] of Object.entries(stored)) win.localStorage.setItem(key, value);
    },
  });
  const result = {
    theme: dom.window.document.documentElement.getAttribute("data-theme"),
    accent: dom.window.document.documentElement.getAttribute("data-theme-accent"),
    bodyTheme: dom.window.document.body.getAttribute("data-theme"),
    bodyAccent: dom.window.document.body.getAttribute("data-theme-accent"),
  };
  dom.window.close();
  return result;
};

describe("覆盖层首屏主题（2026-11-29 浅色下文字变白那次的根因）", () => {
  it("两个属性都设在 <html> 上，并且跟随管理器选过的底色/强调色", () => {
    expect(paintOverlay({ "mc-theme": "dark", "mc-theme-accent": "amber" })).toEqual({
      theme: "dark",
      accent: "amber",
      bodyTheme: null,
      bodyAccent: null,
    });
  });

  it("没存过主题时给 light + blue（不能留空属性，否则变量全落空）", () => {
    expect(paintOverlay({})).toMatchObject({ theme: "light", accent: "blue" });
  });

  it("body 上不许再钉一份 data-theme —— 就近定义会压过 <html> 的浅色变量", () => {
    const painted = paintOverlay({ "mc-theme": "light", "mc-theme-accent": "cyan" });
    expect(painted.theme).toBe("light");
    expect(painted.bodyTheme).toBeNull();
    expect(painted.bodyAccent).toBeNull();
  });
});

describe("入口的样式加载顺序", () => {
  it("先 tokens 后 base：base 的 body 底色要压得住 tokens 的页面底色", async () => {
    document.body.innerHTML = '<div id="app"></div>';
    localStorage.setItem("mc-theme", "dark");

    await import("../src/overlay/main.js");

    expect(loadOrder).toEqual(["tokens", "base"]);
    // 入口真的把面板挂上了（不是只 import 了一下样式）
    expect(document.getElementById("app").innerHTML).toContain("ov-stub");
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(document.documentElement.getAttribute("data-theme-accent")).toBe("blue");
  });
});

describe("面板的页面底色（不透明的一块，透明度交给窗口层）", () => {
  const head = document.head;
  let style = null;
  const hexToRgb = (hex) => {
    const m = /^#?([0-9a-f]{6})$/i.exec(String(hex).trim());
    if (!m) return null;
    const n = m[1];
    const rgb = [0, 2, 4].map((i) => parseInt(n.slice(i, i + 2), 16));
    return "rgb(" + rgb.join(", ") + ")";
  };
  const bodyBg = () => window.getComputedStyle(document.body).backgroundColor;
  const brightness = (rgb) => {
    const parts = String(rgb).match(/\d+/g) || [];
    const [r, g, b] = parts.map(Number);
    return (r + g + b) / 3;
  };

  beforeEach(() => {
    document.body.innerHTML = "";
    if (style) style.remove();
    style = document.createElement("style");
    // 与入口相同的顺序：tokens 在前、base 在后
    style.textContent = readFrontend("src/styles/tokens.css") + "\n" + readFrontend("src/overlay/base.css");
    head.appendChild(style);
  });
  afterAll(() => { if (style) style.remove(); });

  it("深色下是一块不透明的面板色，而不是 tokens 的页面底色", () => {
    document.documentElement.setAttribute("data-theme", "dark");
    const pageBg = hexToRgb(
      window.getComputedStyle(document.documentElement).getPropertyValue("--bg"),
    );
    expect(pageBg).toBeTruthy();

    const bg = bodyBg();
    expect(bg).not.toBe(pageBg);                 // base.css 赢过 tokens 的 body 底色
    expect(bg.startsWith("rgb(")).toBe(true);    // 不透明（透明像素只会露出窗体浅灰）
    expect(brightness(bg)).toBeLessThan(64);
  });

  it("浅色下换成浅面板色（同一套规则跟主题走，不会深色面板配白字）", () => {
    document.documentElement.setAttribute("data-theme", "light");
    const pageBg = hexToRgb(
      window.getComputedStyle(document.documentElement).getPropertyValue("--bg"),
    );

    const bg = bodyBg();
    expect(bg).not.toBe(pageBg);
    expect(bg.startsWith("rgb(")).toBe(true);
    expect(brightness(bg)).toBeGreaterThan(200);
  });
});
