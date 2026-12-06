// SPDX-License-Identifier: AGPL-3.0-only
// 商城详情页图片档位的**行为**断言。
//
// 取代 tests/store/test_store_detail_images.py 里的两条源码文本断言
// （原断言是"StorePage.vue 里有没有 detailImgSrc(img)"、"有没有
//  return imageSrc(img.preview) || imageSrc(img.thumb);" 这类"源码里得有这行字"）。
// 这里真挂载 StorePage.vue（挂进 document，懒加载的 observer 才看得到节点）：
// 给桥喂详情数据 → 看渲染出来的 <img src> 到底是哪一档。
//
// 三条后端断言（modstore.detail 的 has_files / preview 档位）留在原 pytest 文件里，
// 它们断言的是返回值，不读源码。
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

class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) { this.callback = callback; this.observed = []; FakeIntersectionObserver.instances.push(this); }
  observe(node) { this.observed.push(node); }
  unobserve(node) { this.observed = this.observed.filter((row) => row !== node); }
  disconnect() { this.observed = []; }
}

const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);
const preparedUrls = () => callsOf("mod_store_prepare_images").flatMap((row) => row[1] || []);
const fileName = (url) => String(url).split("/").pop();

const mountPage = () => mount(StorePage, { attachTo: document.body });

// 列表页那张卡
const listItem = () => ({
  id: 7, name: "DemoMod", thumb: IMG + "/t.jpg", thumb_big: IMG + "/tb.jpg",
  has_files: true, likes: 1, views: 2,
});

// 桥：列表给一张卡，详情给指定图片；prepare_images 按 allow(url) 决定"哪些图已经到本地"。
function installBridge({ images, allow = () => true }) {
  bridge.handler = (method, args) => {
    if (method === "mod_store_list") return { ok: true, items: [listItem()], total: 1, has_more: false };
    if (method === "mod_store_detail") {
      return { ok: true, item: { name: "DemoMod", has_files: true, images } };
    }
    if (method === "mod_store_prepare_images") {
      const files = {};
      for (const url of args[0] || []) if (allow(url)) files[url] = fileName(url);
      return { ok: true, base: BASE, files, pending: [] };
    }
    return { ok: true };
  };
}

// 让假 observer 把它们盯着的 [data-thumb] 节点都当成"进了视口"⇒ 触发懒加载请求
async function scrollEverythingIntoView() {
  for (const instance of FakeIntersectionObserver.instances) {
    for (const node of [...instance.observed]) {
      if (!node.getAttribute || !node.getAttribute("data-thumb")) continue;
      instance.callback([{ isIntersecting: true, target: node }]);
    }
  }
  await vi.advanceTimersByTimeAsync(80);   // queueImage 攒 50ms 再发
  await flushPromises();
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

describe("详情那一排图片的档位（不许用会被放大的 100px 档）", () => {
  // 原用例：test_detail_row_uses_preview_tier / test_detail_prefetch_uses_preview
  it("同一张图 preview 与 thumb 都在缓存时，详情画的是 preview（不是会糊的 thumb）", async () => {
    installBridge({
      images: [{ thumb: IMG + "/t.jpg", preview: IMG + "/dp.jpg", full: IMG + "/df.jpg" }],
    });
    const wrapper = mountPage();
    await flushPromises();
    await scrollEverythingIntoView();      // 列表卡片把 thumb 先下进缓存
    expect(preparedUrls()).toContain(IMG + "/t.jpg");

    await openDetailOf(wrapper);

    const img = wrapper.find("img");
    expect(img.exists()).toBe(true);
    expect(img.attributes("src")).toBe(BASE + "/dp.jpg");
    expect(img.attributes("src")).not.toBe(BASE + "/t.jpg");
    // 详情那排图自己也带 data-thumb（preview 优先），才会被懒加载通道盯上
    expect(wrapper.find("[data-thumb]").attributes("data-thumb")).toBe(IMG + "/dp.jpg");
    wrapper.unmount();
  });

  it("打开详情时预取的就是 preview 档（大图另有一份，别把预取浪费在缩略图上）", async () => {
    installBridge({
      images: [
        { thumb: IMG + "/t.jpg", preview: IMG + "/dp.jpg", full: IMG + "/df.jpg" },
        { thumb: IMG + "/t2.jpg", preview: IMG + "/dp2.jpg", big: IMG + "/db2.jpg" },
      ],
    });
    const wrapper = mountPage();
    await flushPromises();

    await openDetailOf(wrapper);

    const urls = preparedUrls();
    expect(urls).toContain(IMG + "/dp.jpg");
    expect(urls).toContain(IMG + "/dp2.jpg");
    wrapper.unmount();
  });

  it("preview 还没到位、thumb 又在本地 ⇒ 先用 thumb 顶着（格子不空着、不渲染占位块）", async () => {
    installBridge({
      images: [{ thumb: IMG + "/t.jpg", preview: IMG + "/dp.jpg" }],
      allow: (url) => url.endsWith("/t.jpg"),
    });
    const wrapper = mountPage();
    await flushPromises();
    await scrollEverythingIntoView();

    await openDetailOf(wrapper);

    const img = wrapper.find("[data-thumb] img");
    expect(img.exists()).toBe(true);
    expect(img.attributes("src")).toBe(BASE + "/t.jpg");
    // 有图就不该再渲染占位块（占位是 <img> 的 v-else 分支）
    expect(wrapper.find("[data-thumb] > div").exists()).toBe(false);
    wrapper.unmount();
  });

  it("点预览图打开的是大图档（preview 只做兜底），并先把大图要下来", async () => {
    installBridge({
      images: [{ thumb: IMG + "/t.jpg", preview: IMG + "/dp.jpg", full: IMG + "/df.jpg" }],
    });
    const wrapper = mountPage();
    await flushPromises();
    await openDetailOf(wrapper);

    await wrapper.findAll("[data-thumb]").at(-1).trigger("click");   // 点开灯箱
    await flushPromises();

    expect(preparedUrls()).toContain(IMG + "/df.jpg");
    const lightboxImg = wrapper.findAll("img").at(-1);
    expect(lightboxImg.attributes("src")).toBe(BASE + "/df.jpg");
    wrapper.unmount();
  });
});
