// SPDX-License-Identifier: AGPL-3.0-only
// 「速度格式化」与「商城滚到底不动了」两件事的**行为**断言。
//
// 取代 tests/store/test_store_scroll_and_speed_format.py 里读源码的断言
// （原断言是"util.js 里必须有 toFixed(1) + \" B\""、
//  "items.length 的 watcher 里必须有 flush: \"post\""、"loadMore 收尾必须再调 watchSentinel()"）。
// 现在只测两样：**格式化函数的返回值**、**滚到底到底会不会加载下一页**。
//
// 该文件里第三条（查上游最新版要先报开始、再用时报用时）断言的是后端日志返回值，
// 不读源码，留在原 pytest 文件里。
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
import { humanSize } from "../src/lib/util.js";

// 速度是浮点 EMA（old*0.6 + instant*0.4），原样上屏会出现「9.513806651037655 B/s」。
// 这里只钉"人眼能读的格式"，不钉内部算法。
describe("humanSize：速度/体积永远不会把一长串小数印到界面上", () => {
  // 原用例：test_human_size_never_prints_raw_float
  it("不足 1 KB 时取整到一位小数（浮点速度不再原样上屏）", () => {
    expect(humanSize(9.513806651037655)).toBe("9.5 B");
    expect(humanSize(0.44)).toBe("0.4 B");
    expect(humanSize(1023.9)).toBe("1023.9 B");
    for (const value of [9.513806651037655, 123.456789, 999.987654321]) {
      expect(humanSize(value)).toMatch(/^\d+\.\d B$/);
    }
  });

  it("不到 1 KB 的速度也不会印出 10 位小数（任何输入都只留一位）", () => {
    expect(humanSize(0.123456789012)).toBe("0.1 B");
    expect(humanSize(1 / 3)).toBe("0.3 B");
  });

  it("0 / 负数 / 非数字一律显示 0 B（不显示 NaN、不显示 -1 B）", () => {
    expect(humanSize(0)).toBe("0 B");
    expect(humanSize(-5)).toBe("0 B");
    expect(humanSize(NaN)).toBe("0 B");
    expect(humanSize(null)).toBe("0 B");
    expect(humanSize(undefined)).toBe("0 B");
    expect(humanSize("")).toBe("0 B");
  });

  it("KB 档：10 KB 以下留一位小数（慢速时看得出还在动），10 KB 以上取整", () => {
    expect(humanSize(1024)).toBe("1.0 KB");
    expect(humanSize(1495)).toBe("1.5 KB");     // 1.46 KB
    expect(humanSize(10 * 1024)).toBe("10 KB");
    expect(humanSize(10 * 1024 + 240)).toBe("10 KB");
    expect(humanSize(999 * 1024)).toBe("999 KB");
  });

  it("MB 档保留一位小数", () => {
    expect(humanSize(1048576)).toBe("1.0 MB");
    expect(humanSize(Math.round(2.26 * 1048576))).toBe("2.3 MB");
    expect(humanSize(150 * 1048576)).toBe("150.0 MB");
  });
});

// 下面测「滚到底自动加载」这条真实行为：哨兵有没有被盯上、进视口会不会真加载下一页。
class FakeIntersectionObserver {
  static instances = [];
  constructor(callback) { this.callback = callback; this.observed = []; FakeIntersectionObserver.instances.push(this); }
  observe(node) { this.observed.push(node); }
  unobserve(node) { this.observed = this.observed.filter((row) => row !== node); }
  disconnect() { this.observed = []; }
}

const listItem = (id) => ({ id, name: "Mod" + id, thumb: "https://img.test/" + id + ".jpg", has_files: true });

let rectTop = 4000;      // 哨兵距视口顶部的位置（首屏在下方很远，滚到底变 0）

beforeEach(() => {
  rectTop = 4000;
  window.IntersectionObserver = FakeIntersectionObserver;
  globalThis.IntersectionObserver = FakeIntersectionObserver;
  window.scrollTo = vi.fn();
  // jsdom 没有布局：先让哨兵"在视口下方很远"，这样首屏**不会**因为 fillIfNeeded 自动补页
  // —— 那样才测得出"滚到底（哨兵进视口）会不会加载"，而不是"首屏自动补了几页"。
  // 进视口时把 rectTop 调成 0（就是用户滚到底那一刻）。
  HTMLElement.prototype.getBoundingClientRect = () => ({
    top: rectTop, bottom: rectTop + 44, left: 0, right: 100, width: 100, height: 44, x: 0, y: rectTop,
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

describe("商城无限滚动：滚到底真的会加载下一页", () => {
  // 原用例：test_store_sentinel_watch_is_post_flush + test_load_more_rearms_sentinel_observer
  it("首屏就盯上了哨兵（不是 disconnect 完就没人管），进视口加载下一页并重新盯住新哨兵", async () => {
    const requestedPages = [];
    bridge.handler = (method, args) => {
      if (method === "mod_store_list") {
        const page = args[0].page;
        requestedPages.push(page);
        return { ok: true, items: [listItem(page)], total: 3, has_more: page < 3 };
      }
      return { ok: true };
    };

    const wrapper = mount(StorePage, { attachTo: document.body });
    await flushPromises();

    expect(requestedPages).toEqual([1]);
    const firstObserver = FakeIntersectionObserver.instances.at(-1);
    expect(firstObserver).toBeTruthy();
    const observed = firstObserver.observed;
    expect(observed).toHaveLength(1);            // 哨兵真的被 observe 了（不是只 disconnect）

    rectTop = 0;                                 // 用户滚到底：哨兵进了视口
    firstObserver.callback([{ isIntersecting: true, target: observed[0] }]);
    await flushPromises();
    // 滚到底就接着往下要，直到没有更多（一页填不满视口时连续补）
    expect(requestedPages.length).toBeGreaterThan(1);
    expect(requestedPages).toEqual([1, 2, 3]);

    // 每加载完一页都会把（可能是新的）哨兵重新盯上 ⇒ 之后还有回调可接；
    // 已经没有更多数据时再触发也不会重复请求（不会空转刷接口）。
    const afterLoad = FakeIntersectionObserver.instances.at(-1);
    expect(afterLoad.observed).toHaveLength(1);
    afterLoad.callback([{ isIntersecting: true, target: afterLoad.observed[0] }]);
    await flushPromises();
    expect(requestedPages).toEqual([1, 2, 3]);

    wrapper.unmount();
  });
});
