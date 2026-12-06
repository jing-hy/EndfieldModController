// SPDX-License-Identifier: AGPL-3.0-only
// 商城详情页「慢图」的**行为**断言：轮询按进展判、不许 36 秒一刀切、放弃时要给重试入口。
//
// 取代 tests/store/test_store_detail_image_slow_load.py 里的四条源码文本断言
// （原断言是"StorePage.vue 里有没有 PENDING_STALL_MS / rounds > 60 / imagesStalled"
//  这类"源码里得有这行字"）。这里真挂载 StorePage.vue + 假时钟，
// 让后端一直"图还没下好"，看前端会不会继续问、什么时候认输、认输后能不能重试。
//
// 后端那条「全局并发闸门」断言（IMAGE_CONCURRENCY / _IMAGE_SLOTS）留在原 pytest 文件里。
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
}));

import StorePage from "../src/pages/StorePage.vue";
import { store } from "../src/store.js";

const BASE = "http://127.0.0.1:9";
const IMG = "https://images.gamebanana.com/img/ss/mods";
const DP1 = IMG + "/dp1.jpg";
const DP2 = IMG + "/dp2.jpg";
const DP3 = IMG + "/dp3.jpg";
const POLL_MS = 600;              // 页面自己的轮询节奏

class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) { this.callback = callback; this.observed = []; FakeIntersectionObserver.instances.push(this); }
  observe(node) { this.observed.push(node); }
  unobserve(node) { this.observed = this.observed.filter((row) => row !== node); }
  disconnect() { this.observed = []; }
}

const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);
const prepareCalls = () => callsOf("mod_store_prepare_images");
const preparedUrls = () => prepareCalls().flatMap((row) => row[1] || []);
const lastPreparedUrls = () => prepareCalls().at(-1)?.[1] || [];
const fileName = (url) => String(url).split("/").pop();

const mountPage = () => mount(StorePage, { attachTo: document.body });

// 后端：三张详情预览图都"还在后台下"。arrived 里出现的才算到了本地。
function installSlowBridge(arrived, images = [DP1, DP2, DP3]) {
  bridge.handler = (method, args) => {
    if (method === "mod_store_list") {
      return {
        ok: true, total: 1, has_more: false,
        items: [{ id: 7, name: "DemoMod", thumb: IMG + "/t.jpg", thumb_big: IMG + "/tb.jpg", has_files: true }],
      };
    }
    if (method === "mod_store_detail") {
      return { ok: true, item: { name: "DemoMod", has_files: true, images: images.map((url) => ({ thumb: url, preview: url })) } };
    }
    if (method === "mod_store_prepare_images") {
      const urls = (args[0] || []).filter(Boolean);
      const files = {};
      for (const url of urls) if (arrived[url]) files[url] = fileName(url);
      return { ok: true, base: BASE, files, pending: urls.filter((url) => !files[url]) };
    }
    return { ok: true };
  };
}

async function openDetailOf(wrapper) {
  await wrapper.find("[data-thumb]").trigger("click");
  await flushPromises();
  await flushPromises();
}

