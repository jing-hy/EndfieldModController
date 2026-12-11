// SPDX-License-Identifier: AGPL-3.0-only
// 本机无障碍 / 自动化通道「前端那一半」的**行为**断言（2026-11-17 用户要求）。
//
// 取代 tests/misc/test_ui_automation.py 里 test_frontend_half_is_wired 的源码文本断言
// （"uiAutomation.js 里要有 startUiAutomation / window.__mcUi / ui_automation_poll"、
//   "main.js 里要有 startUiAutomation()"、"App.vue 里要有 data-mc-current-tab / tab:"）。
// 这里改成：真的启动通道、真的在 DOM 上点/填/滚，看回报给后端的是什么 ——
// 只断言状态（DOM/元素状态）、后端调用与回传的数据，不逐字钉中文文案。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async () => ({})),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", () => ({ loadSettings: vi.fn(async () => ({})), saveSettings: vi.fn() }));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));
vi.mock("../src/lib/dialog.js", () => ({ showModalDialog: vi.fn(), showToast: vi.fn() }));

import App from "../src/App.vue";
import { setBridgePort } from "../src/lib/bridge/index";
import { startUiAutomation, stopUiAutomation } from "../src/lib/uiAutomation.js";
import { store } from "../src/store.js";

// jsdom 不做布局：getClientRects() 一律返回空 ⇒ isVisible() 会把所有元素当成不可见。
// 这里补一个"每个元素都占 10x10"的桩，让快照逻辑跑在真实（而非空）的可见性判断上；
// 顺带补 window.scrollBy / scrollTo（jsdom 也没实现，会往 stderr 打 Not implemented）。
let restoreLayout = null;
const installLayout = () => {
  const proto = window.Element.prototype;
  const originalRects = proto.getClientRects;
  const originalScrollBy = window.scrollBy;
  const originalScrollTo = window.scrollTo;
  const scrolledBy = [];
  proto.getClientRects = function getClientRects() { return [{ width: 10, height: 10 }]; };
  window.scrollBy = (x, y) => { scrolledBy.push([x, y]); };
  window.scrollTo = () => {};
  restoreLayout = () => {
    proto.getClientRects = originalRects;
    window.scrollBy = originalScrollBy;
    window.scrollTo = originalScrollTo;
  };
  return scrolledBy;
};

/** 启动通道并立刻停掉轮询计时器：只拿 window.__mcUi 的手动入口用。 */
const grabUi = () => {
  startUiAutomation();
  const ui = window.__mcUi;
  stopUiAutomation();
  return ui;
};

const flush = async (rounds = 20) => {
  for (let i = 0; i < rounds; i += 1) await Promise.resolve();
};

/**
 * 注入一个假端口（2026-12-11 起代码只经桥接端口说话，不再直接摸 window.pywebview）。
 * `impl` 收到 (method, args)，返回值就是后端的返回值。
 */
const installPort = (impl) => {
  const port = {
    live: true,
    ready: () => true,
    waitReady: async () => true,
    invoke: vi.fn(async (method, args) => impl(method, args)),
    reportError: () => {},
  };
  setBridgePort(port);
  return port;
};

beforeEach(() => {
  installLayout();
  document.body.innerHTML = "";
});

afterEach(() => {
  stopUiAutomation();
  setBridgePort(null);
  vi.useRealTimers();
  if (restoreLayout) restoreLayout();
  restoreLayout = null;
  document.body.innerHTML = "";
  store.tab = "library";
});

describe("通道入口", () => {
  it("启动后挂上 window.__mcUi（版本/间隔/入口都在）；重复启动不叠轮询，stop 之后不再打后端", async () => {
    const ui = grabUi();
    expect(ui).toMatchObject({ version: 1, pollMs: 300 });
    expect(typeof ui.snapshot).toBe("function");
    expect(typeof ui.act).toBe("function");

    vi.useFakeTimers();
    const poll = vi.fn(async () => ({ commands: [] }));
    installPort((method) => (method === "ui_automation_poll" ? poll() : {}));
    startUiAutomation();
    startUiAutomation();
    await vi.advanceTimersByTimeAsync(300);
    expect(poll).toHaveBeenCalledTimes(1);      // 两次启动只留一条轮询
    stopUiAutomation();
    await vi.advanceTimersByTimeAsync(2000);
    expect(poll).toHaveBeenCalledTimes(1);      // 停掉之后不再打后端
  });
});

