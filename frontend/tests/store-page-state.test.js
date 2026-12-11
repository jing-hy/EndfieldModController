// SPDX-License-Identifier: AGPL-3.0-only
// 「切标签不销毁页面」与商城页几条状态记忆的**行为**断言。
//
// 取代 tests/frontend/test_frontend_store_keepalive.py 里的源码文本断言。
// 断言口径（2026-12-06 定的新判据）：只断言 **状态 / 后端调用 / 状态迁移 / 条件渲染结果**，
// 不断言界面文案 —— 改个措辞不该变红。所以：
//   * 页面视图用 DOM 结构区分（列表卡片有 data-thumb-tiny，详情那排图没有）；
//   * R18 三档用模板顺序（显示 / 模糊 / 隐藏）定位，再断言哪一个处在选中态（btn-primary）；
//   * 下载页「已下载」卡片用「有 badge-success 的 section」定位，进行中列表用「有进度条」定位；
//   * 其余断言只落在 bridge.call 的方法与参数、以及组件挂载/卸载次数上。
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h, KeepAlive, nextTick } from "vue";

// 桥：记录每一次调用，用例自己决定怎么应答。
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
vi.mock("../src/lib/settings.js", () => ({ loadSettings: vi.fn(async () => ({})), saveSettings: vi.fn() }));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));
vi.mock("../src/lib/dialog.js", () => ({
  showToast: vi.fn(), showAlert: vi.fn(async () => true),
  showModalDialog: vi.fn(async () => true), showConfirm: vi.fn(async () => true),
}));

import App from "../src/App.vue";
import StorePage from "../src/pages/StorePage.vue";
import DownloadsPage from "../src/pages/DownloadsPage.vue";
import ProgressBar from "../src/components/downloads/ProgressBar.vue";
import { store } from "../src/store.js";

// jsdom 没有 IntersectionObserver（页面的懒加载/哨兵都靠它）——给一个可手工触发的假实现。
class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) {
    this.callback = callback;
    this.observed = [];
    FakeIntersectionObserver.instances.push(this);
  }
  observe(node) { this.observed.push(node); }
  unobserve() {}
  disconnect() { this.observed = []; }
}

const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);

function listItem(extra = {}) {
  return {
    id: 7, name: "DemoMod", author: "someone", thumb: "https://img/t1.jpg",
    thumb_big: "https://img/t1b.jpg", thumb_tiny: "", has_files: true, likes: 3, views: 5,
    ...extra,
  };
}

// 列表视图 / 详情视图的结构判据：列表卡片带 data-thumb-tiny，详情那排图不带。
const onListView = (wrapper) => wrapper.find("[data-thumb-tiny]").exists();
const detailThumbs = (wrapper) => wrapper.findAll("[data-thumb]");

beforeEach(() => {
  window.IntersectionObserver = FakeIntersectionObserver;
  globalThis.IntersectionObserver = FakeIntersectionObserver;
  window.scrollTo = vi.fn();
  FakeIntersectionObserver.instances = [];
  bridge.calls = [];
  bridge.handler = null;
  store.state = { config: {} };
  store.config = {};
  store.tab = "library";
  store.activeDownloads = 0;
});

