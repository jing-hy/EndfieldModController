// SPDX-License-Identifier: AGPL-3.0-only
// 覆盖层**状态怎么迁**：加载 / 出错 / 空 / 首次说明 / 重载提示过期 / 重新呼出重读。
// 真挂载 OverlayApp，只断言界面上看得见的那一块在不在、说什么。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const h = vi.hoisted(() => ({ calls: [], replies: {} as Record<string, unknown> }));

vi.mock("../src/overlay/bridge.js", () => ({
  call: vi.fn(async (method: string, ...args: unknown[]) => {
    h.calls.push([method, ...args]);
    const reply = h.replies[method];
    return typeof reply === "function" ? (reply as (...a: unknown[]) => unknown)(...args) : reply;
  }),
  ready: () => true,
  waitReady: async () => true,
}));

import OverlayApp from "../src/overlay/OverlayApp.vue";

const flush = async (rounds = 20) => {
  for (let i = 0; i < rounds; i += 1) await Promise.resolve();
};

const methodCalls = (name: string) => h.calls.filter((entry) => entry[0] === name);

const baseStatus = {
  game_running: true, reload_busy: false, hotkey: "Ctrl+Alt+F9",
  intro_pending: false, theme: "light", theme_accent: "blue",
};

const groupsFixture = () => [
  {
    char_group: "安洁莉娜",
    mods: [{
      mod_name: "服装包", switchable: 1, total: 1,
      actions: [{ wire_id: 11, label: "Outfit", hint: "服装", switchable: true }],
    }],
  },
];

let wrapper: ReturnType<typeof mount> | null = null;

const mountWith = async (bootstrap: unknown) => {
  h.replies.bootstrap = bootstrap;
  wrapper = mount(OverlayApp, { attachTo: document.body });
  await flush();
  await wrapper.vm.$nextTick();
  await flush();
  return wrapper;
};

beforeEach(() => {
  h.calls.length = 0;
  h.replies = {};
});

afterEach(() => {
  if (wrapper) wrapper.unmount();
  wrapper = null;
  vi.useRealTimers();
});

describe("三态：加载 / 出错 / 空", () => {
  it("bootstrap 还没回来时是加载态（不显示「没有动作」）", async () => {
    h.replies.bootstrap = new Promise(() => {});   // 永远不 resolve
    wrapper = mount(OverlayApp, { attachTo: document.body });
    await wrapper.vm.$nextTick();

    expect(wrapper.find(".ov-empty").text()).toContain("正在读取动作清单…");
    expect(wrapper.find(".ov-fatal").exists()).toBe(false);
  });

  it("后端说读不出来 ⇒ 危险色一句原因，动作区清空", async () => {
    await mountWith({
      ok: false,
      error: "动作清单还没生成：…（先在管理器里准备好 Mod，再打开面板）",
      status: baseStatus,
      groups: groupsFixture(),
      actions: [],
    });

    // 出错用 .ov-fatal（设计稿的危险色小字），不是另造一个空态类
    expect(wrapper!.find(".ov-fatal").text()).toContain("动作清单还没生成");
    expect(wrapper!.find(".ov-empty").exists()).toBe(true);
    expect(wrapper!.findAll(".ov-card")).toHaveLength(0);
  });

  it("没有可切换的动作 ⇒ 空态给下一步动作", async () => {
    await mountWith({ ok: true, status: baseStatus, groups: [], actions: [] });

    expect(wrapper!.find(".ov-empty").text()).toContain("这里还没有可切换的动作。");
    expect(wrapper!.find(".ov-muted").text()).toContain("先在管理器里准备好 Mod");
  });
});

describe("首次使用说明", () => {
  it("intro_pending 时盖住整块面板，点确认后收起并发 ack_intro", async () => {
    await mountWith({
      ok: true, status: { ...baseStatus, intro_pending: true }, groups: groupsFixture(), actions: [],
    });
    expect(wrapper!.find(".ov-intro").exists()).toBe(true);
    // 说明页盖着的时候不显示卡片（避免两层同时可点）
    expect(wrapper!.findAll(".ov-card")).toHaveLength(0);

    h.replies.ack_intro = { ok: true };
    await wrapper!.find(".ov-intro-ok").trigger("click");
    await flush();
    await wrapper!.vm.$nextTick();

    expect(methodCalls("ack_intro")).toHaveLength(1);
    expect(wrapper!.find(".ov-intro").exists()).toBe(false);
    expect(wrapper!.findAll(".ov-card")).toHaveLength(1);
  });

  it("记不下来时不拦着用面板：说明页照样收起，只落一行提示", async () => {
    await mountWith({
      ok: true, status: { ...baseStatus, intro_pending: true }, groups: groupsFixture(), actions: [],
    });
    h.replies.ack_intro = { ok: false, error: "保存失败" };
    await wrapper!.find(".ov-intro-ok").trigger("click");
    await flush();
    await wrapper!.vm.$nextTick();

    expect(wrapper!.find(".ov-intro").exists()).toBe(false);
    expect(wrapper!.find(".ov-toast").exists()).toBe(true);
  });
});

describe("重载提示与轮询", () => {
  it("提示条只在「按着 Alt 在排队」时显示，松开就消失", async () => {
    vi.useFakeTimers();
    await mountWith({ ok: true, status: baseStatus, groups: groupsFixture(), actions: [] });
    // 后端说：正在等用户松开 Alt
    h.replies.status = { ...baseStatus, reload_busy: true, reload_waiting_alt: true };
    await vi.advanceTimersByTimeAsync(1500);
    await flush();
    await wrapper!.vm.$nextTick();
    expect(wrapper!.find(".ov-reload-hint").exists()).toBe(true);

    // 松开了 ⇒ 后端不再报"在等" ⇒ 提示消失（重载这时才真正发出去）
    h.replies.status = { ...baseStatus, reload_busy: true, reload_waiting_alt: false };
    await vi.advanceTimersByTimeAsync(1500);
    await flush();
    await wrapper!.vm.$nextTick();
    expect(wrapper!.find(".ov-reload-hint").exists()).toBe(false);
  });

  it("open_seq 变了（面板被重新呼出）⇒ 重读一次动作清单", async () => {
    vi.useFakeTimers();
    await mountWith({
      ok: true, status: { ...baseStatus, open_seq: 1 }, groups: groupsFixture(), actions: [],
    });
    expect(methodCalls("bootstrap")).toHaveLength(1);

    h.replies.status = { ...baseStatus, open_seq: 2 };
    await vi.advanceTimersByTimeAsync(1500);
    await flush();

    expect(methodCalls("bootstrap")).toHaveLength(2);
  });

  it("open_seq 没变就不重读（每次轮询都重读会把面板刷得发白）", async () => {
    vi.useFakeTimers();
    await mountWith({
      ok: true, status: { ...baseStatus, open_seq: 3 }, groups: groupsFixture(), actions: [],
    });
    h.replies.status = { ...baseStatus, open_seq: 3 };
    await vi.advanceTimersByTimeAsync(3000);
    await flush();

    expect(methodCalls("bootstrap")).toHaveLength(1);
  });
});