beforeEach(() => {
  window.IntersectionObserver = FakeIntersectionObserver;
  globalThis.IntersectionObserver = FakeIntersectionObserver;
  window.scrollTo = vi.fn();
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

describe("详情页慢图：轮询按进展判，不是按固定轮数一刀切", () => {
  // 原用例：test_pending_poll_gives_up_by_progress_not_by_a_fixed_round_count
  it("图一直没下来时也一直在问（过了旧的 36 秒一刀切仍在问，界面停在加载中而不是假装完成）", async () => {
    const arrived = {};
    installSlowBridge(arrived);
    const wrapper = mountPage();
    await flushPromises();
    await openDetailOf(wrapper);

    await vi.advanceTimersByTimeAsync(POLL_MS * 3);
    const early = prepareCalls().length;
    expect(early).toBeGreaterThanOrEqual(3);

    await vi.advanceTimersByTimeAsync(70000);   // 早就过了以前「60 轮 ≈ 36 秒」
    const later = prepareCalls().length;
    expect(later).toBeGreaterThan(early + 50);              // 还在继续向后端要图
    expect(wrapper.findAll("[data-thumb] img")).toHaveLength(0);   // 图确实没到
    expect(wrapper.findAll("[data-thumb] > div")).toHaveLength(3);  // 三格都还是占位（没谎报完成）
    wrapper.unmount();
  });

  it("有进展就接着问：一张到位后立刻显示，剩下的继续要（不重复要已经到位的）", async () => {
    const arrived = {};
    installSlowBridge(arrived);
    const wrapper = mountPage();
    await flushPromises();
    await openDetailOf(wrapper);
    await vi.advanceTimersByTimeAsync(POLL_MS * 2);

    arrived[DP1] = true;                        // 第一张终于下完
    await vi.advanceTimersByTimeAsync(POLL_MS * 2);

    const shown = wrapper.findAll("[data-thumb] img");
    expect(shown.length).toBe(1);
    expect(shown[0].attributes("src")).toBe(BASE + "/dp1.jpg");

    const lastUrls = lastPreparedUrls();
    expect(lastUrls).not.toContain(DP1);        // 已经到位的图不再重复请求
    expect(lastUrls).toContain(DP2);            // 没到位的继续问
    expect(lastUrls).toContain(DP3);
    wrapper.unmount();
  });
});

describe("详情页慢图：认输时要有实话和重试入口", () => {
  // 原用例：test_detail_images_have_a_visible_failure_exit_with_retry
  async function stall(wrapper) {
    await flushPromises();
    await openDetailOf(wrapper);
    await vi.advanceTimersByTimeAsync(125000);   // 连续 2 分钟一点进展都没有
    await flushPromises();
  }

  it("连续 2 分钟没进展才认输，占位里换成可点的重试入口（不是永远转圈）", async () => {
    installSlowBridge({});
    const wrapper = mountPage();
    await flushPromises();
    await openDetailOf(wrapper);

    // 还在正常等待期：占位只是占位，里面不该有重试入口
    await vi.advanceTimersByTimeAsync(POLL_MS * 3);
    expect(wrapper.findAll("[data-thumb] > div")).toHaveLength(3);
    expect(wrapper.findAll("[data-thumb] a")).toHaveLength(0);

    await vi.advanceTimersByTimeAsync(125000);   // 连续 2 分钟一点进展都没有
    await flushPromises();

    // 认输：每一格占位里都换成可点的重试入口（不是永远转圈）
    expect(wrapper.findAll("[data-thumb] a")).toHaveLength(3);
    expect(wrapper.find("[data-thumb] a").attributes("class")).toContain("cursor-pointer");
    wrapper.unmount();
  });

  // 原用例：test_pending_poll_survives_slow_images_and_keeps_asking（放弃时不许把待问清单清空）
  it("点重试入口：把还没到位的图再问一次（放弃时清单没被丢掉），占位回到等待状态", async () => {
    installSlowBridge({});
    const wrapper = mountPage();
    await stall(wrapper);
    const before = prepareCalls().length;

    await wrapper.find("[data-thumb] a").trigger("click");
    await flushPromises();

    expect(prepareCalls().length).toBeGreaterThan(before);
    const retried = lastPreparedUrls();
    expect(retried).toEqual(expect.arrayContaining([DP1, DP2, DP3]));
    // 状态回到"等待中"：重试入口收起，占位重新只是占位
    expect(wrapper.findAll("[data-thumb] a")).toHaveLength(0);
    expect(wrapper.findAll("[data-thumb] > div")).toHaveLength(3);
    wrapper.unmount();
  });
});

describe("详情那排图也走同一条懒加载通道", () => {
  // 原用例：test_detail_thumbnails_join_the_lazy_loading_channel
  it("详情图带 data-thumb 并被 observer 盯上：进视口就真的去要那张图", async () => {
    const arrived = {};
    installSlowBridge(arrived);
    const wrapper = mountPage();
    await flushPromises();
    await openDetailOf(wrapper);

    const observedThumbs = FakeIntersectionObserver.instances
      .flatMap((instance) => instance.observed.map((node) => node.getAttribute && node.getAttribute("data-thumb")))
      .filter(Boolean);
    expect(observedThumbs).toEqual(expect.arrayContaining([DP1, DP2, DP3]));

    const before = preparedUrls().filter((url) => url === DP2).length;
    for (const instance of FakeIntersectionObserver.instances) {
      for (const node of [...instance.observed]) {
        if (node.getAttribute("data-thumb") === DP2) {
          instance.callback([{ isIntersecting: true, target: node }]);
        }
      }
    }
    await vi.advanceTimersByTimeAsync(80);       // 攒批 50ms 后发出
    await flushPromises();

    const after = preparedUrls().filter((url) => url === DP2).length;
    expect(after).toBeGreaterThan(before);
    wrapper.unmount();
  });
});
