// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页「完成时进度必须是 100%」的**行为**断言。
//
// 取代 tests/downloads/test_progress_completion_aligned.py 里读源码的断言
// （原断言是"deps.py 里有 task[\"byte_percent\"] = 100.0"、
//  "DepsPage.vue 里有 const finished = p.running === false"、兜底要排在 byte_percent 之前）。
//
// 这里往桥里喂各种进度快照，看页面拿到的进度值怎么变 —— 只断言**状态迁移**：
//   * 还在跑、后端给了 byte_percent ⇒ 用字节口径（跟实际大小走）
//   * 跑完了（running=false 且有结果）⇒ 一定 100%，哪怕 byte_percent 只报到一半
//   * 跑完但没有结果（异常退出）⇒ 不许谎报 100%
//
// ⚠️ 已知产品问题（未改代码，见交付报告）：2026-10-07 起依赖页模板里已经没有进度条
//    （下载进度整体搬到下载页），所以「进度值」目前没有界面消费者；本文件钉的是页面
//    仍在对 progress 快照做的状态迁移，防止那条规则在没人看的时候悄悄退化。
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const bridge = vi.hoisted(() => ({ calls: [], progress: null }));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method) => {
    bridge.calls.push(method);
    if (method === "get_dependency_progress") return bridge.progress;
    if (method === "mod_download_progress") return { items: [], done: true };
    return { ok: true };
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

import DepsPage from "../src/pages/DepsPage.vue";
import { store } from "../src/store.js";

const POLL_MS = 1200;      // 页面轮询进度的节奏

// 喂一份进度快照，让它过一轮轮询，再把页面看到的进度值交回来。
async function feedProgress(snapshot) {
  bridge.progress = snapshot;
  await vi.advanceTimersByTimeAsync(POLL_MS);
  await flushPromises();
}

beforeEach(() => {
  bridge.calls = [];
  bridge.progress = null;
  store.state = {
    config: {},
    dependency_report: { manifest: {}, required: [] },
  };
  store.depLogLines = [];
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

const mountPage = () => mount(DepsPage);

describe("依赖页进度：字节口径优先，但完成即 100%", () => {
  // 原用例：test_frontend_reads_both_fields + test_completion_aligns_byte_percent（前端那一半）
  it("还在跑时按 byte_percent 走（跟着实际大小，不是按项数一卡一卡）", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await feedProgress({ running: true, percent: 20, byte_percent: 99, expected_bytes: 1000, results: [] });

    expect(wrapper.vm.percent).toBe(99);      // byte_percent 优先
    wrapper.unmount();
  });

  // 原用例：test_frontend_falls_back_to_100_when_finished（含"兜底必须压过 byte_percent"）
  it("跑完了（running=false 且有结果）⇒ 进度就是 100，哪怕 byte_percent 只报到一半", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await feedProgress({ running: true, percent: 20, byte_percent: 50, expected_bytes: 1000, results: [] });
    expect(wrapper.vm.percent).toBe(50);      // 中途：一半

    await feedProgress({ running: false, percent: 50, byte_percent: 50, expected_bytes: 1000, results: [{ key: "x", status: "已安装" }] });

    expect(wrapper.vm.percent).toBe(100);     // 完成 → 100（不许"完成 + 一半"）
    wrapper.unmount();
  });

  // 原用例：test_frontend_falls_back_to_100_when_finished（边界：异常退出不算完成）
  it("跑完但没有任何结果（异常退出）⇒ 不许谎报 100%", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await feedProgress({ running: true, byte_percent: 40, expected_bytes: 1000, results: [] });
    await feedProgress({ running: false, byte_percent: 40, expected_bytes: 1000, results: [] });

    expect(wrapper.vm.percent).toBe(40);      // 没结果就别假装装完了
    wrapper.unmount();
  });

  // 原用例：test_frontend_reads_both_fields（没有字节口径时退回项数口径）
  it("后端没给字节口径时退回项数口径 percent", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await feedProgress({ running: true, percent: 37, results: [] });

    expect(wrapper.vm.percent).toBe(37);
    wrapper.unmount();
  });

  it("进度一律是整数（后端给浮点也不许把 23.76781745624384 这种数往上带）", async () => {
    const wrapper = mountPage();
    await flushPromises();

    await feedProgress({ running: true, byte_percent: 23.76781745624384, expected_bytes: 1000, results: [] });

    expect(Number.isInteger(wrapper.vm.percent)).toBe(true);
    expect(wrapper.vm.percent).toBe(24);
    wrapper.unmount();
  });
});