describe("快照（GET /state 的那份数据）", () => {
  it("回报当前页签与可交互元素：id 走 data-mc-id/#id，不可见的不进快照，停用的标 disabled", () => {
    document.body.innerHTML = [
      '<div data-mc-current-tab="library">',
      '  <button data-mc-id="tab:settings" aria-label="auto-update">设置</button>',
      '  <input id="q" type="checkbox" aria-checked="true" />',
      '  <button style="display: none">hidden</button>',
      '  <button aria-disabled="true">locked</button>',
      "</div>",
    ].join("");
    const snapshot = grabUi().snapshot();

    expect(snapshot.ok).toBe(true);
    expect(snapshot.tab).toBe("library");
    // 隐藏的那个不在；其余三个都在
    expect(snapshot.count).toBe(3);
    const [tabButton, checkbox, locked] = snapshot.elements;
    expect(tabButton.id).toBe('[data-mc-id="tab:settings"]');
    expect(tabButton.role).toBe("button");
    expect(tabButton.disabled).toBe(false);
    expect(tabButton.label).toBe("auto-update");      // 取的是 aria-label（渠道读的属性）
    expect(checkbox).toMatchObject({ id: "#q", role: "checkbox", checked: true });
    expect(locked.disabled).toBe(true);
    expect(snapshot.viewport.width).toBeGreaterThan(0);

    // 没有 data-mc-current-tab 时页签回报空串（不是 undefined）
    document.body.innerHTML = "<button>btn</button>";
    const untagged = grabUi().snapshot();
    expect(untagged.tab).toBe("");
    expect(untagged.count).toBe(1);
  });
});

describe("动作（POST /act 的那一半）", () => {
  it("click / focus 真作用到元素上，并回报是哪个元素", () => {
    let clicks = 0;
    document.body.innerHTML = '<button id="b" data-mc-id="tab:downloads">下载</button>';
    const el = document.querySelector("#b");
    el.addEventListener("click", () => { clicks += 1; });
    const ui = grabUi();

    const clicked = ui.act('[data-mc-id="tab:downloads"]', "click");
    expect(clicks).toBe(1);
    expect(clicked).toMatchObject({ ok: true, action: "click" });
    expect(clicked.element.id).toBe('[data-mc-id="tab:downloads"]');

    expect(ui.act("#b", "focus").ok).toBe(true);
    expect(document.activeElement).toBe(el);
  });

  it("value 写入值并触发 input + change（受控组件靠这两个事件才认账）", () => {
    const events = [];
    document.body.innerHTML = '<input id="name" value="" />';
    const input = document.querySelector("input");
    input.addEventListener("input", () => events.push(["input", input.value]));
    input.addEventListener("change", () => events.push(["change", input.value]));

    const result = grabUi().act("#name", "value", "next-name");

    expect(input.value).toBe("next-name");
    expect(events).toEqual([["input", "next-name"], ["change", "next-name"]]);
    expect(result).toMatchObject({ ok: true, action: "value" });
  });

  it("toggle / set 按当前状态决定要不要点（多点多一下就反了）", () => {
    document.body.innerHTML = '<input id="sw" type="checkbox" />';
    const input = document.querySelector("input");
    let clicks = 0;
    input.addEventListener("click", () => { clicks += 1; });
    const ui = grabUi();

    expect(ui.act("#sw", "toggle")).toMatchObject({ ok: true, changed: true });
    expect(clicks).toBe(1);
    expect(ui.act("#sw", "toggle").changed).toBe(true);
    expect(clicks).toBe(2);
    // 已经是指定值 ⇒ 不点
    expect(ui.act("#sw", "set", false).changed).toBe(false);
    expect(clicks).toBe(2);
  });

  it("边界：找不到元素/不认识的动作都回报 ok:false 且不误点；scroll-by 空 id 也真滚了", () => {
    const scrolledBy = installLayout();
    document.body.innerHTML = '<button id="b">btn</button>';
    let clicks = 0;
    document.querySelector("#b").addEventListener("click", () => { clicks += 1; });
    const ui = grabUi();

    expect(ui.act("#missing", "click").ok).toBe(false);
    expect(ui.act("#b", "wiggle").ok).toBe(false);
    expect(clicks).toBe(0);

    expect(ui.act("", "scroll-by", 120)).toMatchObject({ ok: true, action: "scroll-by" });
    expect(scrolledBy).toEqual([[0, 120]]);
  });
});

