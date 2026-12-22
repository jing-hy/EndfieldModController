// SPDX-License-Identifier: AGPL-3.0-only
// 下载页的**行为**断言：点了发什么调用、状态怎么迁。
//
// 断言口径（2026-12-06 定的判据）：只看 **后端调用 / 状态迁移 / 条件渲染结果**，不看文案 ——
// 定位一律用 data-dl / data-dl-card 这类结构锚点，改措辞不该变红。
import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

const bridge = vi.hoisted(() => ({ calls: [], handler: null }));
const dialog = vi.hoisted(() => ({ toasts: [], confirms: [], confirmResult: true }));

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
  showToast: vi.fn((text, tone) => { dialog.toasts.push([text, tone]); }),
  showAlert: vi.fn(async () => true),
  showModalDialog: vi.fn(async (options) => {
    dialog.confirms.push(options);
    return dialog.confirmResult;
  }),
}));

import DownloadsPage from "../src/pages/DownloadsPage.vue";
import ModDownloadCard from "../src/components/ModDownloadCard.vue";
import { store } from "../src/store.js";

const callsOf = (method) => bridge.calls.filter((row) => row[0] === method);

function modsTask(extra = {}) {
  return {
    id: "mods", kind: "mods", status: "下载中", running: true, done: false,
    percent: 40, byte_percent: 40, done_bytes: 1024, total_bytes: 4096, speed_bps: 2048,
    message: "", log: [], counts: { imported: 0, failed: 0 },
    started_at: "", dir: "", controls: [], paused: false, stopped: false,
    items: [{ id: "m1", title: "DemoMod", status: "下载中", percent: 40, received: 1024, size: 4096, speed_bps: 2048 }],
    ...extra,
  };
}

function snapshot(tasks, extra = {}) {
  const active = tasks.filter((task) => task.running).length;
  return { ok: true, tasks, active, speed_bps: 0, ...extra };
}

const mountPage = () => mount(DownloadsPage, { global: { stubs: { ModDownloadCard: true } } });

beforeEach(() => {
  bridge.calls = [];
  bridge.handler = null;
  dialog.toasts = [];
  dialog.confirms = [];
  dialog.confirmResult = true;
  store.activeDownloads = 0;
  store.autoStartModDownload = false;
  store.autoStartDeps = false;
  store.autoStartOfficialRepair = false;
});

describe("下载页：轮询与全局读数", () => {
  it("挂载就拉一次快照，并把进行中的任务数写回全局（侧栏徽标读同一个数）", async () => {
    bridge.handler = () => snapshot([modsTask(), { id: "deps", kind: "deps", running: false, items: [], log: [] }]);
    const wrapper = mountPage();
    await flushPromises();

    expect(callsOf("downloads_snapshot").length).toBe(1);
    expect(store.activeDownloads).toBe(1);
    // 有队列 ⇒ 队列卡在（进行中的项带进度条）
    expect(wrapper.find('[data-dl-card="queue"]').exists()).toBe(true);
    wrapper.unmount();
  });
});

