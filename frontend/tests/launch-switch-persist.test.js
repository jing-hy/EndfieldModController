// SPDX-License-Identifier: AGPL-3.0-only
// 启动页开关「点了会不会弹回去」的**行为**断言。
//
// 取代 tests/config/test_switch_persist_roundtrip.py 里读 LaunchPage.vue 源码的那条断言
// （原断言是页面里必须有 sw.k in r.config —— 只证明判据字面存在，证明不了「后端回传的配置
//  真的会被采信、下次整份重灌也不会把它覆盖回旧值」）。
//
// 这里真挂载 LaunchPage.vue，并配一个**有记忆的假后端**（set_* 会把值落盘，get_state 读出
// 落盘后的配置），驱动真实点击路径：
//   ① 拨开关 → 发给后端的方法与参数对不对；
//   ② 后端回传 config（= 你的选择已落盘）⇒ 界面以后端为准，后台整份刷新也不弹回；
//   ③ 后端根本没动手（ok:false 且没 config）⇒ 开关回滚 + 弹窗；
//   ④ 做了但没做全（ok:false 但有 config）⇒ 保持用户点的样子（那才是「关不掉」的反面）。
//
// 该 pytest 文件另外两条是**真调后端入口**的返回值断言（不读源码），留在原 pytest。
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
const dialogs = vi.hoisted(() => ({ alerts: [] }));
vi.mock("../src/lib/dialog.js", () => ({
  showToast: vi.fn(),
  showAlert: vi.fn(async (...args) => { dialogs.alerts.push(args); return true; }),
  showModalDialog: vi.fn(async () => true), showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(), showConfirm: vi.fn(async () => true),
}));

import LaunchPage from "../src/pages/LaunchPage.vue";
import { store } from "../src/store.js";
import { loadSettings } from "../src/lib/settings.js";

const CONFIG = () => ({
  reshade_disabled: false,
  dlss5_addon_enabled: false,
  firstperson_addon_enabled: false,
  panel_enabled: false,
  hotkey_takeover: false,
  efmi_injection: true,
  secondary_motion_injection: false,
  poser_injection: false,
});

// 页面里的开关顺序：总闸 / DLSS5 / 第一人称 / 面板 / 锁键 / 皮肤 / 乳摇 / 摆姿
const MASTER_INDEX = 0;
const DLSS5_INDEX = 1;
const FIRSTPERSON_INDEX = 2;

// 有记忆的假后端：set_* 落盘、get_state 读落盘后的配置（真实后端就是这样）。
function installBackend(overrides = {}) {
  const config = CONFIG();
  bridge.handler = (method, args) => {
    if (overrides[method]) return overrides[method](args, config);
    if (method === "get_state") return { config: { ...config }, edition: "full" };
    if (method === "game_running") return { running: false };
    return {};
  };
  return config;
}

function mountPage(config) {
  store.state = { config: { ...config }, edition: "full" };
  loadSettings();
  return mount(LaunchPage);
}

const switchAt = (wrapper, index) => wrapper.findAll(String.raw`[role="switch"]`)[index];
const checked = (sw) => sw.attributes("aria-checked");
const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);