describe("切标签不销毁页面（KeepAlive）", () => {
  // 原用例：test_tab_switch_keeps_the_page_alive / test_store_page_detail_survives_tab_switch
  const mountEvents = { storeMounted: 0, storeUnmounted: 0, downloadsMounted: 0 };

  function countingStub(name, key) {
    return defineComponent({
      name,
      setup() {
        return () => h("div", { "data-stub": name }, name);
      },
      mounted() { mountEvents[key + "Mounted"] += 1; },
      beforeUnmount() { mountEvents[key + "Unmounted"] += 1; },
    });
  }

  function appStubs() {
    return {
      UpdateBadge: true, DialogHost: true, OnboardingTour: true, CharacterPickerDialog: true,
      ToastHost: true, SettingsDialog: true,
      ModLibraryPage: true, AssistPage: true, DownloadsPage: true, DepsPage: true,
      LaunchPage: true, UiPreviewPage: true,
      StorePage: countingStub("StorePage", "store"),
    };
  }

  it("切到别的标签再回到商城：商城组件只挂载一次（被缓存而不是销毁重建）", async () => {
    mountEvents.storeMounted = 0;
    mountEvents.storeUnmounted = 0;
    const wrapper = mount(App, { global: { stubs: appStubs() } });
    await flushPromises();

    store.tab = "store";                       // 进入商城
    await nextTick();
    await flushPromises();
    expect(mountEvents.storeMounted).toBe(1);

    store.tab = "downloads";                   // 切到下载页
    await nextTick();
    await flushPromises();
    expect(mountEvents.storeUnmounted).toBe(0);   // 没有销毁 ⇒ 被 KeepAlive 缓存

    store.tab = "store";                       // 再切回来
    await nextTick();
    await flushPromises();
    expect(mountEvents.storeMounted).toBe(1);     // 仍然只有最初那一次挂载
    expect(mountEvents.storeUnmounted).toBe(0);

    wrapper.unmount();
  });

  it("页签 id 不认识时走兜底提示（不是白屏），切回有效页签照常渲染", async () => {
    mountEvents.storeMounted = 0;
    mountEvents.storeUnmounted = 0;
    const wrapper = mount(App, { global: { stubs: appStubs() } });
    await flushPromises();

    store.tab = "store";
    await nextTick();
    await flushPromises();
    expect(wrapper.find('[data-stub="StorePage"]').exists()).toBe(true);
    expect(wrapper.find(".page-inner > .card").exists()).toBe(false);

    store.tab = "not-a-real-page";
    await nextTick();
    await flushPromises();
    // 条件渲染结果：没有页面组件，只有一张提示卡（页面不白屏）
    expect(wrapper.find("[data-stub]").exists()).toBe(false);
    expect(wrapper.find(".page-inner > .card").exists()).toBe(true);

    store.tab = "store";
    await nextTick();
    await flushPromises();
    expect(wrapper.find('[data-stub="StorePage"]').exists()).toBe(true);
    expect(wrapper.find(".page-inner > .card").exists()).toBe(false);
    wrapper.unmount();
  });

  it("商城详情不因切走而丢：切走切回后仍停在详情，且不重新拉列表", async () => {
    bridge.handler = (method) => {
      if (method === "mod_store_list") {
        return { ok: true, items: [listItem()], total: 1, has_more: false };
      }
      if (method === "mod_store_prepare_images") {
        return { ok: true, base: "http://127.0.0.1:9", files: {}, pending: [] };
      }
      if (method === "mod_store_detail") {
        return { ok: true, item: { name: "DemoMod", images: [{ thumb: "https://img/d1t.jpg", preview: "https://img/d1p.jpg" }] } };
      }
      return { ok: true };
    };

    // 与 App.vue 同一形态：<KeepAlive><component :is="当前页" /></KeepAlive>
    const Blank = defineComponent({ name: "Blank", setup: () => () => h("div", "blank") });
    const Host = defineComponent({
      name: "Host",
      props: { show: { type: Boolean, default: true } },
      setup(props) {
        return () => h(KeepAlive, null, { default: () => (props.show ? h(StorePage) : h(Blank)) });
      },
    });

    const wrapper = mount(Host, { props: { show: true } });
    await flushPromises();
    expect(onListView(wrapper)).toBe(true);

    const card = wrapper.find("[data-thumb]");
    await card.trigger("click");
    await flushPromises();
    expect(onListView(wrapper)).toBe(false);       // 已经进详情（列表的卡片不在）
    expect(detailThumbs(wrapper)).toHaveLength(1); // 详情那排图

    const listCallsBefore = callsOf("mod_store_list").length;

    await wrapper.setProps({ show: false });       // 切走
    await flushPromises();
    await wrapper.setProps({ show: true });        // 切回来
    await flushPromises();

    expect(onListView(wrapper)).toBe(false);       // 还在详情，没有跳回主页
    expect(detailThumbs(wrapper)).toHaveLength(1);
    expect(callsOf("mod_store_list").length).toBe(listCallsBefore);   // 没有重新拉列表
    wrapper.unmount();
  });
});

