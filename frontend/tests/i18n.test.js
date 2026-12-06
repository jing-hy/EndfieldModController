// SPDX-License-Identifier: AGPL-3.0-only
// 界面语言（zh / en）的**行为**断言：直接调 i18n 模块，看返回值与副作用。
//
// 取代 tests/frontend/test_language_switch.py 里的源码文本断言
// （原断言是"App.vue 里有没有 {{ t(tab.name) }}"这种"源码里得有这行字"）。
import { describe, expect, it, vi } from "vitest";

const calls = vi.hoisted(() => []);

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    calls.push([method, ...args]);
    return {};
  }),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));

import { applyLang, currentLang, i18n, setLang, t } from "../src/lib/i18n.js";
import enCore from "../src/lib/i18n/en/core.js";

describe("i18n 行为", () => {
  it("默认中文：t() 原样返回中文 key", () => {
    applyLang("zh");
    expect(currentLang()).toBe("zh");
    expect(t("通用")).toBe("通用");
    expect(t("设置")).toBe("设置");
  });

  it("切到英文后返回词典里的译文（对译文措辞不敏感）", () => {
    applyLang("en");
    // 断言"确实走了词典"，而不是把某句译文写死 —— 改译文不该让用例变红。
    for (const key of ["通用", "设置"]) {
      expect(t(key)).not.toBe(key);
      expect(t(key)).toBe(enCore[key]);
    }
  });

  it("词典里没有的词回退中文（不许显示空/undefined）", () => {
    applyLang("en");
    expect(t("这个词肯定没有翻译")).toBe("这个词肯定没有翻译");
    expect(t("")).toBe("");
    expect(t(null)).toBe("");
  });

  it("无法识别的语言值按中文处理（后端可能传空串/大写）", () => {
    applyLang("");
    expect(i18n.lang).toBe("zh");
    applyLang("EN");
    expect(i18n.lang).toBe("en");
  });

  it("切语言要落盘到 config.json，并同步 <html lang>", async () => {
    calls.length = 0;
    await setLang("en");
    expect(calls).toEqual([["save_config", { language: "en" }]]);
    expect(document.documentElement.getAttribute("lang")).toBe("en");
  });
});