describe("前后端闭环（后端排队 → 前端取走执行 → 回传结果）", () => {
  it("取到命令就执行并把结果 JSON 回传；act 命令的 payload 会被真实执行", async () => {
    vi.useFakeTimers();
    document.body.innerHTML = [
      '<div data-mc-current-tab="launch">',
      '  <button data-mc-id="tab:settings">设置</button>',
      "</div>",
    ].join("");
    let clicks = 0;
    document.querySelector("button").addEventListener("click", () => { clicks += 1; });
    const results = [];
    const port = installPort(async (method, args) => {
      if (method === "ui_automation_poll") {
        return {
          commands: [
            { id: "c1", kind: "snapshot", payload: {} },
            { id: "c2", kind: "act", payload: { id: '[data-mc-id="tab:settings"]', action: "click" } },
          ],
        };
      }
      if (method === "ui_automation_result") {
        results.push([args[0], JSON.parse(String(args[1]))]);
        return {};
      }
      return {};
    });

    startUiAutomation();
    await vi.advanceTimersByTimeAsync(300);

    expect(port.invoke.mock.calls.filter(([m]) => m === "ui_automation_poll")).toHaveLength(1);
    expect(results.map(([id]) => id)).toEqual(["c1", "c2"]);
    expect(results[0][1]).toMatchObject({ ok: true, tab: "launch" });
    expect(results[0][1].elements[0].id).toBe('[data-mc-id="tab:settings"]');
    expect(results[1][1]).toMatchObject({ ok: true, action: "click" });
    expect(clicks).toBe(1);
  });

  it("不认识的指令回传 ok:false；桥抛错/回传失败都不中断后续轮询", async () => {
    vi.useFakeTimers();
    const results = [];
    let fail = true;
    let pollCount = 0;
    installPort(async (method, args) => {
      if (method === "ui_automation_poll") {
        pollCount += 1;
        if (fail) throw new Error("bridge gone");
        return { commands: [{ id: "c3", kind: "teleport", payload: {} }] };
      }
      if (method === "ui_automation_result") {
        results.push(JSON.parse(String(args[1])));
        throw new Error("timeout");       // 后端已超时：回传失败
      }
      return {};
    });

    startUiAutomation();
    await vi.advanceTimersByTimeAsync(300);      // 这一轮桥抛错
    fail = false;
    await vi.advanceTimersByTimeAsync(300);      // 下一轮照旧
    await vi.advanceTimersByTimeAsync(300);      // 回传失败也不影响再下一轮

    expect(pollCount).toBe(3);
    // 每轮都如实回传"不认识的指令"，且 ok 一律是 false（不能当成功）
    expect(results.map((payload) => payload.ok)).toEqual([false, false]);
  });
});

// 「App.vue 里要有 data-mc-current-tab / tab:」—— 改成：挂上真实界面，看通道读到什么。
const STUBS = {
  UpdateBadge: true, DialogHost: true, OnboardingTour: true, CharacterPickerDialog: true,
  ToastHost: true, SettingsDialog: true, ModLibraryPage: true, AssistPage: true, StorePage: true,
  DownloadsPage: true, DepsPage: true, LaunchPage: true, UiPreviewPage: true,
};

describe("界面上的自动化锚点（App.vue）", () => {
  it("通道能按 data-mc-id 点名页签并真的切页：快照的 tab 跟着 store.tab 变", async () => {
    store.tab = "library";
    const wrapper = mount(App, { global: { stubs: STUBS }, attachTo: document.body });
    await wrapper.vm.$nextTick();
    const ui = grabUi();

    const before = ui.snapshot();
    expect(before.tab).toBe("library");
    const ids = before.elements.map((el) => el.id);
    for (const tab of ["library", "assist", "store", "downloads", "dependencies", "launch"]) {
      expect(ids).toContain('[data-mc-id="tab:' + tab + '"]');
    }

    expect(ui.act('[data-mc-id="tab:launch"]', "click").ok).toBe(true);
    await wrapper.vm.$nextTick();
    await flush();

    expect(store.tab).toBe("launch");
    expect(ui.snapshot().tab).toBe("launch");
    wrapper.unmount();
  });
});