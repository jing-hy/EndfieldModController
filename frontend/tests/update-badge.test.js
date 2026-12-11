// SPDX-License-Identifier: AGPL-3.0-only
// 自更新徽章的**行为**断言：真挂载 UpdateBadge.vue，让伪造的进度回报走一遍轮询，
// 只看状态（高亮/进度条/store）与后端调用（谁被调了、调了几次），不去找源码里的字符串，
// 也不逐字断言界面文案（改个措辞就红的那种）。
//
// 取代 tests/frontend/test_update_badge_frontend.py 的三条源码断言：
//   * test_polling_never_trusts_message_text（源码里不许出现 /已下载|完成/）
//   * test_polling_is_keyed_on_the_app_update_task（源码里要有 p.app_update / pending_apply）
//   * test_busy_refusal_is_surfaced_to_the_user（源码里要有 busy / showAlert）
// 那份 pytest 里"web/dist 产物里含 app_update"是产物断言，仍留在 pytest。
import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const h = vi.hoisted(() => ({
  calls: [],
  replies: {},
  dialogs: [],
  dialogAnswer: true,
  alerts: [],
  toasts: [],
}));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    h.calls.push([method, ...args]);
    const reply = h.replies[method];
    return typeof reply === "function" ? reply(...args) : reply;
  }),
  bridgeReady: () => true,
  waitForBridge: async () => true,
  reportFrontendError: () => {},
}));

vi.mock("../src/lib/dialog.js", () => ({
  showAlert: vi.fn(async (title, message) => { h.alerts.push([title, message]); }),
  showModalDialog: vi.fn(async (options) => {
    h.dialogs.push(options);
    return typeof h.dialogAnswer === "function" ? h.dialogAnswer(options) : h.dialogAnswer;
  }),
  showToast: vi.fn((text, tone) => { h.toasts.push([text, tone]); }),
}));

import UpdateBadge from "../src/components/UpdateBadge.vue";
import { store } from "../src/store.js";

const flush = async (rounds = 20) => {
  for (let i = 0; i < rounds; i += 1) await Promise.resolve();
};

let wrapper = null;

/** 挂载徽章并等它把版本 / 更新状态取回来（watch store.ready）。 */
const mountBadge = async () => {
  store.ready = false;
  wrapper = mount(UpdateBadge);
  store.ready = true;
  await flush();
  await wrapper.vm.$nextTick();
  await flush();
  return wrapper;
};

const button = () => wrapper.find("button");
// 高亮是一个**状态**（强调色淡底 + 强调色文字），不是文案。
// 2026-12-11：高亮从"内联 style 里塞 accent-soft"改成导航项统一类 .active（与侧栏其它项一致）。
const isHighlighted = () => button().classes().includes("active");
const progressBar = () => wrapper.find(".sidebar-update-progress");
const methodsCalled = () => h.calls.map(([method]) => method);

/** 点一下徽章走完"确认 → 开始下载 → 立刻轮询一次进度"的流程。 */
const startDownload = async (progress) => {
  h.replies.start_app_update = { ok: true };
  h.replies.get_dependency_progress = progress;
  await button().trigger("click");
  await flush();
  await wrapper.vm.$nextTick();
};

beforeEach(() => {
  h.calls.length = 0;
  h.dialogs.length = 0;
  h.alerts.length = 0;
  h.toasts.length = 0;
  h.dialogAnswer = true;
  h.replies = {
    get_app_info: { version: "1.0.0" },
    pending_update: { pending: false },
    check_app_update: { update_available: false, current: "1.0.0" },
    start_app_update: { ok: true },
    apply_app_update: { ok: true },
    get_dependency_progress: { running: false, app_update: false, message: "" },
  };
  store.ready = false;
  store.tab = "library";
});

afterEach(() => {
  if (wrapper) wrapper.unmount();
  wrapper = null;
  store.ready = false;
  store.tab = "library";
});

describe("徽标的状态跟着更新状态走", () => {
  it("没有新版时不高亮、没有进度条；主动点一下会用 use_cache=False 真去查一次网络", async () => {
    await mountBadge();
    expect(isHighlighted()).toBe(false);
    expect(progressBar().exists()).toBe(false);

    await button().trigger("click");
    await flush();

    expect(h.calls).toContainEqual(["check_app_update", false]);
    expect(isHighlighted()).toBe(false);
  });

  it("有新版 / 已下载待装时高亮（点了就是一次更新动作）", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    await mountBadge();
    expect(isHighlighted()).toBe(true);
    wrapper.unmount();

    h.replies.check_app_update = { update_available: false, latest: "" };
    h.replies.pending_update = { pending: true };
    await mountBadge();
    expect(isHighlighted()).toBe(true);
  });

  it("自更新任务在跑：进度条出现且宽度跟随百分比，并切到下载页", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    await mountBadge();
    await startDownload({ running: true, app_update: true, percent: 42, speed_bps: 2048 });

    expect(progressBar().exists()).toBe(true);
    expect(wrapper.find(".sidebar-update-progress div").attributes("style")).toContain("42%");
    expect(store.tab).toBe("downloads");
    expect(methodsCalled()).toContain("get_dependency_progress");
  });

  it("跑的是**别的**下载任务时不显示进度数字与进度条（那是别人的进度）", async () => {
    // 2026-12-06 修：徽标原来只要"有任务在跑"就渲染百分比，而 percent 是整个依赖任务的 ——
    // 一次 Mod 下载也会让徽标显示"下载中 37%"，看起来像更新包在下。
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    await mountBadge();
    await startDownload({ running: true, app_update: false, percent: 37, speed_bps: 1024 });

    expect(progressBar().exists()).toBe(false);
    expect(wrapper.text()).not.toContain("37%");
    // 但"有更新"这件事仍要高亮，点击仍能开始更新
    expect(isHighlighted()).toBe(true);
  });
});

