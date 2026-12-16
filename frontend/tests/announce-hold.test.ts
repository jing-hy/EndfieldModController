// SPDX-License-Identifier: AGPL-3.0-only
import { describe, expect, it, vi, beforeEach } from "vitest";

const mocks = vi.hoisted(() => ({
  showModalDialog: vi.fn(async () => true),
  call: vi.fn(async () => ({})),
}));

vi.mock("../src/lib/dialog.js", () => ({
  showModalDialog: mocks.showModalDialog,
  showToast: vi.fn(),
  showAlert: vi.fn(),
}));
vi.mock("../src/lib/bridge.js", () => ({
  call: mocks.call,
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));

import { useAnnouncements } from "../src/viewmodels/useAnnouncements";
import { store } from "../src/store.js";

describe("新手引导期间的公告暂存", () => {
  beforeEach(() => {
    mocks.showModalDialog.mockClear();
    mocks.call.mockClear();
    store.state = { announcements: [{ id: "a1", title: "公告", body: "正文" }] };
  });

  it("hold 为真时不弹公告；放行后再补弹", async () => {
    let held = true;
    const ann = useAnnouncements({ hold: () => held });
    await ann.maybeShowAnnouncements();
    expect(mocks.showModalDialog).not.toHaveBeenCalled();

    held = false;
    await ann.maybeShowAnnouncements();
    expect(mocks.showModalDialog).toHaveBeenCalledTimes(1);
  });
});