describe("下载页：队列控制", () => {
  it("跑着的时候给「暂停」，点一下就调 downloads_pause（参数空串）", async () => {
    bridge.handler = () => snapshot([modsTask()]);
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find('[data-dl="pause"]').trigger("click");
    await flushPromises();

    expect(callsOf("downloads_pause")).toHaveLength(1);
    expect(callsOf("downloads_pause")[0][1]).toBe("");
    wrapper.unmount();
  });

  it("「终止」是破坏性动作：确认框里选取消就不发请求，选确认才发 downloads_cancel", async () => {
    bridge.handler = () => snapshot([modsTask()]);
    const wrapper = mountPage();
    await flushPromises();

    dialog.confirmResult = false;
    await wrapper.find('[data-dl="cancel"]').trigger("click");
    await flushPromises();
    expect(dialog.confirms).toHaveLength(1);
    expect(callsOf("downloads_cancel")).toHaveLength(0);

    dialog.confirmResult = true;
    await wrapper.find('[data-dl="cancel"]').trigger("click");
    await flushPromises();
    expect(callsOf("downloads_cancel")).toHaveLength(1);
    wrapper.unmount();
  });

  it("没在跑的时候给的是「继续」而不是「暂停」", async () => {
    bridge.handler = () => snapshot([modsTask({ running: false, paused: true })]);
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find('[data-dl="pause"]').exists()).toBe(false);
    expect(wrapper.find('[data-dl="resume"]').exists()).toBe(true);

    await wrapper.find('[data-dl="resume"]').trigger("click");
    await flushPromises();
    expect(callsOf("downloads_resume")).toHaveLength(1);
    wrapper.unmount();
  });

  it("一个在跑、另一个失败且可续传时，同时提供「暂停」「终止」和「继续」按钮", async () => {
    bridge.handler = () => snapshot([modsTask({
      running: true,
      items: [
        { id: "m1", title: "RunningMod", status: "下载中", percent: 40, received: 1024, size: 4096, speed_bps: 2048 },
        { id: "m2", title: "FailedMod", status: "失败", resumable: true, message: "超时" },
      ],
    })]);
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find('[data-dl="pause"]').exists()).toBe(true);
    expect(wrapper.find('[data-dl="cancel"]').exists()).toBe(true);
    expect(wrapper.find('[data-dl="resume"]').exists()).toBe(true);

    await wrapper.find('[data-dl="resume"]').trigger("click");
    await flushPromises();
    expect(callsOf("downloads_resume")).toHaveLength(1);
    wrapper.unmount();
  });
});

describe("下载页：状态与出错", () => {
  it("首份快照读不到时给错误行与「重试」，重试成功后正常出读数", async () => {
    bridge.handler = (method) => {
      if (method === "downloads_snapshot") throw new Error("后端没响应");
      return { ok: true };
    };
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.find('[data-dl="retry"]').exists()).toBe(true);

    bridge.handler = () => snapshot([modsTask()]);
    await wrapper.find('[data-dl="retry"]').trigger("click");
    await flushPromises();

    expect(wrapper.find('[data-dl="retry"]').exists()).toBe(false);
    expect(store.activeDownloads).toBe(1);
    wrapper.unmount();
  });

  it("后端标了停滞的项在队列里被说出来（不是让进度条一动不动）", async () => {
    bridge.handler = () => snapshot([
      modsTask({ items: [{ id: "m1", title: "StuckMod", status: "下载中", stalled: true, received: 1024, size: 4096 }] }),
    ]);
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find('[data-dl-card="queue"] .dl-stall-hint').exists()).toBe(true);
    wrapper.unmount();
  });

  it("什么任务都没有时只有空态卡（队列/已下载都不画）", async () => {
    bridge.handler = () => snapshot([{ id: "mods", kind: "mods", running: false, items: [], counts: {} }]);
    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find('[data-dl-card="queue"]').exists()).toBe(false);
    expect(wrapper.find('[data-dl-card="done"]').exists()).toBe(false);
    expect(wrapper.find(".empty-state").exists()).toBe(true);
    wrapper.unmount();
  });
});