describe("收尾只认 pending_apply（2026-10-16「更新不了」那次的根因）", () => {
  it("自更新任务没有 pending_apply 时不弹安装确认；有才弹", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    await mountBadge();
    await startDownload({
      running: false, app_update: true, pending_apply: false, percent: 100, message: "完成",
    });
    expect(h.dialogs).toHaveLength(1);        // 只有开始下载前那个确认框
    expect(methodsCalled()).not.toContain("apply_app_update");
    wrapper.unmount();

    h.calls.length = 0;
    h.dialogs.length = 0;
    await mountBadge();
    await startDownload({
      running: false, app_update: true, pending_apply: true, percent: 100, message: "完成",
    });
    expect(h.dialogs).toHaveLength(2);        // 多了"现在重启吗"
  });

  it("别的下载任务结束（消息里正是「完成」）不会冒充更新包已就绪：不弹安装确认、不装、仍高亮", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    await mountBadge();
    await startDownload({ running: false, app_update: false, percent: 100, message: "完成" });

    expect(h.dialogs).toHaveLength(1);        // 没有"现在重启吗"
    expect(methodsCalled()).not.toContain("apply_app_update");
    expect(isHighlighted()).toBe(true);       // 仍旧是"有新版待更新"的状态
  });

  it("问过之后按用户的选择走：选稍后不装，选立即才调 apply_app_update", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    // 第一个确认框（更新到 vX？）点确认，第二个（现在重启吗）点稍后
    h.dialogAnswer = (options) => h.dialogs.indexOf(options) === 0;
    await mountBadge();
    await startDownload({
      running: false, app_update: true, pending_apply: true, percent: 100, message: "完成",
    });
    expect(h.dialogs).toHaveLength(2);
    expect(methodsCalled()).not.toContain("apply_app_update");
    wrapper.unmount();

    h.calls.length = 0;
    h.dialogs.length = 0;
    h.dialogAnswer = true;
    await mountBadge();
    await startDownload({
      running: false, app_update: true, pending_apply: true, percent: 100, message: "完成",
    });
    expect(methodsCalled()).toContain("apply_app_update");
  });

  it("后端写明失败时弹一次提示（把后端的原因原样带给用户），并且不去安装", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    await mountBadge();
    await startDownload({
      running: false, app_update: true, pending_apply: false, message: "下载失败：超时",
    });

    expect(h.alerts).toHaveLength(1);
    expect(h.alerts[0][1]).toContain("下载失败：超时");   // 后端原文透传，不是前端自己编的
    expect(methodsCalled()).not.toContain("apply_app_update");
  });
});

describe("后端拒绝（busy）时必须让用户知道，不能装作开始下载", () => {
  it("busy 时弹一次提示（带后端原因），不切页、不开始轮询；点「稍后」则什么都不发", async () => {
    h.replies.check_app_update = { update_available: true, latest: "2.0.0" };
    h.replies.start_app_update = {
      ok: false, busy: true, message: "当前有下载任务正在进行，等它结束后再试。",
    };
    await mountBadge();
    await button().trigger("click");
    await flush();

    expect(h.alerts).toHaveLength(1);
    expect(h.alerts[0][1]).toContain("当前有下载任务正在进行");
    expect(store.tab).toBe("library");
    expect(methodsCalled()).not.toContain("get_dependency_progress");
    expect(methodsCalled().filter((m) => m === "start_app_update")).toHaveLength(1);
    wrapper.unmount();

    // 确认框里点「稍后」：什么都不发
    h.calls.length = 0;
    h.dialogs.length = 0;
    h.alerts.length = 0;
    h.replies.start_app_update = { ok: true };
    h.dialogAnswer = false;
    await mountBadge();
    await button().trigger("click");
    await flush();

    expect(methodsCalled()).not.toContain("start_app_update");
    expect(store.tab).toBe("library");
    expect(h.alerts).toHaveLength(0);
  });
});