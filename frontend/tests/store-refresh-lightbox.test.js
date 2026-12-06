// SPDX-License-Identifier: AGPL-3.0-only
// 商城「进页面不自动刷新」「大图一直加载中」两条回归的**行为**断言。
//
// 取代 tests/store/test_store_refresh_and_lightbox.py 里读 StorePage.vue 源码的断言
// （原断言是"onMounted 里必须有 refreshHead();"、"界面里必须有 headRetries / headAgeText"、
//  "不许出现 loadMore().finally(() => refreshHead())" 这类"源码里得有这行字"）。
//
// 这里真挂载 StorePage.vue，只看三样东西：**发到桥上的调用（顺序/参数）**、
// **状态行到底出没出现**、**灯箱开关引起的状态迁移**。不断言任何一句界面文案 ——
// 改措辞不该让它们变红。
//
// 后端那条「顶部刷新成功也要落一行 launch.log」断言的是返回值与日志副作用（不读源码），
// 留在原 pytest 文件里。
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

const BASE = "http://127.0.0.1:9";
const IMG = "https://images.gamebanana.com/img/ss/mods";
const HEAD = "mod_store_head_refresh";
const HEAD_RETRY_MS = 6000;        // busy 时的排队重试间隔
const STATUS_LINE = ".text-xs.mt-2";   // 索引状态那一行（顶部刷新提示 / 时龄都在里面）

class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) { this.callback = callback; this.observed = []; FakeIntersectionObserver.instances.push(this); }
  observe(node) { this.observed.push(node); }
  unobserve(node) { this.observed = this.observed.filter((row) => row !== node); }
  disconnect() { this.observed = []; }
}

const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);
const headCalls = () => callsOf(HEAD);
const lastPreparedUrls = () => callsOf("mod_store_prepare_images").at(-1)?.[1] || [];
const statusLine = (wrapper) => {
  const node = wrapper.find(STATUS_LINE);
  return node.exists() ? node.text() : null;
};
const fileName = (url) => String(url).split("/").pop();

const listItem = () => ({ id: 7, name: "DemoMod", thumb: IMG + "/t.jpg", thumb_big: IMG + "/tb.jpg", has_files: true });

const mountPage = () => mount(StorePage, { attachTo: document.body });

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

describe("进商城页：顶部增量刷新与列表**并行**，不是等列表读完才刷", () => {
  // 原用例：test_mount_refreshes_head_in_parallel
  it("列表请求还没回来，顶部刷新已经发出去了（参数 = 当前 R18 档）", async () => {
    let release = null;
    bridge.handler = (method) => {
      if (method === "mod_store_list") {
        return new Promise((resolve) => {
          release = () => resolve({ ok: true, items: [listItem()], total: 1, has_more: false });
        });
      }
      if (method === HEAD) return { ok: true, added: 0 };
      return { ok: true };
    };

    const wrapper = mountPage();
    await flushPromises();

    expect(headCalls()).toHaveLength(1);
    expect(headCalls()[0][1]).toBe("blur");      // 跟当前 R18 档一起发，后端才知道怎么计数
    expect(release).toBeTypeOf("function");      // 列表那一侧确实还挂着

    release();
    await flushPromises();
    wrapper.unmount();
  });
});

