// SPDX-License-Identifier: AGPL-3.0-only
// 游戏内统一面板（覆盖层）的**行为**断言：真挂载 OverlayApp.vue，看拖动热区、
// 主题跟随与面板底色，而不是读 .vue/.css 源码找字符串。
//
// 取代 tests/launch/test_overlay_window_move.py 里的四条源码断言：
//   * test_drag_zone_covers_whole_panel（模板里有 @mousedown="startDrag" 与 closest(...)）
//   * test_panel_does_not_paint_its_own_opaque_background（overlay.css 里没有某串 rgba）
//   * test_theme_is_set_on_document_element / test_theme_attribute_is_not_pinned_on_body 的
//     "面板跟随管理器"那一半（overlay.html 的体积断言见 overlay-entry.test.js）
import { readFileSync } from "node:fs";
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const readFrontend = (rel) => readFileSync(new URL("../" + rel, import.meta.url), "utf-8");

const h = vi.hoisted(() => ({ calls: [], replies: {} }));

vi.mock("../src/overlay/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    h.calls.push([method, ...args]);
    const reply = h.replies[method];
    return typeof reply === "function" ? reply(...args) : reply;
  }),
  ready: () => true,
  waitReady: async () => true,
}));

import OverlayApp from "../src/overlay/OverlayApp.vue";

const flush = async (rounds = 20) => {
  for (let i = 0; i < rounds; i += 1) await Promise.resolve();
};

const dragCalls = () => h.calls.filter(([method]) => method === "panel_drag").length;

let wrapper = null;

const mountPanel = async (status = {}, groups = []) => {
  h.replies.bootstrap = {
    ok: true,
    status: {
      game_running: true, reload_busy: false, hotkey: "Ctrl+Alt+F9",
      intro_pending: false, theme: "light", theme_accent: "blue", ...status,
    },
    groups,
  };
  wrapper = mount(OverlayApp, { attachTo: document.body });
  await flush();
  await wrapper.vm.$nextTick();
  await flush();
  return wrapper;
};

beforeEach(() => {
  h.calls.length = 0;
  h.replies = {};
  document.documentElement.removeAttribute("data-theme");
  document.documentElement.removeAttribute("data-theme-accent");
  document.body.removeAttribute("data-theme");
  document.body.removeAttribute("data-theme-accent");
});

afterEach(() => {
  if (wrapper) wrapper.unmount();
  wrapper = null;
  vi.useRealTimers();
});

describe("主题跟随管理器（2026-11-29「浅色时文字也是白的」）", () => {
  it("主题属性只设在 <html> 上，body 上不留一份（否则会压过浅色变量）", async () => {
    await mountPanel({ theme: "light", theme_accent: "violet" });

    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
    expect(document.documentElement.getAttribute("data-theme-accent")).toBe("violet");
    expect(document.body.hasAttribute("data-theme")).toBe(false);
    expect(document.body.hasAttribute("data-theme-accent")).toBe(false);
  });

  it("管理器换了主题，面板下一次状态轮询就跟上，并把选择记进 localStorage", async () => {
    vi.useFakeTimers();
    await mountPanel({ theme: "light", theme_accent: "blue" });
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");

    h.replies.status = {
      game_running: true, reload_busy: false, hotkey: "Ctrl+Alt+F9",
      theme: "dark", theme_accent: "emerald", open_seq: 0,   // 呼出序号没变 ⇒ 不重读动作清单
    };
    await vi.advanceTimersByTimeAsync(1500);
    await flush();

    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(document.documentElement.getAttribute("data-theme-accent")).toBe("emerald");
    expect(localStorage.getItem("mc-theme")).toBe("dark");
    expect(localStorage.getItem("mc-theme-accent")).toBe("emerald");
  });
});

describe("整块面板都能拖（2026-11-29「统一管理器还是不能移动」）", () => {
  it("按住面板空白处就交给后端拖动（整块面板都算拖区）", async () => {
    await mountPanel();
    await wrapper.trigger("mousedown");
    expect(dragCalls()).toBe(1);
  });

  it("标题栏同样能拖，而且一次按下只发一次 panel_drag", async () => {
    await mountPanel();
    await wrapper.find(".ov-head").trigger("mousedown");
    // 2026-12-06 修：标题栏原先自己也绑了 startDrag，加上冒泡到整块面板 ⇒ 一次按下发两次
    // panel_drag（后端各当一次"开始拖动"）。现在只绑根节点，这里钉"恰好一次"。
    expect(dragCalls()).toBe(1);
  });

  it("按钮和滚动区不触发拖动：按钮照常点、列表照常滚", async () => {
    await mountPanel();

    await wrapper.find(".ov-icon").trigger("mousedown");
    await wrapper.find(".ov-reload").trigger("mousedown");
    await wrapper.find(".ov-body").trigger("mousedown");

    expect(dragCalls()).toBe(0);
  });

  it("只在左键上拖：右键按下不拖窗口（面板不抢系统菜单）", async () => {
    await mountPanel();
    await wrapper.trigger("mousedown", { button: 2 });
    expect(dragCalls()).toBe(0);
  });
});

describe("面板底色", () => {
  let style;
  beforeEach(() => {
    style = document.createElement("style");
    style.textContent = readFrontend("src/overlay/overlay.css");
    document.head.appendChild(style);
  });
  afterEach(() => style.remove());

  it("面板自己不叠不透明底：透明度由窗口层统一压（页面里再叠只会混成灰雾）", async () => {
    await mountPanel();
    const root = wrapper.find(".ov").element;
    const computed = window.getComputedStyle(root);

    // 先确认这份样式表真的生效了（不然下面的"透明"是空断言）
    expect(computed.borderRadius).toBe("20px");
    expect(computed.backgroundColor).toBe("rgba(0, 0, 0, 0)");
  });
});