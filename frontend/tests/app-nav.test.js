// SPDX-License-Identifier: AGPL-3.0-only
// 侧栏导航 + i18n 的**行为**断言：真挂载 App.vue，看渲染出来的状态。
//
// 取代原来的源码文本断言（"App.vue 里必须有 {{ t(tab.name) }}"、'{{ t("设置") }}'、
// "不许出现 v-for=\"t in tabs\""）。这里**不写死任何一句文案**：
//   中文下：6 个页签都存在且都有中文名；
//   切英文后：同一批页签不再残留中文 —— 这恰好证明文案走的是 t()（别名遮蔽 t() 时会失败）。
// 改措辞、改译文都不该让它们变红；只有"没走 i18n"或页签数量变了才会红。
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async () => ({})),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", () => ({ loadSettings: vi.fn(async () => ({})), saveSettings: vi.fn() }));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));
vi.mock("../src/lib/dialog.js", () => ({ showModalDialog: vi.fn(), showToast: vi.fn() }));

import App from "../src/App.vue";
import { applyLang } from "../src/lib/i18n.js";

// 页面与浮层先 stub 掉：这里只测侧栏导航，子组件的依赖不该拖进来。
const STUBS = {
  UpdateBadge: true, DialogHost: true, OnboardingTour: true, CharacterPickerDialog: true,
  ToastHost: true, SettingsDialog: true, ModLibraryPage: true, AssistPage: true, StorePage: true,
  DownloadsPage: true, DepsPage: true, LaunchPage: true, UiPreviewPage: true,
};

const mountApp = () => mount(App, { global: { stubs: STUBS } });
const CJK = /[\u4e00-\u9fa5]/;

describe("侧栏导航的 i18n 行为", () => {
  it("中文下 6 个页签都在，且都渲染出中文名", () => {
    applyLang("zh");
    const wrapper = mountApp();
    const tabs = wrapper.findAll('[data-mc-id^="tab:"]');
    expect(tabs).toHaveLength(6);
    for (const tab of tabs) {
      expect(tab.text().trim()).not.toBe("");
      expect(tab.text()).toMatch(CJK);
    }
    wrapper.unmount();
  });

  it("切英文后同一批页签不再残留中文（文案确实走了 t()）", async () => {
    applyLang("en");
    const wrapper = mountApp();
    await wrapper.vm.$nextTick();
    const tabs = wrapper.findAll('[data-mc-id^="tab:"]');
    expect(tabs).toHaveLength(6);
    for (const tab of tabs) {
      expect(tab.text().trim()).not.toBe("");
      expect(tab.text()).not.toMatch(CJK);
    }
    wrapper.unmount();
  });
});
