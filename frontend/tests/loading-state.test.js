// SPDX-License-Identifier: AGPL-3.0-only
// 「还没读到」不许显示成「库里没有」的**行为**断言：真挂载 App / 两个列表页，看渲染出来的文案。
//
// 取代 tests/frontend/test_frontend_loading_state.py 里的源码文本断言
// （原断言是"App.vue 里有没有 v-if=\"!store.ready\" 和 12000 字面量"这种"源码里得有这行字"）。
// 这里直接控制 store.ready 与 get_state 的返回，断言用户看到的是加载态还是空态。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";

const mocks = vi.hoisted(() => ({ state: { value: null }, calls: [] }));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return mocks.state.value;   // null = 状态还没回来
    if (method === "downloads_active_count") return { active: 0 };
    return {};
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", async () => {
  const { reactive } = await import("vue");
  return {
    settings: reactive({}),
    settingsReady: reactive({ value: false }),
    loadSettings: vi.fn(),
    saveSetting: vi.fn(async () => ({})),
    syncConfig: vi.fn(),
  };
});
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));
vi.mock("../src/lib/dialog.js", () => ({
  showModalDialog: vi.fn(), showAlert: vi.fn(), showToast: vi.fn(),
  showProgressToast: vi.fn(), hideProgressToast: vi.fn(),
}));

import App from "../src/App.vue";
import AssistPage from "../src/pages/AssistPage.vue";
import ModLibraryPage from "../src/pages/ModLibraryPage.vue";
import { store } from "../src/store.js";

// 子组件与浮层一律桩掉：这里只测加载态/空态，别的组件的依赖不该拖进来。
const APP_STUBS = {
  UpdateBadge: true, DialogHost: true, OnboardingTour: true, CharacterPickerDialog: true,
  ToastHost: true, SettingsDialog: true, ModLibraryPage: true, AssistPage: true, StorePage: true,
  DownloadsPage: true, DepsPage: true, LaunchPage: true, UiPreviewPage: true,
};
const PAGE_STUBS = { CharacterAssignDialog: true, ConflictDialog: true };

// store 是模块级单例：每个用例前必须自己复位，否则上一个用例的数据会漏过来。
function resetStore() {
  store.ready = false;
  store.state = {};
  store.config = {};
  store.covers = {};
  store.demoCovers = null;
  store.tab = "library";
  store.activeDownloads = 0;
  store.depLogLines = [];
}

const settle = async () => {
  for (let i = 0; i < 3; i += 1) { await Promise.resolve(); await nextTick(); }
};

beforeEach(() => {
  mocks.state.value = null;
  mocks.calls.length = 0;
  resetStore();
});

afterEach(() => {
  // App.vue 的定时器只在 beforeunload / pagehide 上清理；用例结束必须手动触发，否则会漏到下一个用例。
  window.dispatchEvent(new Event("beforeunload"));
  vi.useRealTimers();
});

describe("首屏加载层（App.vue）", () => {
  it("状态没回来时盖住整个界面：写清在读什么，置 ready 后立刻消失", async () => {
    const wrapper = mount(App, { global: { stubs: APP_STUBS } });
    await settle();
    expect(store.ready).toBe(false);
    expect(wrapper.text()).toContain("正在读取 Mod 库与配置");
    expect(wrapper.text()).toContain("已等待");

    store.ready = true;                       // 相当于第一次 get_state() 回来了
    await nextTick();
    expect(wrapper.text()).not.toContain("正在读取 Mod 库与配置");
    wrapper.unmount();
  });

  it("12 秒还没就绪就给「先进界面」兜底，点它只放行遮罩（桥坏了不许把人锁死）", async () => {
    vi.useFakeTimers();
    const wrapper = mount(App, { global: { stubs: APP_STUBS } });
    await vi.advanceTimersByTimeAsync(0);
    expect(wrapper.text()).toContain("正在读取 Mod 库与配置");
    expect(wrapper.text()).not.toContain("先进界面");

    await vi.advanceTimersByTimeAsync(12000);  // 12 秒超时兜底
    expect(wrapper.text()).toContain("读取时间比平时长（可能正在扫描较大的 Mod 库）…");
    const button = wrapper.findAll("button").find((b) => b.text().includes("先进界面"));
    expect(button, "12 秒兜底按钮没渲染出来 —— 桥坏了会卡死在加载页").toBeTruthy();

    await button.trigger("click");
    await vi.advanceTimersByTimeAsync(0);
    expect(store.ready).toBe(true);
    expect(wrapper.text()).not.toContain("先进界面");
    wrapper.unmount();
  });
});

