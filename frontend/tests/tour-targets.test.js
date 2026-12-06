// SPDX-License-Identifier: AGPL-3.0-only
// 新手引导的落点必须**真的存在** —— 这条现在靠"把引导真跑一遍"证明，不再读 App.vue 源码抠 TOUR_STEPS。
//
// 取代 tests/frontend/test_frontend_tour_targets.py（它用正则从 App.vue 文本里抠 steps、再扫 .vue 源码找 id="…"）。
//
// 为什么钉这条（0.9.5 事故）：第 2 步指向 #mod-download-box，而那一代前端根本没有这个 id
// ⇒ getElementById 返回 null ⇒ 聚光框宽高 0、卡片只能居中，用户看不出该点哪。
// 这里把 App.vue 整个挂起来（页面组件都是**真的**，不 stub），打开引导后一步步点「下一步」，
// 断言每一步：① 高亮目标真的渲染在 DOM 里，且落在它该在的那个组件里；② 引导的卡片是
// "贴到目标旁边"的量测结果（没有目标时它退回居中，style 变成 transform: translate(-50%, 0)）。
// 只断言结构与状态（元素归属、store 字段、量测结果），**不比对任何一句文案**。
import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async () => ({})),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", () => ({
  settings: {},
  loadSettings: vi.fn(async () => {}),
  saveSetting: vi.fn(),
  syncConfig: vi.fn(),
}));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));

import App from "../src/App.vue";
import OnboardingTour from "../src/components/OnboardingTour.vue";
import StorePage from "../src/pages/StorePage.vue";
import { store } from "../src/store.js";
import { applyLang } from "../src/lib/i18n.js";

// jsdom 没有布局、滚动 observer：补最小壳（否则 StorePage 一挂就抛 IntersectionObserver 未定义）。
class FakeObserver { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } }
globalThis.IntersectionObserver = globalThis.IntersectionObserver || FakeObserver;
globalThis.ResizeObserver = globalThis.ResizeObserver || FakeObserver;
Element.prototype.scrollTo = Element.prototype.scrollTo || function scrollTo() {};
Element.prototype.scrollIntoView = Element.prototype.scrollIntoView || function scrollIntoView() {};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

/** 等到条件成立（引导量落点是异步的：切页 → 等两帧 → 量矩形）。 */
async function waitFor(check, timeout = 3000) {
  const deadline = Date.now() + timeout;
  while (Date.now() < deadline) {
    if (check()) return true;
    await sleep(20);
  }
  return check();
}

let wrapper = null;
function mountApp() {
  wrapper = mount(App, { attachTo: document.body });
  return wrapper;
}

afterEach(() => {
  if (wrapper) { wrapper.unmount(); wrapper = null; }
  store.tab = "library";
  store.settingsOpen = false;
  store.settingsMode = "settings";
  document.body.innerHTML = "";
});

/** 引导当前显示"第几步"（引导还没渲染时是空串，别让 waitFor 抛）。 */
function progressText(w) {
  const el = w.find(".tour-progress");
  return el.exists() ? el.text() : "";
}

/** 引导卡片当前是"贴到目标旁"还是"没目标 → 居中"（% 与 px 两种写法不会混）。 */
function cardMeasuredTarget(w) {
  const el = w.find(".tour-card");
  if (!el.exists()) return false;
  return !(el.attributes("style") || "").includes("translate(-50%");
}