beforeEach(() => {
  bridge.calls = [];
  bridge.handler = null;
  dialogs.alerts = [];
  store.state = { config: {}, edition: "full" };
  loadSettings();
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("拨开关 = 一次真实的后端改动", () => {
  it("点「第一人称」就发 set_component_addon(firstperson, true)", async () => {
    const config = installBackend({
      set_component_addon: (args, state) => {
        state[args[0] === "firstperson" ? "firstperson_addon_enabled" : "dlss5_addon_enabled"] = args[1];
        return { ok: true, config: { ...state } };
      },
    });
    const wrapper = mountPage(config);
    await flushPromises();

    bridge.calls = [];
    await switchAt(wrapper, FIRSTPERSON_INDEX).trigger("click");
    await flushPromises();

    expect(callsOf("set_component_addon")[0]).toEqual(["set_component_addon", "firstperson", true]);
    wrapper.unmount();
  });
});

describe("后端回传 config ⇒ 界面以后端为准，刷新也不会弹回", () => {
  // 原用例：test_frontend_reads_the_returned_config（「关了开关过一会又自己打开」的正面对照）
  it("落盘后界面显示开启，后台整份刷新（get_state + loadSettings）之后仍然开启", async () => {
    const config = installBackend({
      set_component_addon: (args, state) => {
        state.firstperson_addon_enabled = args[1];
        return { ok: true, config: { firstperson_addon_enabled: args[1] } };
      },
    });
    const wrapper = mountPage(config);
    await flushPromises();

    await switchAt(wrapper, FIRSTPERSON_INDEX).trigger("click");
    await flushPromises();
    expect(checked(switchAt(wrapper, FIRSTPERSON_INDEX))).toBe("true");

    // 后台刷新会把 store.state.config 整份重灌进 settings —— 这条链路不许把刚改的值弹回去
    expect(store.state.config.firstperson_addon_enabled).toBe(true);
    loadSettings();
    await flushPromises();
    expect(checked(switchAt(wrapper, FIRSTPERSON_INDEX))).toBe("true");
    wrapper.unmount();
  });

  it("后端把开关落成了别的值（用户点开、后端存成关）⇒ 界面跟后端，不跟用户那一下", async () => {
    const config = installBackend({
      set_component_addon: () => ({ ok: true, config: { firstperson_addon_enabled: false } }),
    });
    const wrapper = mountPage(config);
    await flushPromises();

    await switchAt(wrapper, FIRSTPERSON_INDEX).trigger("click");
    await flushPromises();

    expect(checked(switchAt(wrapper, FIRSTPERSON_INDEX))).toBe("false");
    expect(store.state.config.firstperson_addon_enabled).toBe(false);
    wrapper.unmount();
  });

  it("总闸走同一条链路：set_reshade_disabled 落盘后界面同步", async () => {
    const config = installBackend({
      set_reshade_disabled: (args, state) => {
        state.reshade_disabled = args[0];
        return { ok: true, config: { reshade_disabled: args[0] } };
      },
    });
    const wrapper = mountPage(config);
    await flushPromises();

    await switchAt(wrapper, MASTER_INDEX).trigger("click");
    await flushPromises();

    expect(callsOf("set_reshade_disabled")[0]).toEqual(["set_reshade_disabled", true]);
    expect(checked(switchAt(wrapper, MASTER_INDEX))).toBe("true");
    expect(store.state.config.reshade_disabled).toBe(true);
    wrapper.unmount();
  });
});

describe("后端没做成 / 做了一半，界面怎么表现", () => {
  it("后端根本没动手（ok:false 且没有 config）⇒ 开关回滚 + 弹窗说明", async () => {
    const config = installBackend({
      set_component_addon: () => ({ ok: false, message: "本机不支持" }),
    });
    const wrapper = mountPage(config);
    await flushPromises();

    await switchAt(wrapper, DLSS5_INDEX).trigger("click");
    await flushPromises();

    expect(checked(switchAt(wrapper, DLSS5_INDEX))).toBe("false");   // 弹回原样
    expect(dialogs.alerts.length).toBe(1);                           // 而且说了为什么
    wrapper.unmount();
  });

  it("做了但有遗留问题（ok:false 但有 config）⇒ 保持用户点的样子，只弹提示", async () => {
    const config = installBackend({
      set_component_addon: (args, state) => {
        state.firstperson_addon_enabled = args[1];
        return { ok: false, config: { firstperson_addon_enabled: args[1] }, warnings: ["游戏正在运行"] };
      },
    });
    const wrapper = mountPage(config);
    await flushPromises();

    await switchAt(wrapper, FIRSTPERSON_INDEX).trigger("click");
    await flushPromises();

    expect(checked(switchAt(wrapper, FIRSTPERSON_INDEX))).toBe("true");  // 不自己弹回去
    expect(dialogs.alerts.length).toBe(1);
    wrapper.unmount();
  });
});