describe("服装 Mod 页的加载态 / 空态（ModLibraryPage）", () => {
  it("状态没到之前显示「正在读取 Mod 库…」，不是「还没有发现 Mod」", async () => {
    const wrapper = mount(ModLibraryPage, { global: { stubs: PAGE_STUBS } });
    await settle();
    expect(store.ready).toBe(false);
    expect(wrapper.text()).toContain("正在读取 Mod 库…");
    expect(wrapper.text()).toContain("状态读完后列表会自动出现（首次启动要扫一遍库）。");
    expect(wrapper.text()).not.toContain("还没有发现 Mod");
    wrapper.unmount();
  });

  it("状态没到之前不许显示「已发现 0 个 Mod」（0 会被读成库是空的）", async () => {
    const wrapper = mount(ModLibraryPage, { global: { stubs: PAGE_STUBS } });
    await settle();
    expect(wrapper.text()).not.toContain("已发现 0 个 Mod");
    expect(wrapper.text()).toContain("正在读取 Mod 库…");

    // 真读到了、库里确实没有 Mod —— 这时才允许显示 0，并且空态出现
    store.ready = true;
    store.state = { mods: [], config: {} };
    await nextTick();
    expect(wrapper.text()).toContain("已发现 0 个 Mod，按角色分组显示");
    expect(wrapper.text()).toContain("还没有发现 Mod");
    wrapper.unmount();
  });

  it("读到 Mod 之后渲染分组与真实计数，空态消失", async () => {
    const wrapper = mount(ModLibraryPage, { global: { stubs: PAGE_STUBS } });
    await settle();
    store.ready = true;
    store.state = {
      mods: [
        { id: "m1", name: "测试皮肤一", group: "角色A" },
        { id: "m2", name: "测试皮肤二", group: "角色A" },
      ],
      config: { selected_mods: [] },
    };
    await nextTick();
    expect(wrapper.text()).toContain("已发现 2 个 Mod，按角色分组显示");
    expect(wrapper.text()).toContain("测试皮肤一");
    expect(wrapper.text()).toContain("测试皮肤二");
    expect(wrapper.text()).not.toContain("还没有发现 Mod");
    expect(wrapper.text()).not.toContain("正在读取 Mod 库…");
    wrapper.unmount();
  });
});

describe("辅助 Mod 页的加载态 / 空态（AssistPage）", () => {
  it("状态没到之前显示「正在读取 Mod 库…」，不是「这里还没有辅助 Mod」", async () => {
    const wrapper = mount(AssistPage, { global: { stubs: PAGE_STUBS } });
    await settle();
    expect(store.ready).toBe(false);
    expect(wrapper.text()).toContain("正在读取 Mod 库…");
    expect(wrapper.text()).not.toContain("这里还没有辅助 Mod");
    wrapper.unmount();
  });

  it("读到之后：没有辅助 Mod 才是空态，有就按子类列出来并给出数量", async () => {
    const wrapper = mount(AssistPage, { global: { stubs: PAGE_STUBS } });
    await settle();
    store.ready = true;
    store.state = { mods: [{ id: "s1", name: "皮肤一", kind: "character" }], config: {} };
    await nextTick();
    expect(wrapper.text()).toContain("这里还没有辅助 Mod");

    store.state = {
      mods: [{ id: "a1", name: "隐藏界面", kind: "assist", group: "界面功能类" }],
      config: {},
    };
    await nextTick();
    expect(wrapper.text()).toContain("隐藏界面");
    expect(wrapper.text()).toContain("1 个 Mod");
    expect(wrapper.text()).not.toContain("这里还没有辅助 Mod");
    expect(wrapper.text()).not.toContain("正在读取 Mod 库…");
    wrapper.unmount();
  });
});