/** 引导当前在第几步（还没渲染时是 0）。 */
function currentIndex(w) {
  const match = progressText(w).match(/^(\d+)\s*\//);
  return match ? Number(match[1]) : 0;
}

/** 把引导推进到第 n 步（1 起），并等到卡片完成量测。 */
async function gotoStep(w, n) {
  w.vm.tourVisible = true;
  await nextTick();
  await waitFor(() => currentIndex(w) >= 1);
  while (currentIndex(w) < n) {
    const before = currentIndex(w);
    const next = w.findAll(".tour-actions button").find((b) => /下一步|开始使用/.test(b.text()));
    await next.trigger("click");
    await waitFor(() => currentIndex(w) > before);
  }
  // 量测是异步的（最多 ~450ms 的重试窗口），等到卡片真的贴上目标
  await waitFor(() => cardMeasuredTarget(w));
}

describe("新手引导四步的落点（真挂载 App，一步步走下去）", () => {
  it("每一步的高亮目标都真的渲染出来，卡片也是贴着它量出来的（不会退回居中）", async () => {
    applyLang("zh");
    const w = mountApp();
    const steps = w.vm.TOUR_STEPS;
    // 引导步骤必须还在（原 pytest 同款守卫：解析不到就别假装通过）
    expect(Array.isArray(steps)).toBe(true);
    expect(steps.length).toBe(4);

    for (let i = 0; i < steps.length; i += 1) {
      const step = steps[i];
      await gotoStep(w, i + 1);

      // ① 目标元素真的在页面上（0.9.5 那种"id 对不上"会在这里红）
      const el = document.getElementById(step.target);
      expect(el, "第 " + (i + 1) + " 步的落点 #" + step.target + " 没渲染出来").not.toBeNull();
      expect(el.textContent.trim().length).toBeGreaterThan(0);
      // ② 卡片是量到目标之后的位置（没有目标时 Watch 走的是居中分支）
      expect(cardMeasuredTarget(w), "第 " + (i + 1) + " 步没量到落点，聚光会退化成不可见").toBe(true);
      // ③ 这一步要先把界面切到目标所在的地方
      if (step.settingsSection) {
        expect(store.settingsOpen).toBe(true);
      } else {
        expect(store.tab).toBe(step.tab);
        expect(store.settingsOpen).toBe(false);
      }
    }
  });

  it("第二步落在商城页那张卡片上（切到了 store 页，落点属于 StorePage）", async () => {
    applyLang("zh");
    const w = mountApp();
    await gotoStep(w, 2);

    expect(currentIndex(w)).toBe(2);
    // 切页是引导自己做的（tab 是状态，不是文案）
    expect(store.tab).toBe("store");
    const target = document.getElementById("store-browse-box");
    expect(target).not.toBeNull();
    // 落点确实渲染在 StorePage 里（不是别处的同名元素）
    const storePage = w.findComponent(StorePage);
    expect(storePage.exists()).toBe(true);
    expect(storePage.element.contains(target)).toBe(true);
    expect(cardMeasuredTarget(w)).toBe(true);
  });

  it("第四步先打开设置浮窗并切到「维护」，落点在浮窗内的还原按钮上（设置已经不是页面了）", async () => {
    applyLang("zh");
    const w = mountApp();
    await gotoStep(w, 4);

    expect(currentIndex(w)).toBe(4);
    // 设置浮窗真的开了，并且停在这一步要的分类（状态断言，对应原用例的 settingsSection: maintenance）
    expect(store.settingsOpen).toBe(true);
    expect(store.settingsSection).toBe("maintenance");
    // 落点在浮窗内部（浮窗没开/落在残留页面上都会红）
    const target = document.querySelector(".settings-overlay #game-restore-btn");
    expect(target).not.toBeNull();
    expect(cardMeasuredTarget(w)).toBe(true);
  });

  it("自检：落点不存在时聚光确实退化成居中 —— 上面那条断言抓得到", async () => {
    // 复刻 0.9.5 的形态：target 指向页面上没有的 id
    const w = mount(OnboardingTour, {
      props: { modelValue: true, steps: [{ target: "mod-download-box-does-not-exist", title: "缺落点", body: "正文" }] },
      attachTo: document.body,
    });
    await waitFor(() => w.find(".tour-card").exists());
    // 引导最多重试 ~450ms 才放弃；等它把"无目标"的结果落下来
    await sleep(800);
    await nextTick();
    expect(document.getElementById("mod-download-box-does-not-exist")).toBeNull();
    expect(cardMeasuredTarget(w)).toBe(false);
    expect(w.find(".tour-card").attributes("style")).toContain("50%");
    w.unmount();
  });
});