describe("下载 Mod 卡（受控组件）", () => {
  it("输入只发 update:value（不自己存），开始下载只发 submit，请求中禁用", async () => {
    const wrapper = mount(ModDownloadCard, { props: { value: "", busy: false } });
    const box = wrapper.find("textarea");
    await box.setValue("https://example.com/a.zip");

    expect(wrapper.emitted("update:value")[0]).toEqual(["https://example.com/a.zip"]);
    // 受控：显示的是 prop 给的值（组件内部不自己留一份）
    await wrapper.setProps({ value: "https://example.com/b.zip" });
    expect(box.element.value).toBe("https://example.com/b.zip");

    await wrapper.find('[data-dl="submit"]').trigger("click");
    expect(wrapper.emitted("submit")).toHaveLength(1);

    await wrapper.setProps({ busy: true });
    expect(wrapper.find('[data-dl="submit"]').attributes("disabled")).toBeDefined();
    wrapper.unmount();
  });

  it("官方文件修复：运行中可点取消，失败或取消后可点重试", async () => {
    bridge.handler = (method) => {
      if (method === "downloads_snapshot") {
        return snapshot([{
          id: "official", kind: "official", title: "官方文件修复",
          status: "下载中", running: true, done: false, cancelled: false,
          percent: 0, byte_percent: 0, done_bytes: 0, total_bytes: 100, speed_bps: 10,
          message: "正在补回 1 个官方文件", log: [], counts: { done: 0, failed: 0, total: 1 },
          items: [{ relative: "d3dcompiler_47.dll", status: "下载中", size: 100, message: "" }],
        }]);
      }
      if (method === "game_original_cancel_repair") return { ok: true, cancelled: true };
      if (method === "game_original_apply_repair") return { ok: true, queued: 1, message: "started" };
      return { ok: true };
    };
    const wrapper = mountPage();
    await flushPromises();

    await wrapper.find('[data-official="cancel"]').trigger("click");
    await flushPromises();
    expect(callsOf("game_original_cancel_repair")).toHaveLength(1);
    wrapper.unmount();

    bridge.calls = [];
    bridge.handler = (method) => {
      if (method === "downloads_snapshot") {
        return snapshot([{
          id: "official", kind: "official", title: "官方文件修复",
          status: "已取消", running: false, done: true, cancelled: true,
          percent: 0, byte_percent: 0, done_bytes: 0, total_bytes: 100, speed_bps: 0,
          message: "已取消官方文件修复", log: [], counts: { done: 0, failed: 1, total: 1 },
          items: [{ relative: "d3dcompiler_47.dll", status: "失败", size: 100, message: "timeout" }],
        }]);
      }
      if (method === "game_original_apply_repair") return { ok: true, queued: 1, message: "started" };
      return { ok: true };
    };
    const wrapper2 = mountPage();
    await flushPromises();
    await wrapper2.find('[data-official="retry"]').trigger("click");
    await flushPromises();
    expect(callsOf("game_original_apply_repair")).toHaveLength(1);
    wrapper2.unmount();
  });

  it("启动自净化拉取失败时取消自动续启并跳回启动页（不拉起 XXMI）", async () => {
    store.tab = "downloads";
    store.autoStartOfficialRepair = true;
    store.resumeLaunchAfterRepair = true;
    store.autoLaunchPending = false;
    bridge.handler = (method) => {
      if (method === "downloads_snapshot") return snapshot([]);
      if (method === "game_original_apply_repair") {
        return {
          ok: false,
          state: "probe_failed",
          message: "有 1 个官方文件拉取/核对失败，无法确认是否与官方一致",
        };
      }
      return { ok: true };
    };

    const wrapper = mountPage();
    await flushPromises();

    expect(store.tab).toBe("launch");
    expect(store.resumeLaunchAfterRepair).toBe(false);
    expect(store.autoLaunchPending).toBe(false);
    expect(dialog.toasts.some(([, tone]) => tone === "danger")).toBe(true);
    wrapper.unmount();
  });

  it("启动自净化返回 nothing_to_do 但 plan.probe_failed 非空时不续启并跳回启动页", async () => {
    store.tab = "downloads";
    store.autoStartOfficialRepair = true;
    store.resumeLaunchAfterRepair = true;
    store.autoLaunchPending = false;
    bridge.handler = (method) => {
      if (method === "downloads_snapshot") return snapshot([]);
      if (method === "game_original_apply_repair") {
        return {
          ok: true,
          nothing_to_do: true,
          message: "无法确认是否与官方一致",
          plan: { ok: false, probe_failed: [{ relative: "d3dcompiler_47.dll" }] },
        };
      }
      return { ok: true };
    };

    const wrapper = mountPage();
    await flushPromises();

    expect(store.tab).toBe("launch");
    expect(store.resumeLaunchAfterRepair).toBe(false);
    expect(store.autoLaunchPending).toBe(false);
    expect(dialog.toasts.some(([, tone]) => tone === "danger")).toBe(true);
    wrapper.unmount();
  });
});