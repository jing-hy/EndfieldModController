// SPDX-License-Identifier: AGPL-3.0-only
// 商城页**重做后新增的**行为断言：搜索/筛选/排序到底发了什么调用、首屏加载与空态怎么分开、
// R18 两档各自的画面。
//
// 口径（与既有 store 用例一致）：只断言 **后端调用的方法+参数** 与 **渲染结构/状态**，
// 不断言任何一句界面文案（改措辞不该让它变红）。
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

const listCalls = () => bridge.calls.filter((row) => row[0] === "mod_store_list");
const lastListArgs = () => listCalls().at(-1)[1];
const nsfwButtons = (wrapper) => wrapper.findAll(".flex.gap-1 > button");

/** 分类栏里的条目（第一个是「全部」，其后是根分类，再往后是角色）。 */
const railItems = (wrapper) => wrapper.findAll(".store-rail-item");

const oneItem = (extra = {}) => ({
  id: 7, name: "DemoMod", author: "someone", thumb: "https://img/t1.jpg",
  thumb_tiny: "", has_files: true, likes: 3, views: 5,
  ...extra,
});

/** 默认应答：空列表 + 一个根分类 + 一个角色。 */
function baseHandler(extra = () => undefined) {
  return (method, args) => {
    const handled = extra(method, args);
    if (handled !== undefined) return handled;
    if (method === "mod_store_list") return { ok: true, items: [], total: 0, has_more: false };
    if (method === "mod_store_categories") {
      return {
        ok: true,
        roots: [{ id: 1, name: "Skins", name_zh: "皮肤", count: 3 }],
        characters: [{ id: "莱万汀", name: "莱万汀", name_zh: "莱万汀", count: 1 }],
      };
    }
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
  store.tab = "store";
});

afterEach(() => {
  document.body.innerHTML = "";
});

describe("搜索：边打边搜有防抖（停手 300ms 才发一次），回车/点搜索立刻发", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("连续打字不逐字发请求；停手 300ms 才发一次，带第 1 页与当前关键字", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();
    const before = listCalls().length;

    const input = wrapper.find(".store-search");
    await input.setValue("莱");
    await input.setValue("莱万");
    await flushPromises();
    expect(listCalls().length).toBe(before);           // 还在打字：一次都别发

    await vi.advanceTimersByTimeAsync(299);
    expect(listCalls().length).toBe(before);           // 差 1ms 也不发

    await vi.advanceTimersByTimeAsync(1);
    await flushPromises();
    expect(listCalls().length).toBe(before + 1);       // 只发一次（不是两次）
    expect(lastListArgs().query).toBe("莱万");
    expect(lastListArgs().page).toBe(1);
    wrapper.unmount();
  });

  it("回车立刻搜，并把挂起的那次防抖取消掉（同一次输入不许发两遍）", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();
    const before = listCalls().length;

    const input = wrapper.find(".store-search");
    await input.setValue("莱万");
    await input.trigger("keyup.enter");
    await flushPromises();
    expect(listCalls().length).toBe(before + 1);
    expect(lastListArgs().query).toBe("莱万");

    await vi.advanceTimersByTimeAsync(600);            // 挂起的那次已经被取消
    await flushPromises();
    expect(listCalls().length).toBe(before + 1);
    wrapper.unmount();
  });
});

describe("搜索没结果时的下一步动作", () => {
  it("给一个「清空搜索」的动作，点了真的用空关键字重拉第一页", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();

    const input = wrapper.find(".store-search");
    await input.setValue("不存在的关键字");
    await input.trigger("keyup.enter");
    await flushPromises();
    expect(lastListArgs().query).toBe("不存在的关键字");

    const action = wrapper.find(".empty-state button");
    expect(action.exists()).toBe(true);               // 空态必须给下一步动作
    await action.trigger("click");
    await flushPromises();

    expect(lastListArgs().query).toBe("");
    expect(lastListArgs().page).toBe(1);
    expect(wrapper.find(".store-search").element.value).toBe("");   // 输入框也跟着清掉
    wrapper.unmount();
  });
});

