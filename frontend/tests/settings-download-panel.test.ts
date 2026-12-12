// SPDX-License-Identifier: AGPL-3.0-only
// 设置 → 下载：镜像表与线路状况的**渲染与动作**（不比对文案本身，只比对状态与调用）。
//
// 这一块是"下载卡住时唯一的排查入口"（历史上被写成硬编码空数组，那一格永远不渲染，
// 用户的排查入口就这么没了）。所以钉三件事：表渲染得出来、点了发对调用、读不到时有话说。
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";

const mocks = vi.hoisted(() => ({
  calls: [] as Array<[string, ...unknown[]]>,
  downloadReply: { value: {} as Record<string, unknown> },
}));

const FIRMWARE = {
  lines: [
    { line: "direct", ok: true, mbps: 12.5, fails: 0 },
    { line: "gitmirror", ok: false, blocked: true, mbps: 0, fails: 3 },
  ],
  mirrors: [
    { name: "", label: "自动", url: "", hint: "上次 12.50 MB/s", selected: true },
    { name: "gh-proxy", label: "gh-proxy", url: "https://gh-proxy.example", hint: "上次 8.20 MB/s", selected: false },
  ],
  status: { last: { line: "direct", mbps: 12.5, threads: 3, ok: true } },
};

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method: string, ...args: unknown[]) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return { mods: [], config: {}, data_root: "C:\\emc" };
    if (method === "save_config") return { ok: true };
    if (method === "get_download_settings") return mocks.downloadReply.value;
    if (method === "set_download_mirror") {
      // 后端把"选中的那个"作为回执：这里按 set 的目标造一份
      const target = String(args[0] ?? "");
      return {
        ok: true,
        lines: FIRMWARE.lines,
        mirrors: FIRMWARE.mirrors.map((mirror) => ({ ...mirror, selected: mirror.name === target })),
        status: FIRMWARE.status,
      };
    }
    if (method === "get_app_info") return { version: "1.2.3", edition: "full" };
    if (method === "debug_info") return { version: "1.2.3", edition_label: "完整版" };
    if (method === "ui_api_status") return { running: false };
    if (method === "game_original_status") return { ok: true };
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
import { store } from "../src/store.js";

const flush = async () => {
  for (let i = 0; i < 6; i += 1) { await Promise.resolve(); await nextTick(); }
};
const called = (method: string) => mocks.calls.filter((entry) => entry[0] === method);

beforeEach(() => {
  mocks.calls.length = 0;
  mocks.downloadReply.value = FIRMWARE;
  store.state = { mods: [], config: {}, data_root: "C:\\emc" } as never;
  store.ready = true;
  applyLang("zh");
});

describe("设置 → 下载：镜像源与线路状况", () => {
  it("镜像表渲染成单选列表，并标出当前选中项", async () => {
    const wrapper = mount(SettingsPage);
    await flush();

    const section = wrapper.find("#settings-section-downloads");
    const radios = section.findAll('[role="radio"]');
    expect(radios).toHaveLength(2);
    expect(radios.map((radio) => radio.attributes("aria-checked"))).toEqual(["true", "false"]);
    expect(wrapper.text()).toContain("gh-proxy");
    wrapper.unmount();
  });

  it("线路徽章按状态分色：已封锁 / 实测速度", async () => {
    const wrapper = mount(SettingsPage);
    await flush();

    const text = wrapper.text();
    expect(text).toContain("12.50 MB/s");
    expect(text).toContain("已封锁");
    // 上次下载摘要带上了线路、速度与临时并发
    expect(text).toContain("临时并发连接 × 3");
    wrapper.unmount();
  });

  it("点另一条镜像：先 set_download_mirror，再把镜像表重新拉一遍", async () => {
    const wrapper = mount(SettingsPage);
    await flush();
    mocks.calls.length = 0;

    const target = wrapper.find("#settings-section-downloads")
      .findAll('[role="radio"]').find((radio) => radio.text().includes("gh-proxy"));
    expect(target, "没找到 gh-proxy 这一项").toBeTruthy();
    await target!.trigger("click");
    await flush();

    expect(called("set_download_mirror")[0]?.[1]).toBe("gh-proxy");
    expect(called("get_download_settings").length).toBeGreaterThan(0);
    wrapper.unmount();
  });

  it("读不到镜像表时给一句人话（不显示假的空列表）", async () => {
    mocks.downloadReply.value = { ok: true };
    const wrapper = mount(SettingsPage);
    await flush();

    expect(wrapper.find("#settings-section-downloads").findAll('[role="radio"]')).toHaveLength(0);
    expect(wrapper.text()).toContain("读不到镜像源");
    // 没有线路记录时不显示「清除线路记录」（没有可清的东西）
    expect(wrapper.findAll("button").some((button) => button.text().includes("清除线路记录"))).toBe(false);
    wrapper.unmount();
  });
});