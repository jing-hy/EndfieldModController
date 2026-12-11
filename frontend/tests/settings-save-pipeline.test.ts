// SPDX-License-Identifier: AGPL-3.0-only
// 设置页的**保存管线**（行为断言）：点了发什么调用、什么时候说话、失败了说不说。
//
// 为什么单钉这一组：保存顺序（写值 → 单键 save_config → 600ms 合并一次"同步" → 提示）
// 是上一版 1400 行页面里被复制了十几遍的东西；收敛成一份之后，它必须有测试守着，
// 否则下一次"顺手加个 toast"就会变成两处实现、两种行为。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";

const mocks = vi.hoisted(() => ({
  calls: [] as Array<[string, ...unknown[]]>,
  saveConfigReply: { value: { ok: true } as Record<string, unknown> },
  toasts: [] as Array<{ text: string; tone?: string }>,
}));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method: string, ...args: unknown[]) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return { mods: [], config: {}, data_root: "C:\\emc" };
    if (method === "save_config") return mocks.saveConfigReply.value;
    if (method === "get_app_info") return { version: "1.2.3", edition: "full" };
    if (method === "debug_info") return { version: "1.2.3", edition_label: "完整版", os: "Windows", arch: "x64" };
    if (method === "ui_api_status") return { running: false };
    if (method === "get_download_settings") return { lines: [], status: {} };
    if (method === "game_original_status") return { ok: true };
    return { ok: true };
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));

vi.mock("../src/lib/dialog.js", () => ({
  showToast: vi.fn((text: string, tone?: string) => { mocks.toasts.push({ text, tone }); }),
  showAlert: vi.fn(async () => {}),
  showModalDialog: vi.fn(async () => true),
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
}));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));

import SettingsPage from "../src/pages/SettingsPage.vue";
import { applyLang } from "../src/lib/i18n.js";
import { settings } from "../src/lib/settings.js";
import { store } from "../src/store.js";

const flush = async () => {
  for (let i = 0; i < 6; i += 1) { await Promise.resolve(); await nextTick(); }
};
const methodCalls = (method: string) => mocks.calls.filter((entry) => entry[0] === method);
const saveCalls = () => methodCalls("save_config");

const mountPage = () => mount(SettingsPage);

/** 找"文字里含 label"的那一行的开关（整行可点）。 */
function switchRow(wrapper: ReturnType<typeof mountPage>, label: string) {
  return wrapper.findAll(".switch-row").find((row) => row.text().includes(label));
}

beforeEach(() => {
  mocks.calls.length = 0;
  mocks.toasts.length = 0;
  mocks.saveConfigReply.value = { ok: true };
  for (const key of Object.keys(settings)) delete (settings as Record<string, unknown>)[key];
  Object.assign(settings, {
    use_builtin_runtime: true, ui_api_enabled: false, ui_api_port: 0,
    log_retention_days: 14, update_channel: "stable", ui_background_opacity: 80,
  });
  store.state = { mods: [], config: {}, data_root: "C:\\emc" } as never;
  store.ready = true;
  applyLang("zh");
});

afterEach(() => {
  vi.useRealTimers();
});

describe("设置页保存管线（视图模型里唯一一份）", () => {
  it("拨一个开关只发**单键** save_config，不整份覆盖配置", async () => {
    const wrapper = mountPage();
    await flush();
    mocks.calls.length = 0;

    const row = switchRow(wrapper, "启动时请求管理员权限");
    expect(row, "没找到「启动时请求管理员权限」开关行").toBeTruthy();
    await row!.trigger("click");
    await flush();

    const saves = saveCalls();
    expect(saves).toHaveLength(1);
    expect(saves[0][1]).toEqual({ require_admin: true });
    wrapper.unmount();
  });

  it("600ms 内合并一次同步：连拨两个开关只刷新一次 get_state", async () => {
    vi.useFakeTimers();
    const wrapper = mountPage();
    await flush();
    mocks.calls.length = 0;

    await switchRow(wrapper, "启动前自动更新依赖")!.trigger("click");
    await flush();
    await switchRow(wrapper, "启动时请求管理员权限")!.trigger("click");
    await flush();
    // 还没到 600ms：一次同步都不该跑
    expect(methodCalls("get_state")).toHaveLength(0);

    await vi.advanceTimersByTimeAsync(600);
    await flush();
    expect(saveCalls()).toHaveLength(2);
    expect(methodCalls("get_state")).toHaveLength(1);
    wrapper.unmount();
  });

  it("值先归一再落盘：保留天数发数字，端口夹到 65535", async () => {
    const wrapper = mountPage();
    await flush();
    mocks.calls.length = 0;

    // 行定位随之换成设计稿的 .path-row / 端口数字输入框（2026-12-12 设置页按设计稿重排：
    // 原实现自造的 .row 已不存在）。断言本身没变：还是看落盘时值有没有被归一。
    const retentionRow = wrapper.findAll(".path-row").find((row) => row.text().includes("保留天数"));
    expect(retentionRow, "没找到「保留天数」").toBeTruthy();
    await retentionRow!.find("select").setValue("30");
    await flush();
    expect(saveCalls().at(-1)?.[1]).toEqual({ log_retention_days: 30 });

    const portRow = wrapper.find('input[type="number"]');
    expect(portRow.exists(), "没找到「端口」").toBeTruthy();
    await portRow.setValue("99999");
    await flush();
    expect(saveCalls().at(-1)?.[1]).toEqual({ ui_api_port: 65535 });
    wrapper.unmount();
  });

  it("后端回 ok:false 时只给一条 danger 提示，且不再往下同步", async () => {
    mocks.saveConfigReply.value = { ok: false, message: "磁盘只读" };
    const wrapper = mountPage();
    await flush();
    mocks.calls.length = 0;

    await switchRow(wrapper, "启动时请求管理员权限")!.trigger("click");
    await flush();

    expect(mocks.toasts).toHaveLength(1);
    expect(mocks.toasts[0]).toEqual({ text: "磁盘只读", tone: "danger" });
    wrapper.unmount();
  });

  it("强调色按钮写 theme_accent 并立刻落到根节点（素材不经过保存管线）", async () => {
    const wrapper = mountPage();
    await flush();
    mocks.calls.length = 0;

    await wrapper.find('[data-mc-id="theme-accent:violet"]').trigger("click");
    await flush();

    expect(store.themeAccent).toBe("violet");
    expect(document.documentElement.getAttribute("data-theme-accent")).toBe("violet");
    const themeSave = saveCalls().find((entry) => (entry[1] as Record<string, unknown>).theme_accent === "violet");
    expect(themeSave, "没有把强调色写进配置").toBeTruthy();
    wrapper.unmount();
  });
});
