// SPDX-License-Identifier: AGPL-3.0-only
// 商城「从详情返回要回到进去时的位置」的**行为**断言。
//
// 取代 tests/store/test_store_scroll_restore.py 里读 StorePage.vue 源码的四条断言
// （"页面里必须有 let listScrollY = 0"、"必须有 restoreListScroll"、"进详情必须
//  window.scrollTo(0, 0)"、"closeDetail 里必须调 restoreListScroll()"）。
//
// 这里真挂载 StorePage.vue，自己维护一个可读写的 window.scrollY：
// 进详情 → 看 scrollY 是否归零；返回 → 看 scrollY 是否回到进入前的值。
// 断言的是**用户看到的滚动位置**，不涉及任何函数名或文案。
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const bridge = vi.hoisted(() => ({ calls: [], handler: null }));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    bridge.calls.push([method, ...args]);
    return bridge.handler ? bridge.handler(method, args) : {};
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/dialog.js", () => ({
  showToast: vi.fn(), showAlert: vi.fn(async () => true),
  showModalDialog: vi.fn(async () => true), showConfirm: vi.fn(async () => true),
  showProgressToast: vi.fn(), hideProgressToast: vi.fn(),
}));

import StorePage from "../src/pages/StorePage.vue";
import { store } from "../src/store.js";

const IMG = "https://images.gamebanana.com/img/ss/mods";

class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) { this.callback = callback; this.observed = []; FakeIntersectionObserver.instances.push(this); }
  observe(node) { this.observed.push(node); }
  unobserve(node) { this.observed = this.observed.filter((row) => row !== node); }
  disconnect() { this.observed = []; }
}

let scrollY = 0;

const listItem = (id) => ({
  id, name: "Mod" + id, thumb: IMG + "/" + id + ".jpg", has_files: true,
  likes: 1, views: 2,
});

const installBridge = () => {
  bridge.handler = (method) => {
    if (method === "mod_store_list") {
      return { ok: true, items: [listItem(1), listItem(2)], total: 2, has_more: false };
    }
    if (method === "mod_store_detail") {
      return { ok: true, item: { name: "Mod1", has_files: true, images: [{ thumb: IMG + "/1.jpg", preview: IMG + "/1p.jpg" }] } };
    }
    return { ok: true };
  };
};

// 点卡片进详情（卡片缩略图那块就是详情入口）
const openDetail = async (wrapper) => {
  await wrapper.find(".card [data-thumb]").trigger("click");
  await flushPromises();
  await flushPromises();
};

// 「返回商城」是详情头部的第一个按钮
const closeDetail = async (wrapper) => {
  const back = wrapper.findAll("button").find((btn) => btn.text().includes("返回"));
  expect(back).toBeTruthy();
  await back.trigger("click");
  await flushPromises();
  await vi.advanceTimersByTimeAsync(80);      // 恢复要重试几帧（列表卡片是 nextTick 后才渲染的）
  await flushPromises();
};

beforeEach(() => {
  window.IntersectionObserver = FakeIntersectionObserver;
  globalThis.IntersectionObserver = FakeIntersectionObserver;
  scrollY = 0;
  Object.defineProperty(window, "scrollY", { configurable: true, get: () => scrollY });
  window.scrollTo = vi.fn((x, y) => { scrollY = y; });
  // 让哨兵待在视口外，避免首屏自动补页干扰滚动位置
  HTMLElement.prototype.getBoundingClientRect = () => ({
    top: 4000, bottom: 4044, left: 0, right: 100, width: 100, height: 44, x: 0, y: 4000,
  });
  FakeIntersectionObserver.instances = [];
  bridge.calls = [];
  bridge.handler = null;
  store.state = { config: {} };
  store.config = {};
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
  document.body.innerHTML = "";
});

describe("商城：进详情回到顶部，返回回到进入前的位置", () => {
  // 原用例：test_store_remembers_and_restores_the_list_scroll
  it("滑到列表中部点进详情 ⇒ 详情从顶部看起", async () => {
    installBridge();
    const wrapper = mount(StorePage, { attachTo: document.body });
    await flushPromises();

    scrollY = 520;                              // 用户已经滑到列表中间
    await openDetail(wrapper);

    expect(scrollY).toBe(0);                    // 详情不该从中间开始看
    expect(wrapper.findAll("[data-thumb]").length).toBeGreaterThan(0);   // 确实进了详情
    wrapper.unmount();
  });

  it("从详情返回 ⇒ 列表回到刚才的位置（不是弹回顶部）", async () => {
    installBridge();
    const wrapper = mount(StorePage, { attachTo: document.body });
    await flushPromises();

    scrollY = 520;
    await openDetail(wrapper);
    expect(scrollY).toBe(0);

    await closeDetail(wrapper);

    expect(scrollY).toBe(520);                  // 回到进入前那里
    wrapper.unmount();
  });

  it("从顶部（scrollY=0）点进详情再回来，不会莫名其妙被滚一下", async () => {
    installBridge();
    const wrapper = mount(StorePage, { attachTo: document.body });
    await flushPromises();

    scrollY = 0;
    await openDetail(wrapper);
    await closeDetail(wrapper);

    expect(scrollY).toBe(0);
    expect(window.scrollTo).toHaveBeenCalled();
    wrapper.unmount();
  });
});