describe("分类 / 角色 / 排序：一次只留一个筛选条件，改动立刻重拉第一页", () => {
  it("点根分类：带上 category、清掉 character；再点同一条就取消筛选", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();
    const items = railItems(wrapper);
    expect(items.length).toBe(3);                      // 全部 + 皮肤 + 一个角色

    await items[2].trigger("click");                   // 先按角色筛选
    await flushPromises();
    expect(lastListArgs().character).toBe("莱万汀");
    expect(lastListArgs().category).toBe(0);

    await items[1].trigger("click");                   // 再点根分类：角色必须被清掉
    await flushPromises();
    expect(lastListArgs().category).toBe(1);
    expect(lastListArgs().character).toBe("");

    await items[1].trigger("click");                   // 同一条再点一次 = 取消
    await flushPromises();
    expect(lastListArgs().category).toBe(0);
    expect(lastListArgs().page).toBe(1);
    wrapper.unmount();
  });

  it("换排序立刻重拉（不需要再点搜索）", async () => {
    bridge.handler = baseHandler();
    const wrapper = mount(StorePage);
    await flushPromises();
    const before = listCalls().length;

    await wrapper.find(".store-sort").setValue("likes");
    await flushPromises();

    expect(listCalls().length).toBe(before + 1);
    expect(lastListArgs().sort).toBe("likes");
    expect(lastListArgs().page).toBe(1);
    wrapper.unmount();
  });
});

describe("内容区三态：首屏加载 / 空态 / 结果", () => {
  it("列表还在飞的时候是「加载中」，不假装成空库（空态动作也不出现）", async () => {
    let release = null;
    bridge.handler = baseHandler((method) => {
      if (method !== "mod_store_list") return undefined;
      return new Promise((resolve) => { release = () => resolve({ ok: true, items: [], total: 0, has_more: false }); });
    });
    const wrapper = mount(StorePage);
    await flushPromises();

    expect(wrapper.findAll(".store-tile")).toHaveLength(0);
    expect(wrapper.find(".empty-state").exists()).toBe(true);       // 有"这里现在没内容"的样子
    expect(wrapper.find(".empty-state button").exists()).toBe(false); // 但还没读出结果，别给假动作
    expect(release).toBeTypeOf("function");

    release();
    await flushPromises();
    // 读完了、确实是空 ⇒ 这时候才给下一步动作
    expect(wrapper.find(".empty-state button").exists()).toBe(true);
    wrapper.unmount();
  });
});

describe("R18 档位以 config 为准（即使页面比 config 先到）", () => {
  it("挂载时 config 还是空的 ⇒ 先按默认模糊；config 一到就切到那一档并按新档重拉", async () => {
    bridge.handler = baseHandler((method) => {
      if (method === "mod_store_list") {
        return { ok: true, items: [oneItem({ nsfw: true })], total: 1, has_more: false };
      }
      return undefined;
    });
    const wrapper = mount(StorePage);
    await flushPromises();
    expect(wrapper.find(".store-tile-veil").exists()).toBe(true);    // 默认模糊

    // 后端状态晚到（真实启动就是这样：页面先挂载，get_state 后回来）
    store.state = { config: { mod_store_nsfw: "hide" } };
    await flushPromises();

    expect(wrapper.find(".store-tile-veil").exists()).toBe(false);
    expect(wrapper.find(".store-r18-tag").exists()).toBe(false);
    expect(lastListArgs().nsfw).toBe("hide");                        // 换档要重拉列表
    wrapper.unmount();
  });
});

describe("R18 两档的画面不同（模糊档打码，显示档给实心标签）", () => {
  it("默认模糊档：封面盖一层说明，没有实心 R18 标签；切到显示档反过来，并带上 nsfw 重拉", async () => {
    bridge.handler = baseHandler((method) => {
      if (method === "mod_store_list") {
        return { ok: true, items: [oneItem({ nsfw: true })], total: 1, has_more: false };
      }
      return undefined;
    });
    const wrapper = mount(StorePage);
    await flushPromises();
    expect(wrapper.find(".store-tile-veil").exists()).toBe(true);
    expect(wrapper.find(".store-r18-tag").exists()).toBe(false);

    await nsfwButtons(wrapper)[0].trigger("click");    // 第一档 = 显示
    await flushPromises();

    expect(wrapper.find(".store-tile-veil").exists()).toBe(false);
    expect(wrapper.find(".store-r18-tag").exists()).toBe(true);
    expect(lastListArgs().nsfw).toBe("show");
    wrapper.unmount();
  });
});
