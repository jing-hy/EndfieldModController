// SPDX-License-Identifier: AGPL-3.0-only
// 「锁定所有路径」（2026-12-13 用户要求）：像「锁定内置 XXMI」那样把路径栏置灰、同时改成默认。
//
// 钉三条行为（不是文案）：
//   ① 没锁时路径栏在、路径框可输入；
//   ② 锁着时**整块路径栏不摆出来**（v-show），「锁定内置 XXMI」那一行置灰点不动；
//   ③ 锁着时界面显示的是**程序算的位置**（后端 path_defaults），不是配置里存的旧值。
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";

const mocks = vi.hoisted(() => ({ calls: [] as Array<[string, ...unknown[]]> }));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method: string, ...args: unknown[]) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return mocks.state;
    if (method === "get_app_info") return { version: "1.2.3", edition: "full" };
    if (method === "debug_info") return { version: "1.2.3", edition_label: "完整版" };
    if (method === "ui_api_status") return { running: false };
    if (method === "get_download_settings") return { lines: [], status: {} };
    return { ok: true };
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/dialog.js", () => ({
  showToast: vi.fn(),
  showAlert: vi.fn(async () => {}),
  showModalDialog: vi.fn(async () => true),
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
}));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));

import SettingsPage from "../src/pages/SettingsPage.vue";
import { applyLang } from "../src/lib/i18n.js";
import { loadSettings, settings } from "../src/lib/settings.js";
import { store } from "../src/store.js";

(mocks as unknown as { state: Record<string, unknown> }).state = {};

const flush = async () => {
  for (let i = 0; i < 6; i += 1) { await Promise.resolve(); await nextTick(); }
};

/** 装一份后端状态：锁着 / 没锁，配置里的中转目录都是那份"外部旧值"。 */
function installState(locked: boolean) {
  const config = {
    use_builtin_runtime: true,
    auto_manage_paths: locked,
    staging_mods_dir: "D:\\EFMI\\Mods",
    library_dir: "library",
  };
  mocks.state = {
    mods: [],
    config,
    data_root: "C:\\emc",
    edition: "full",
    paths_locked: locked,
    locked_path_keys: locked
      ? ["use_builtin_runtime", "reshade_injection", "staging_mods_dir", "library_dir", "xxmi_launcher"]
      : [],
    path_defaults: { staging_mods_dir: "runtime/builtin/XXMI/EFMI/Mods", library_dir: "library" },
  } as never;
  store.state = { ...(mocks.state as object) } as never;
  loadSettings();
}

const mountPage = () => mount(SettingsPage);

beforeEach(() => {
  mocks.calls.length = 0;
  for (const key of Object.keys(settings)) delete (settings as Record<string, unknown>)[key];
  store.settingsSection = "paths";
  applyLang("zh");
});

describe("锁定所有路径", () => {
  it("没锁时「路径」分区在，Mod 库目录可以输入", async () => {
    installState(false);
    const wrapper = mountPage();
    await flush();

    const section = wrapper.find("#settings-section-paths");
    expect(section.exists()).toBe(true);
    expect((section.element as HTMLElement).style.display).not.toBe("none");
    const libraryInput = section.findAll("input").find(
      (input) => (input.element as HTMLInputElement).value === "library",
    );
    expect(libraryInput, "没找到「Mod 库目录」输入框").toBeTruthy();
    expect((libraryInput!.element as HTMLInputElement).disabled).toBe(false);
    wrapper.unmount();
  });

  it("锁着时路径区保持可见，受锁字段置灰，只有「锁定所有路径」开关本身还能拨", async () => {
    installState(true);
    const wrapper = mountPage();
    await flush();

    const section = wrapper.find("#settings-section-paths");
    expect(section.exists()).toBe(true);
    expect((section.element as HTMLElement).style.display).not.toBe("none");

    const libraryInput = section.findAll("input").find(
      (input) => (input.element as HTMLInputElement).value === "library",
    );
    expect(libraryInput, "没找到「Mod 库目录」输入框").toBeTruthy();
    expect((libraryInput!.element as HTMLInputElement).disabled).toBe(true);

    const lockRow = wrapper.findAll(".switch-row").find((row) => row.text().includes("锁定所有路径"));
    expect(lockRow, "没找到「锁定所有路径」开关").toBeTruthy();
    expect(lockRow!.classes()).not.toContain("disabled");
    await lockRow!.trigger("click");
    await flush();
    expect(mocks.calls.some((entry) => entry[0] === "save_config"
      && (entry[1] as Record<string, unknown>).auto_manage_paths === false)).toBe(true);
    wrapper.unmount();
  });

  it("锁着时「锁定内置 XXMI」置灰不可拨；解锁后它又能拨", async () => {
    installState(true);
    const lockedPage = mountPage();
    await flush();
    const section = lockedPage.find("#settings-section-paths");
    expect((section.element as HTMLElement).style.display).not.toBe("none");
    const lockedBuiltinRow = lockedPage.findAll(".switch-row").find((item) => item.text().includes("锁定内置 XXMI"));
    expect(lockedBuiltinRow, "没找到「锁定内置 XXMI」开关").toBeTruthy();
    expect(lockedBuiltinRow!.classes()).toContain("disabled");
    lockedPage.unmount();

    installState(false);
    const unlockedPage = mountPage();
    await flush();
    const row = unlockedPage.findAll(".switch-row").find((item) => item.text().includes("锁定内置 XXMI"));
    expect(row, "没找到「锁定内置 XXMI」开关").toBeTruthy();
    expect(row!.classes()).not.toContain("disabled");
    mocks.calls.length = 0;
    await row!.trigger("click");
    await flush();
    expect(mocks.calls.some((entry) => entry[0] === "save_config"
      && (entry[1] as Record<string, unknown>).use_builtin_runtime === false)).toBe(true);
    unlockedPage.unmount();
  });

  it("锁着时中转目录显示程序算的位置，不是配置里的外部旧值", async () => {
    installState(true);
    const wrapper = mountPage();
    await flush();

    // 分段收起后输入框仍在 DOM 里（v-show），读它的 value 就能看出"显示的是谁"
    const values = wrapper.findAll("input").map((input) => (input.element as HTMLInputElement).value);
    expect(values).toContain("runtime/builtin/XXMI/EFMI/Mods");
    expect(values).not.toContain("D:\\EFMI\\Mods");
    wrapper.unmount();
  });
});
