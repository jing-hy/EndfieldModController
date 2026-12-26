// SPDX-License-Identifier: AGPL-3.0-only
// 启动页的**行为**断言：点下去发什么调用、状态怎么迁、错了怎么告诉用户。
//
// 与既有两条用例的分工（那两条是契约，必须继续绿）：
//   · launch-switch-persist / launch-reshade-lock —— 开关本身（发什么、回滚、总闸锁）；
//   · 本文件 —— **一键启动/热重载**这条主链路（门禁顺序、失败分支、跳页、日志跟进）。
// 不测文案（不逐字断言界面文字），只测「发了哪些调用、界面/全局状态迁到哪里」。
import { flushPromises, mount } from "@vue/test-utils";
import { nextTick } from "vue";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const bridge = vi.hoisted(() => ({ calls: [] as Array<[string, ...unknown[]]>, handler: null as null | ((m: string, a: unknown[]) => unknown) }));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method: string, ...args: unknown[]) => {
    bridge.calls.push([method, ...args]);
    return bridge.handler ? bridge.handler(method, args) : {};
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));

const dialogs = vi.hoisted(() => ({ modals: [] as unknown[], alerts: [] as unknown[] }));
vi.mock("../src/lib/dialog.js", () => ({
  showToast: vi.fn(),
  showAlert: vi.fn(async (...args: unknown[]) => { dialogs.alerts.push(args); return true; }),
  showModalDialog: vi.fn(async (options: unknown) => { dialogs.modals.push(options); return true; }),
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
  showConfirm: vi.fn(async () => true),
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

/** 默认假后端：状态就绪、没缺组件、没有预警、launch 成功、日志有一行。 */
function installBackend(overrides: Record<string, (args: unknown[]) => unknown> = {}) {
  const config = CONFIG();
  bridge.handler = (method, args) => {
    if (overrides[method]) return overrides[method](args);
    if (method === "get_state") return { config: { ...config }, edition: "full" };
    if (method === "game_running") return { running: false };
    if (method === "antivirus_check") return { detections: [] };
    if (method === "prelaunch_alerts") return { blocking: false, alerts: [] };
    if (method === "prelaunch_risks") return { risky: false };
    if (method === "first_run_state") return { missing_required: [] };
    if (method === "pending_component_updates") return { outdated: [] };
    if (method === "vc_runtime_status") return { missing: [] };
    if (method === "read_launch_log") return { ok: true, text: "[1] 检查注入库\n[2] 重建 Mod 目录" };
    return {};
  };
  return config;
}

function mountPage() {
  store.state = { config: CONFIG(), edition: "full" } as never;
  store.ready = true;
  store.tab = "launch";
  loadSettings();
  return mount(LaunchPage);
}

const called = () => bridge.calls.map((row) => row[0]);
const indexOf = (method: string) => called().indexOf(method);
const launchButton = (wrapper: ReturnType<typeof mountPage>) => wrapper.find("#oneclick-launch-btn");

beforeEach(() => {
  bridge.calls = [];
  bridge.handler = null;
  dialogs.modals = [];
  dialogs.alerts = [];
  store.state = { config: {}, edition: "full" } as never;
  store.ready = false;
  store.autoLaunchPending = false;
  loadSettings();
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

describe("一键启动：先门禁、再 launch、最后跟日志", () => {
  it("点下去会把门禁问完再调 launch，并把日志拉进日志框", async () => {
    let readCount = 0;
    installBackend({
      read_launch_log: () => {
        readCount += 1;
        if (readCount <= 1) return { ok: true, text: "旧日志" };
        return { ok: true, text: "旧日志\n正在重建 Mod 目录…" };
      },
    });
    const wrapper = mountPage();
    await flushPromises();

    bridge.calls = [];
    await launchButton(wrapper).trigger("click");
    await flushPromises();

    const methods = called();
    expect(methods).toContain("launch");
    // 顺序冻结：三段预警在前，launch 在后
    expect(indexOf("prelaunch_alerts")).toBeGreaterThanOrEqual(0);
    expect(indexOf("prelaunch_alerts")).toBeLessThan(indexOf("launch"));
    expect(indexOf("prelaunch_risks")).toBeLessThan(indexOf("launch"));
    expect(methods.lastIndexOf("read_launch_log")).toBeGreaterThan(indexOf("launch"));
    // 日志进了框（不是把 launch() 的返回值 JSON 化）
    expect(wrapper.text()).toContain("重建 Mod 目录");
    wrapper.unmount();
  });

  it("启动期间主按钮禁用（挡住连点），启动完复位", async () => {
    // 让门禁卡住（不 resolve），好在「正在启动…」这个中间态上断言
    let release: (() => void) | null = null;
    installBackend({
      prelaunch_alerts: () => new Promise((resolve) => {
        release = () => resolve({ blocking: false, alerts: [] });
      }),
    });
    const wrapper = mountPage();
    await flushPromises();

    expect(launchButton(wrapper).attributes("disabled")).toBeUndefined();

    await launchButton(wrapper).trigger("click");
    await nextTick();
    expect(launchButton(wrapper).attributes("disabled")).toBeDefined();   // 段 1：正在启动 ⇒ 禁用
    expect(launchButton(wrapper).attributes("aria-busy")).toBe("true");

    // 段 2：处理中再点一次 = 不发第二趟（一次点击 = 一趟启动）
    await launchButton(wrapper).trigger("click");
    expect(release).toBeTypeOf("function");
    release!();
    await flushPromises();

    expect(called().filter((m) => m === "launch")).toHaveLength(1);
    expect(launchButton(wrapper).attributes("disabled")).toBeUndefined(); // 段 3：启动完复位
    wrapper.unmount();
  });

  it("内置组件本地没有 ⇒ 不启动，直接把人送到「下载」页", async () => {
    installBackend({ first_run_state: () => ({ missing_required: ["XXMI Launcher"] }) });
    const wrapper = mountPage();
    await flushPromises();

    await launchButton(wrapper).trigger("click");
    await flushPromises();

    expect(called()).not.toContain("launch");
    expect(store.tab).toBe("downloads");
    expect(store.autoStartDeps).toBe(true);
    wrapper.unmount();
  });

  it("缺系统模块（launch 返回 system_module_missing）⇒ 跳下载页补回并记下「补完继续启动」", async () => {
    installBackend({
      launch: () => ({ ok: false, code: "system_module_missing", missing_modules: ["vulkan-1.dll"] }),
    });
    const wrapper = mountPage();
    await flushPromises();

    await launchButton(wrapper).trigger("click");
    await flushPromises();

    expect(store.tab).toBe("downloads");
    expect(store.resumeLaunchAfterRepair).toBe(true);
    expect(store.autoStartOfficialRepair).toBe(true);
    wrapper.unmount();
  });

  it("launch 抛错 ⇒ 日志里出现失败行、状态行切「失败」，按钮复位", async () => {
    installBackend({ launch: () => { throw new Error("bridge not ready"); } });
    const wrapper = mountPage();
    await flushPromises();

    await launchButton(wrapper).trigger("click");
    await flushPromises();

    expect(wrapper.text()).toContain("启动失败");
    expect(wrapper.find(".badge").text()).toContain("启动失败");
    expect(launchButton(wrapper).attributes("disabled")).toBeUndefined();
    wrapper.unmount();
  });
});

describe("运行日志：按行渲染并着色（长时间盯着看靠它找重点）", () => {
  it("进行中/失败/已就位三类行各自带上对应的语气类", async () => {
    let readCount = 0;
    installBackend({
      read_launch_log: () => {
        readCount += 1;
        // 第一次是启动前基线；启动后才产生本次启动的新日志
        if (readCount <= 1) return { ok: true, text: "上次历史日志" };
        return {
          ok: true,
          text: "上次历史日志\n正在重建 Mod 目录…\n启动失败：XXMI 没起来\n已就位 plugin\\sbm.dll",
        };
      },
    });
    const wrapper = mountPage();
    await flushPromises();

    await launchButton(wrapper).trigger("click");
    await flushPromises();
    await flushPromises();

    // 语气类名照设计稿：log-line + log-line--active / --error / --success
    expect(wrapper.findAll(".log-line")).toHaveLength(3);
    expect(wrapper.find(".log-line--active").exists()).toBe(true);
    expect(wrapper.find(".log-line--error").exists()).toBe(true);
    expect(wrapper.find(".log-line--success").exists()).toBe(true);
    wrapper.unmount();
  });
});

describe("热重载：只在游戏在跑时出现", () => {
  it("游戏在跑 ⇒ 出现热重载按钮，点了发 hot_reload", async () => {
    installBackend({ game_running: () => ({ running: true }) });
    const wrapper = mountPage();
    await flushPromises();
    await flushPromises();

    const hot = wrapper.find("#hot-reload-btn");
    expect(hot.exists()).toBe(true);
    bridge.calls = [];
    await hot.trigger("click");
    await flushPromises();
    expect(called()).toContain("hot_reload");
    wrapper.unmount();
  });

  it("游戏没跑 ⇒ 只有一个满宽的主按钮（没有热重载）", async () => {
    installBackend();
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.find("#hot-reload-btn").exists()).toBe(false);
    wrapper.unmount();
  });
});

describe("启动日志框：空态与清空", () => {
  it("没有日志时给空态，而不是一个空白框", async () => {
    installBackend({ read_launch_log: () => ({ ok: true, text: "" }) });
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.text()).toContain("还没有启动日志");
    wrapper.unmount();
  });

  it("点清空：先确认，确认后调 clear_launch_log", async () => {
    installBackend();
    const wrapper = mountPage();
    await flushPromises();

    const clear = wrapper.findAll("button").find((btn) => btn.text().includes("清空"));
    expect(clear).toBeTruthy();
    bridge.calls = [];
    await clear!.trigger("click");
    await flushPromises();

    expect(dialogs.modals).toHaveLength(1);          // 先弹确认（默认聚焦「保留日志」）
    expect(called()).toContain("clear_launch_log");
    wrapper.unmount();
  });
});
