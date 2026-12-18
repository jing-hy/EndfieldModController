// SPDX-License-Identifier: AGPL-3.0-only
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
  showToast: vi.fn(),
  showAlert: vi.fn(async () => true),
  showModalDialog: vi.fn(async () => true),
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
  showConfirm: vi.fn(async () => true),
}));

import LaunchPage from "../src/pages/LaunchPage.vue";
import ModCard from "../src/components/modlib/ModCard.vue";
import { showModalDialog } from "../src/lib/dialog.js";
import { visibleSwitches, isSwitchLocked } from "../src/domain/launch.ts";
import { store } from "../src/store.js";
import { loadSettings } from "../src/lib/settings.js";

function mountLaunch(edition = "full", effOn = true, extraState = {}) {
  const config = {
    reshade_disabled: true,
    dlss5_addon_enabled: false,
    firstperson_addon_enabled: false,
    panel_enabled: false,
    hotkey_takeover: false,
    efmi_injection: true,
    eff_injection: effOn,
    secondary_motion_injection: false,
    poser_injection: false,
    selected_mods: [],
    ...(extraState.config || {}),
  };
  bridge.handler = (method, args) => {
    if (method === "eff_install") return { ok: true };
    if (method === "set_eff_enabled") {
      config.eff_injection = !!args[0];
      return { ok: true, config: { ...config } };
    }
    if (method === "save_config" && args[0] && typeof args[0] === "object") {
      Object.assign(config, args[0]);
      return { ok: true, config: { ...config } };
    }
    if (method === "get_state") return { config: { ...config }, edition, ...extraState.state };
    if (method === "game_running") return { running: false };
    if (method === "launch_risks") return { conflicts: [], crash_risk: null };
    if (method === "launch_alerts") return { alerts: [] };
    if (method === "first_run_state") return { missing_required: ["EFF"] };
    return {};
  };
  store.state = { config: { ...config }, edition, ...(extraState.state || {}) };
  loadSettings();
  return { wrapper: mount(LaunchPage), config };
}

beforeEach(() => {
  bridge.calls = [];
  bridge.handler = null;
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("EFF 启动页开关", () => {
  it("完整版与轻量版都展示 EFF 开关，且不受 ReShade 总闸锁定，并写明部分 Mod 依赖 EFF", () => {
    for (const ed of ["full", "lite"]) {
      const spec = visibleSwitches(ed).find((item) => item.key === "eff_injection");
      expect(spec).toBeTruthy();
      expect(spec.desc).toContain("部分 Mod 依赖 EFF");
      expect(isSwitchLocked({ reshade_disabled: true }, spec)).toBe(false);
    }
  });

  it("Mod 卡片对 requires_eff 的 Mod 显示「需要 EFF」标签", () => {
    const withEff = mount(ModCard, {
      props: { mod: { id: "m1", name: "小刻_EFF", requires_eff: true, char_confidence: "high", group: "刻俄柏" } },
    });
    expect(withEff.text()).toContain("需要 EFF");

    const plain = mount(ModCard, {
      props: { mod: { id: "m2", name: "普通服装", requires_eff: false, char_confidence: "high", group: "刻俄柏" } },
    });
    expect(plain.text()).not.toContain("需要 EFF");
  });

  it("勾选了需要 EFF 的 Mod 但未开启 EFF 时，点一键启动先弹窗提示", async () => {
    showModalDialog.mockReset();
    showModalDialog.mockResolvedValueOnce(false);
    const { wrapper } = mountLaunch("lite", false, {
      config: { selected_mods: ["eff-1"] },
      state: { mods: [{ id: "eff-1", name: "小刻女仆_EFF", requires_eff: true }] },
    });
    await flushPromises();

    await wrapper.find("button.btn-primary").trigger("click");
    await flushPromises();
    expect(showModalDialog).toHaveBeenCalledTimes(1);
    expect(showModalDialog.mock.calls[0][0].title).toBe("已勾选需要 EFF 的 Mod");
    expect(showModalDialog.mock.calls[0][0].message).toContain("小刻女仆_EFF");
    expect(bridge.calls.some(([m]) => m === "launch_game")).toBe(false);
  });

  it("点击 EFF 开关：关闭调 set_eff_enabled(false)，开启先 eff_install 再 set_eff_enabled(true)", async () => {
    const { wrapper } = mountLaunch("lite", true);
    await flushPromises();

    const row = wrapper.find('[data-switch-key="eff_injection"]');
    expect(row.exists()).toBe(true);
    await row.trigger("click");
    await flushPromises();
    expect(bridge.calls.some(([m, v]) => m === "set_eff_enabled" && v === false)).toBe(true);

    bridge.calls = [];
    await row.trigger("click");
    await flushPromises();
    const methods = bridge.calls.map(([m]) => m);
    expect(methods).toContain("eff_install");
    expect(methods).toContain("set_eff_enabled");
    expect(methods.indexOf("eff_install")).toBeLessThan(methods.indexOf("set_eff_enabled"));
  });
});
