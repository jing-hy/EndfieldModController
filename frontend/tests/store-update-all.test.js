// SPDX-License-Identifier: AGPL-3.0-only
// Mod 商城「一键更新 / 索引更新」与详情请求作废的**行为**断言。
//
// 取代 tests/frontend/test_frontend_store_update_all.py 里的源码文本断言。
// 断言口径（2026-12-06 新判据）：只断言 **按钮禁用态 / 后端调用（方法+参数）/ 状态迁移**，
// 不断言界面文案。按钮按位置定位（商城卡片里末尾两个 = 索引更新、一键更新），
// 改措辞不会让这些用例变红。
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

class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) { this.callback = callback; this.observed = []; FakeIntersectionObserver.instances.push(this); }
  observe(node) { this.observed.push(node); }
  unobserve() {}
  disconnect() { this.observed = []; }
}

const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);

// 商城卡片里按钮的模板顺序：搜索 → R18 三档 → 索引更新 → 一键更新 ⇒ 末尾两个分别是谁。
// 2026-12-12：两栏并进商城面板后，"卡片里最后两个 button"不再等于索引两键（分类栏也是按钮）。
// 改用稳定锚点定位 —— 更准确，且改措辞 / 调布局都不会让用例假红。
const refreshIndexBtn = (wrapper) => wrapper.find('[data-mc-id="store:refresh-index"]');
const updateAllBtn = (wrapper) => wrapper.find('[data-mc-id="store:update-all"]');

// 列表视图 / 详情视图的结构判据（列表卡片带 data-thumb-tiny）
const onListView = (wrapper) => wrapper.find("[data-thumb-tiny]").exists();

// 扫描状态轮询的应答序列：每次调 mod_store_task_status 取一个。
function scanQueue(rows) {
  let index = 0;
  return (method) => {
    if (method !== "mod_store_task_status") return undefined;
    const row = rows[Math.min(index, rows.length - 1)];
    index += 1;
    return { ok: true, ...row };
  };
}

function baseHandler(extra = () => undefined) {
  return (method, args) => {
    const handled = extra(method, args);
    if (handled !== undefined) return handled;
    if (method === "mod_store_list") return { ok: true, items: [], total: 0, has_more: false };
    return { ok: true };
  };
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

describe("一键更新：没扫描过也能点，点了先扫再更新", () => {
  it("没有扫描结果时按钮不是禁用态，且是一键更新的主按钮（以前绑 !updateCount ⇒ 永久点不动）", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();

    expect(updateAllBtn(wrapper).exists()).toBe(true);
    expect(updateAllBtn(wrapper).attributes("disabled")).toBeUndefined();
    expect(updateAllBtn(wrapper).classes()).toContain("btn-primary");
    wrapper.unmount();
  });

  it("点「一键更新」：先调 mod_store_check_updates（重新检查，不依赖上次结果），此刻不排更新", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();

    await updateAllBtn(wrapper).trigger("click");
    await flushPromises();

    expect(callsOf("mod_store_check_updates")).toHaveLength(1);
    expect(callsOf("mod_store_update_all")).toHaveLength(0);   // 还没有扫描结果，不许直接排更新
    wrapper.unmount();
  });

  it("扫描中两个按钮都不可点（点下去那一刻就禁，连点不会重复发起）", async () => {
    bridge.handler = baseHandler((method) => (method === "mod_store_task_status"
      ? { ok: true, running: true, kind: "scan" } : undefined));
    const wrapper = mount(StorePage);
    await flushPromises();
    await vi.advanceTimersByTimeAsync(2000);   // 轮询把 running=true 拿回来

    expect(updateAllBtn(wrapper).attributes("disabled")).toBeDefined();
    expect(refreshIndexBtn(wrapper).attributes("disabled")).toBeDefined();
    wrapper.unmount();
  });

  it("扫完发现有新版本 ⇒ 自动接着把更新排进下载队列，按钮回到可点", async () => {
    bridge.handler = baseHandler(scanQueue([
      { running: false, scan: { updates: [] } },                          // 挂载时那次轮询
      { running: true, kind: "scan" },                                    // 扫起来了
      { running: false, scan: { updates: [{ id: 1 }, { id: 2 }] } },      // 扫完：2 个可更新
    ]));
    const wrapper = mount(StorePage);
    await flushPromises();

    await updateAllBtn(wrapper).trigger("click");
    await flushPromises();

    await vi.advanceTimersByTimeAsync(2000);
    await flushPromises();
    expect(updateAllBtn(wrapper).attributes("disabled")).toBeDefined();   // 还在扫
    await vi.advanceTimersByTimeAsync(2000);
    await flushPromises();

    expect(callsOf("mod_store_update_all")).toHaveLength(1);              // 扫完自动接着排
    expect(updateAllBtn(wrapper).attributes("disabled")).toBeUndefined();  // 扫描结束后恢复可点
    wrapper.unmount();
  });

  it("扫完发现没有新版本 ⇒ 不排更新队列，按钮也不卡在禁用态", async () => {
    bridge.handler = baseHandler((method) => (method === "mod_store_task_status"
      ? { ok: true, running: false, scan: { updates: [] } } : undefined));
    const wrapper = mount(StorePage);
    await flushPromises();

    await updateAllBtn(wrapper).trigger("click");
    await flushPromises();
    await vi.advanceTimersByTimeAsync(4000);

    expect(callsOf("mod_store_update_all")).toHaveLength(0);
    expect(updateAllBtn(wrapper).attributes("disabled")).toBeUndefined();   // 没有卡在禁用态
    wrapper.unmount();
  });
});

describe("索引更新按钮与一键更新职责分开", () => {
  it("点前一个按钮是重建索引（调 mod_store_refresh_index），不是去查更新", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();
    expect(refreshIndexBtn(wrapper).exists()).toBe(true);

    await refreshIndexBtn(wrapper).trigger("click");
    await flushPromises();

    expect(callsOf("mod_store_refresh_index")).toHaveLength(1);
    expect(callsOf("mod_store_check_updates")).toHaveLength(0);
    wrapper.unmount();
  });
});

describe("详情请求不许把页面拉回详情", () => {
  it("详情加载期间返回商城 ⇒ 迟到的结果作废，页面留在列表", async () => {
    const listItem = {
      id: 7, name: "DemoMod", thumb: "https://img/t1.jpg", thumb_big: "https://img/t1b.jpg",
      thumb_tiny: "", has_files: true, likes: 1, views: 2,
    };
    let resolveDetail = null;
    bridge.handler = baseHandler((method) => {
      if (method === "mod_store_list") return { ok: true, items: [listItem], total: 1, has_more: false };
      if (method === "mod_store_detail") return new Promise((resolve) => { resolveDetail = resolve; });
      return undefined;
    });
    const wrapper = mount(StorePage);
    await flushPromises();
    expect(onListView(wrapper)).toBe(true);

    await wrapper.find("[data-thumb]").trigger("click");
    await flushPromises();
    expect(onListView(wrapper)).toBe(false);          // 进了详情（在等详情结果）

    await wrapper.findAll("button").at(0).trigger("click");   // 详情视图第一个按钮 = 返回商城
    await flushPromises();
    expect(onListView(wrapper)).toBe(true);

    resolveDetail({ ok: true, item: { name: "DemoMod", images: [] } });   // 结果迟到
    await flushPromises();
    await flushPromises();

    expect(onListView(wrapper)).toBe(true);           // 不许把页面拉回详情
    expect(wrapper.find("[data-thumb]").exists()).toBe(true);
    wrapper.unmount();
  });
});