describe("R18 三档跨页面/重启记住", () => {
  // 原用例：test_store_nsfw_mode_is_remembered
  // 三档按模板顺序取（显示 / 模糊 / 隐藏），不按文案 —— 改措辞不该影响这条判据。
  const nsfwButtons = (wrapper) => wrapper.findAll(".flex.gap-1 > button");
  const selected = (wrapper) =>
    nsfwButtons(wrapper).map((btn) => btn.classes().includes("btn-primary"));

  beforeEach(() => {
    bridge.handler = (method) => {
      if (method === "mod_store_list") return { ok: true, items: [], total: 0, has_more: false };
      return { ok: true };
    };
  });

  it("config 是权威：config.mod_store_nsfw 决定首屏选中的那一档", async () => {
    store.state = { config: { mod_store_nsfw: "hide" } };
    const wrapper = mount(StorePage);
    await flushPromises();
    expect(nsfwButtons(wrapper)).toHaveLength(3);
    expect(selected(wrapper)).toEqual([false, false, true]);
    wrapper.unmount();
  });

  it("config 没值时才用 localStorage 回填（隐私模式下崩掉也要回默认模糊）", async () => {
    localStorage.setItem("mc-store-nsfw", "show");
    const wrapper = mount(StorePage);
    await flushPromises();
    expect(selected(wrapper)).toEqual([true, false, false]);

    localStorage.removeItem("mc-store-nsfw");
    const fallback = mount(StorePage);
    await flushPromises();
    expect(selected(fallback)).toEqual([false, true, false]);   // 默认模糊
    fallback.unmount();
    wrapper.unmount();
  });

  it("点某一档：立刻生效 + 写 localStorage + 写 config.json + 重拉列表", async () => {
    const wrapper = mount(StorePage);
    await flushPromises();
    const listBefore = callsOf("mod_store_list").length;

    await nsfwButtons(wrapper)[0].trigger("click");     // 第一档
    await flushPromises();

    expect(selected(wrapper)).toEqual([true, false, false]);
    expect(localStorage.getItem("mc-store-nsfw")).toBe("show");
    expect(callsOf("save_config").map((row) => row[1])).toContainEqual({ mod_store_nsfw: "show" });
    expect(callsOf("mod_store_list").length).toBeGreaterThan(listBefore);   // 换档要重拉列表
    wrapper.unmount();
  });
});

describe("下载页的「已下载」卡片", () => {
  // 原用例：test_downloads_page_has_a_done_card
  // 定位不靠标题文案：已入库的项带 badge-success，进行中的项带进度条 / 进度条根节点。
  const sectionsOf = (wrapper) => wrapper.findAll("section.card");
  const doneCard = (wrapper) => sectionsOf(wrapper).find((card) => card.find(".badge-success").exists());
  const queueCard = (wrapper) => sectionsOf(wrapper).find((card) => card.findComponent(ProgressBar).exists());

  function snapshot() {
    return {
      ok: true, active: 0, speed_bps: 0,
      tasks: [{
        kind: "mods", running: false, counts: { imported: 1, failed: 0 },
        items: [
          { id: 1, title: "DoneMod", status: "已入库", target_dir: "D:\\mods\\a" },
          { id: 2, title: "PendingMod", status: "下载中", percent: 40 },
        ],
      }],
    };
  }

  it("已入库的项只在「已下载」卡片里，进行中列表不再重复出现", async () => {
    bridge.handler = (method) => (method === "downloads_snapshot" ? snapshot() : { ok: true });
    const wrapper = mount(DownloadsPage, { global: { stubs: { ModDownloadCard: true } } });
    await flushPromises();

    const done = doneCard(wrapper);
    const queue = queueCard(wrapper);
    expect(done).toBeTruthy();
    expect(queue).toBeTruthy();
    expect(done.element).not.toBe(queue.element);        // 两个不同的卡片
    expect(done.findComponent(ProgressBar).exists()).toBe(false);   // 已下完的不再显示进度条
    expect(queue.find(".badge-success").exists()).toBe(false);      // 进行中列表里没有已入库的
    expect(queue.findAllComponents(ProgressBar)).toHaveLength(1);   // 只剩那个还在下的
    wrapper.unmount();
  });

  it("没有已入库项时不出现「已下载」卡片", async () => {
    bridge.handler = (method) => (method === "downloads_snapshot"
      ? { ok: true, active: 1, tasks: [{ kind: "mods", running: true, items: [{ id: 2, title: "PendingMod", status: "下载中" }] }] }
      : { ok: true });
    const wrapper = mount(DownloadsPage, { global: { stubs: { ModDownloadCard: true } } });
    await flushPromises();
    expect(doneCard(wrapper)).toBeUndefined();
    expect(queueCard(wrapper)).toBeTruthy();
    wrapper.unmount();
  });
});
