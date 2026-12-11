// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页 / 辅助页的**行为**断言：点哪里会发什么调用、状态怎么迁（不测文案）。
//
// 取代"源码里有没有这行字"那类断言：这里真挂载页面，喂桥接返回值，看它调了什么、页面变成了什么样。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  calls: [],
  state: { value: null },
  showModalDialog: vi.fn(async () => true),
  showAlert: vi.fn(async () => true),
  showToast: vi.fn(),
}));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return mocks.state.value;
    if (method === "get_dependency_progress") return { running: false, results: [] };
    if (method === "mod_download_progress") return { items: [], done: true };
    return { ok: true };
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/dialog.js", () => ({
  showModalDialog: mocks.showModalDialog,
  showAlert: mocks.showAlert,
  showToast: mocks.showToast,
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
}));

import DepsPage from "../src/pages/DepsPage.vue";
import AssistPage from "../src/pages/AssistPage.vue";
import { store } from "../src/store.js";

const flush = async () => {
  for (let i = 0; i < 4; i += 1) { await Promise.resolve(); }
};
const calledWith = (method, ...args) =>
  mocks.calls.some((call) => call[0] === method && JSON.stringify(call.slice(1)) === JSON.stringify(args));

const DEPS_STATE = {
  config: {},
  mods: [],
  dependency_report: {
    manifest: {
      dlssnr_40: { display: "DLSS-NR（40 系）", status: "缺失", present: false, optional: true },
      xxmi: { display: "XXMI 启动器", status: "已安装", present: true, version: "3.0", update_available: true, latest: "3.1" },
    },
    required: ["d3d11.dll"],
  },
};

beforeEach(() => {
  mocks.calls.length = 0;
  mocks.showModalDialog.mockReset();
  mocks.showModalDialog.mockImplementation(async () => true);
  mocks.showToast.mockClear();
  store.ready = true;
  store.covers = {};
  store.demoCovers = null;
  store.activeDownloads = 0;
  store.autoStartDeps = false;
  store.tab = "dependencies";
  mocks.state.value = DEPS_STATE;
  store.state = DEPS_STATE;
});

afterEach(() => { vi.useRealTimers(); });

describe("依赖页：入口都通向「下载」页或就地动作", () => {
  it("主按钮「下载并补齐组件」只写标志并切页，不自己起下载", async () => {
    const wrapper = mount(DepsPage);
    await flush();
    const primary = wrapper.find("#dep-update-all-btn");
    expect(primary.exists(), "锚点 dep-update-all-btn 不见了（新手引导会高亮不到）").toBe(true);
    await primary.trigger("click");
    await flush();
    expect(store.tab).toBe("downloads");
    expect(store.autoStartDeps).toBe(true);
    expect(mocks.calls.some((call) => call[0] === "start_full_update")).toBe(false);
    wrapper.unmount();
  });

  it("行内「下载并启用」只装这一条变体；「更新到」确认后跳下载页", async () => {
    const wrapper = mount(DepsPage);
    await flush();
    const variant = wrapper.findAll("button").find((btn) => btn.text() === "下载并启用");
    expect(variant, "变体行少了「下载并启用」").toBeTruthy();
    await variant.trigger("click");
    await flush();
    expect(calledWith("install_dlss5_component", "dlssnr_40", true)).toBe(true);

    store.tab = "dependencies";
    const update = wrapper.findAll("button").find((btn) => btn.text() === "更新到 3.1");
    expect(update, "有新版的行少了「更新到 vX」").toBeTruthy();
    await update.trigger("click");
    await flush();
    expect(mocks.showModalDialog).toHaveBeenCalled();
    expect(store.tab).toBe("downloads");
    expect(store.autoStartDeps).toBe(true);
    wrapper.unmount();
  });
});

describe("依赖页：读不到状态时能给一条重试的路", () => {
  it("get_state 读不到 ⇒ 卡内显示「读取失败 + 重试」，点重试会再读一次", async () => {
    mocks.state.value = null;            // refreshState() 拿不到就返回 null
    const wrapper = mount(DepsPage);
    await flush();
    expect(wrapper.text()).toContain("读取组件状态失败");
    const before = mocks.calls.filter((call) => call[0] === "get_state").length;
    const retry = wrapper.findAll("button").find((btn) => btn.text() === "重试");
    expect(retry, "出错态没有「重试」按钮 —— 用户只能重启程序").toBeTruthy();
    await retry.trigger("click");
    await flush();
    expect(mocks.calls.filter((call) => call[0] === "get_state").length).toBeGreaterThan(before);
    wrapper.unmount();
  });
});

describe("辅助页：开关与壁纸互斥", () => {
  const ASSIST_STATE = {
    config: { selected_mods: ["w1"] },
    mods: [
      { id: "w1", name: "壁纸一", kind: "assist", group: "加载页与壁纸", path: "C:\\lib\\w1" },
      { id: "w2", name: "壁纸二", kind: "assist", group: "加载页与壁纸", path: "C:\\lib\\w2" },
    ],
  };

  it("开第二张壁纸：save_config 只发新的那一个，并提示「已自动关掉」", async () => {
    mocks.state.value = ASSIST_STATE;
    store.state = ASSIST_STATE;
    store.config = ASSIST_STATE.config;
    const wrapper = mount(AssistPage, { global: { stubs: { CharacterAssignDialog: true } } });
    await flush();
    // 壁纸大卡的类名随设计稿改名（.mod-card → .assist-wallpaper-card，见 design-ref/pages/deps/README.md）
    const tiles = wrapper.findAll(".assist-wallpaper-card");
    expect(tiles.length).toBe(2);
    await tiles[1].trigger("click");
    await flush();

    expect(calledWith("save_config", { selected_mods: ["w2"] })).toBe(true);
    expect(mocks.showToast).toHaveBeenCalled();
    expect(String(mocks.showToast.mock.calls[0][0])).toContain("壁纸是互斥的");
    // 界面立刻反映：被关掉的那张不再选中（真源写回 store）
    expect(store.state.config.selected_mods).toEqual(["w2"]);
    wrapper.unmount();
  });
});