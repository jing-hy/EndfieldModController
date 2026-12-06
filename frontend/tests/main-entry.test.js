// SPDX-License-Identifier: AGPL-3.0-only
// 主界面**入口**的行为断言：main.js 挂载界面并把无障碍/自动化通道启动起来。
//
// 取代 tests/misc/test_ui_automation.py 里 test_frontend_half_is_wired 的最后一条源码断言
// （"main.js 里要有 startUiAutomation()"）。通道本身的行为见 ui-automation.test.js。
import { describe, expect, it, vi } from "vitest";

const h = vi.hoisted(() => ({ started: 0, appAtStart: null }));

vi.mock("../src/App.vue", () => ({
  default: { name: "AppStub", template: "<div class='app-stub' />" },
}));
vi.mock("../src/styles/tokens.css", () => ({}));
vi.mock("../src/lib/uiAutomation.js", () => ({
  startUiAutomation: vi.fn(() => {
    h.started += 1;
    const app = document.getElementById("app");
    h.appAtStart = app ? app.innerHTML : null;
  }),
  stopUiAutomation: vi.fn(),
}));

describe("主界面入口", () => {
  it("先把界面挂上 #app，再启动自动化通道（通道要能在真实 DOM 上执行）", async () => {
    document.body.innerHTML = '<div id="app"></div>';

    await import("../src/main.js");

    expect(document.getElementById("app").innerHTML).toContain("app-stub");
    expect(h.started).toBe(1);
    expect(h.appAtStart).toContain("app-stub");
  });
});