describe("顶部刷新：busy 自己排队重试、失败必须看得见", () => {
  // 原用例：test_head_refresh_busy_retries_and_failure_is_visible
  it("全量索引正在建（busy）时 6 秒后自己再来，而不是干等 60 秒定时器；重试有上限", async () => {
    bridge.handler = (method) => {
      if (method === "mod_store_list") return { ok: true, items: [listItem()], total: 1, has_more: false };
      if (method === HEAD) return { ok: false, busy: true };
      return { ok: true };
    };

    const wrapper = mountPage();
    await flushPromises();
    expect(headCalls()).toHaveLength(1);

    await vi.advanceTimersByTimeAsync(HEAD_RETRY_MS);
    expect(headCalls()).toHaveLength(2);         // 不等 60 秒：6 秒后就自己重试

    await vi.advanceTimersByTimeAsync(HEAD_RETRY_MS * 5);
    const capped = headCalls().length;
    expect(capped).toBe(6);                      // 1 次首发 + 5 次排队重试

    await vi.advanceTimersByTimeAsync(HEAD_RETRY_MS * 3);
    expect(headCalls()).toHaveLength(capped);    // 到上限就不再自己转（别无限重试）
    wrapper.unmount();
  });

  // 原用例：test_head_refresh_busy_retries_and_failure_is_visible（失败可见那一半）
  it("顶部刷新失败时状态行上会多出一句提示（不是静默吞掉）；成功且没新增时不占位", async () => {
    // 索引元数据由列表接口一起来（真实进页面就是这样），状态行才会有落脚点。
    const index = { items: 5, total: 5, complete: true, head_at: 1, head_age: 20 };
    const mountWithHead = async (headResult) => {
      bridge.calls = [];
      bridge.handler = (method) => {
        if (method === "mod_store_list") return { ok: true, items: [listItem()], index, total: 1, has_more: false };
        if (method === HEAD) return headResult;
        return { ok: true };
      };
      const wrapper = mountPage();
      await flushPromises();
      const text = statusLine(wrapper);
      wrapper.unmount();
      document.body.innerHTML = "";
      return text;
    };

    const okText = await mountWithHead({ ok: true, added: 0 });
    const failed = await mountWithHead({ ok: false, message: "" });
    expect(failed).not.toBe(null);
    expect(failed.trim()).not.toBe("");
    expect(failed.trim()).not.toBe(okText.trim());        // 失败确实多说了点什么
  });

  // 原用例：test_status_line_shows_head_check_time
  it("索引元数据里的时龄（head_age）真的会被读进来并显示，而且不同时龄说法不同", async () => {
    const mountWithAge = async (age) => {
      bridge.calls = [];
      bridge.handler = (method) => {
        if (method === "mod_store_list") return { ok: true, items: [listItem()], total: 1, has_more: false };
        if (method === HEAD) {
          return { ok: true, added: 0, index: { items: 5, total: 5, complete: true, head_at: 1, head_age: age } };
        }
        return { ok: true };
      };
      const wrapper = mountPage();
      await flushPromises();
      const text = statusLine(wrapper) || "";
      wrapper.unmount();
      document.body.innerHTML = "";
      return text;
    };

    const fresh = await mountWithAge(10);
    const older = await mountWithAge(3600);
    expect(fresh).not.toBe("");
    expect(older).not.toBe("");
    expect(fresh).not.toBe(older);               // 时龄变了，说法就得变（不是写死一句）
  });
});

describe("灯箱：点开有画面、点任意处关掉", () => {
  // 原用例：test_lightbox_has_fallback_and_timeout_message
  it("打开灯箱要大图、兜底同时要本地那张；点任意处关闭后遮罩消失", async () => {
    bridge.handler = (method, args) => {
      if (method === "mod_store_list") return { ok: true, items: [listItem()], total: 1, has_more: false };
      if (method === "mod_store_detail") {
        return { ok: true, item: { name: "DemoMod", has_files: true, images: [{ thumb: IMG + "/dt.jpg", preview: IMG + "/dp.jpg", full: IMG + "/df.jpg" }] } };
      }
      if (method === "mod_store_prepare_images") {
        const files = {};
        for (const url of args[0] || []) if (url) files[url] = fileName(url);
        return { ok: true, base: BASE, files, pending: [] };
      }
      return { ok: true };
    };

    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.find(".z-50").exists()).toBe(false);          // 一开始没有灯箱

    await wrapper.find(".card [data-thumb]").trigger("click");   // 列表卡片 → 详情
    await flushPromises();
    await wrapper.find("[data-thumb]").trigger("click");         // 详情预览图 → 灯箱
    await flushPromises();

    expect(wrapper.find(".z-50").exists()).toBe(true);
    const urls = lastPreparedUrls();
    expect(urls).toContain(IMG + "/df.jpg");       // 点开时真去要大图（不是只拿详情那排的 preview）
    expect(wrapper.find(".z-50 img").exists()).toBe(true);   // 点开立刻有画面（兜底那张顶着）

    await wrapper.find(".z-50").trigger("click");
    await flushPromises();
    expect(wrapper.find(".z-50").exists()).toBe(false);          // 点任意处关掉
    wrapper.unmount();
  });
});
