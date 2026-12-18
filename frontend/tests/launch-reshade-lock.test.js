// SPDX-License-Identifier: AGPL-3.0-only
// 启动页「禁用所有 ReShade 注入」总闸的**行为**断言。
//
// 取代 tests/reshade-dlss/test_reshade_disabled_master_switch.py 里读 LaunchPage.vue
// 源码的四条断言（"总闸必须排在 SWITCHES 第一个"、"依赖开关必须挂 reshadeLocked(...)"、
//  "文案必须写明所有受影响的功能"、"面板与锁键必须相邻"）。
//
// 这里真挂载 LaunchPage.vue，只断言用户能感知的三件事：
//   ① 总闸开着时，依赖 ReShade 的那几个开关**点不开**（DOM 上是 disabled，点了也不发请求）；
//   ② 总闸排在第一位（第一个开关点下去 = set_reshade_disabled）；
//   ③ 轻量版（lite）不显示 ReShade 那一组，但「统一面板 / Mod 快捷键锁定」两版都有。
//
// ⚠️ 原文案断言（"详情里必须写出 禁用所有 ReShade 注入 / 大幅提升账号安全性…"）
//    按现行测试规范（不逐字断言界面文案）**删除**，改由 ① 的联动行为保证同一件事。
//    后端那一半（总闸压过其它开关、被拒时不写配置、净化游戏目录等）留在原 pytest 文件。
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
  showModalDialog: vi.fn(async () => true), showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(), showConfirm: vi.fn(async () => true),
}));

import LaunchPage from "../src/pages/LaunchPage.vue";
import { store } from "../src/store.js";
import { loadSettings } from "../src/lib/settings.js";

const FULL_CONFIG = () => ({
  reshade_disabled: false,
  dlss5_addon_enabled: true,
  firstperson_addon_enabled: true,
  panel_enabled: true,
  hotkey_takeover: true,
  efmi_injection: true,
  secondary_motion_injection: true,
  poser_injection: true,
});

// 挂载前把"后端 get_state 的配置"灌进 store，页面就按它渲染开关。
function mountWith({ config, edition = "full" }) {
  store.state = { config, edition };
  loadSettings();
  return mount(LaunchPage);
}

const switches = (wrapper) => wrapper.findAll('[role="switch"]');
const disabledSwitches = (wrapper) => switches(wrapper).filter((sw) => sw.attributes("disabled") !== undefined);
const calledMethods = () => bridge.calls.map((row) => row[0]);

async function clickAll(wrapper) {
  for (const sw of switches(wrapper)) await sw.trigger("click");
  await flushPromises();
}

beforeEach(() => {
  bridge.calls = [];
  bridge.handler = null;
  store.state = { config: {}, edition: "full" };
  loadSettings();
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("总闸开着 ⇒ 依赖 ReShade 的开关点不开", () => {
  // 原用例：test_frontend_locks_the_dependents_while_master_is_on
  it("总闸开着：DLSS5 / 第一人称是 disabled，面板与快捷键锁定不受影响", async () => {
    const config = { ...FULL_CONFIG(), reshade_disabled: true };
    const wrapper = mountWith({ config });
    await flushPromises();

    // 依赖 ReShade 的两个插件开关被灰掉（用户在界面上看到的就是点不开）
    expect(disabledSwitches(wrapper)).toHaveLength(2);
    // 其余开关（面板 / 锁键 / 皮肤 Mod / EFF / 乳摇 / 摆姿 …）仍然可点
    expect(switches(wrapper).length - disabledSwitches(wrapper).length).toBe(7);
    wrapper.unmount();
  });

  // 原用例：test_frontend_locks_the_dependents_while_master_is_on（"锁键不该被总闸灰掉"）
  it("总闸关着：一个开关都不 grey 掉", async () => {
    const wrapper = mountWith({ config: FULL_CONFIG() });
    await flushPromises();
    expect(disabledSwitches(wrapper)).toHaveLength(0);
    wrapper.unmount();
  });

  it("点被锁住的开关不会发任何后端调用（不是点了没反应，是根本点不动）", async () => {
    const config = { ...FULL_CONFIG(), reshade_disabled: true };
    const wrapper = mountWith({ config });
    await flushPromises();

    const locked = disabledSwitches(wrapper);
    const before = bridge.calls.length;
    for (const sw of locked) await sw.trigger("click");
    await flushPromises();

    expect(bridge.calls.length).toBe(before);        // 一次后端调用都没发
    expect(calledMethods()).not.toContain("set_component_addon");
    wrapper.unmount();
  });
});

describe("总闸排在第一位（用户看到的第一行就是它）", () => {
  // 原用例：test_frontend_master_switch_is_the_first_one
  it("第一个开关点下去就是 set_reshade_disabled", async () => {
    const wrapper = mountWith({ config: FULL_CONFIG() });
    await flushPromises();

    bridge.calls = [];                       // 忽略挂载时的状态查询，只看这次点击
    await switches(wrapper)[0].trigger("click");
    await flushPromises();

    expect(bridge.calls[0]).toEqual(["set_reshade_disabled", true]);
    wrapper.unmount();
  });
});

describe("轻量版（lite）不显示 ReShade 那一组，但面板与锁键两版都有", () => {
  // 原用例：test_frontend_panel_and_lock_sit_together_and_ship_in_both_editions
  it("lite 下没有 ReShade 相关的后端调用，但面板与锁键照样能改", async () => {
    const wrapper = mountWith({ config: FULL_CONFIG(), edition: "lite" });
    await flushPromises();

    await clickAll(wrapper);

    const methods = calledMethods();
    expect(methods).not.toContain("set_reshade_disabled");
    expect(methods).not.toContain("set_component_addon");
    expect(methods).toContain("set_panel_enabled");
    expect(methods).toContain("set_hotkey_takeover");
    wrapper.unmount();
  });

  // 原用例：test_frontend_panel_and_lock_sit_together_and_ship_in_both_editions（"两版都有"）
  it("full 版比 lite 版多出 ReShade 那一组的开关", async () => {
    const full = mountWith({ config: FULL_CONFIG() });
    await flushPromises();
    const fullCount = switches(full).length;
    full.unmount();

    const lite = mountWith({ config: FULL_CONFIG(), edition: "lite" });
    await flushPromises();
    const liteCount = switches(lite).length;
    lite.unmount();

    expect(fullCount).toBeGreaterThan(liteCount);
    expect(fullCount - liteCount).toBe(3);      // 总闸 + DLSS5 + 第一人称
  });
});

describe("触摸形变 Mod（EndfieldJiggle）没有自己的注入开关", () => {
  // 原用例：tests/reshade-dlss/test_jiggle_efmi.py::test_launch_page_has_no_switch
  it("点遍启动页所有开关，都不会去改这个 Mod（它是库里的普通辅助 Mod）", async () => {
    const wrapper = mountWith({ config: FULL_CONFIG() });
    await flushPromises();

    await clickAll(wrapper);

    const touched = bridge.calls.filter(([method, ...args]) =>
      method === "set_component_addon" && String(args[0] || "").includes("jiggle"));
    expect(touched).toEqual([]);
    expect(calledMethods().join(",")).not.toMatch(/jiggle/i);
    wrapper.unmount();
  });
});
