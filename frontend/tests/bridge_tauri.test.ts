// SPDX-License-Identifier: AGPL-3.0-only
import { afterEach, describe, expect, it, vi } from "vitest";
import { createTauriPort, hasTauriBridge } from "../src/lib/bridge/tauri";

describe("tauri bridge port", () => {
  afterEach(() => {
    delete (window as unknown as { __TAURI_INTERNALS__?: unknown }).__TAURI_INTERNALS__;
  });

  it("detects presence of __TAURI_INTERNALS__.invoke", () => {
    expect(hasTauriBridge()).toBe(false);
    (window as unknown as { __TAURI_INTERNALS__?: unknown }).__TAURI_INTERNALS__ = {
      invoke: vi.fn(),
    };
    expect(hasTauriBridge()).toBe(true);
  });

  it("waits for backend_status ready and forwards invoke to backend_invoke", async () => {
    const mockInvoke = vi.fn(async (cmd: string, args?: Record<string, unknown>) => {
      if (cmd === "backend_status") return { state: "ready" };
      if (cmd === "backend_invoke") return { ok: true, method: args?.method, args: args?.args };
      return null;
    });
    (window as unknown as { __TAURI_INTERNALS__?: unknown }).__TAURI_INTERNALS__ = {
      invoke: mockInvoke,
    };

    const port = createTauriPort();
    expect(port.ready("get_state")).toBe(false);
    expect(await port.waitReady("get_state", 500)).toBe(true);
    expect(port.ready("get_state")).toBe(true);

    const res = await port.invoke("get_state", ["a", 1]);
    expect(res).toEqual({ ok: true, method: "get_state", args: ["a", 1] });
    expect(mockInvoke).toHaveBeenCalledWith("backend_invoke", {
      method: "get_state",
      args: ["a", 1],
    });
  });
});
