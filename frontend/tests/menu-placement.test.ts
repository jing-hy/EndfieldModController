// SPDX-License-Identifier: AGPL-3.0-only
// 就地菜单定位的边界：靠窗口右/下沿时必须整块留在视口里（历史上最后几项点不到）。
import { describe, expect, it } from "vitest";

import { MENU_GAP, MENU_MARGIN, placeMenu } from "../src/domain/menu-placement";

const viewport = { width: 1180, height: 800 };
const button = (right: number, bottom: number, top = bottom - 24) => ({
  left: right - 24,
  top,
  right,
  bottom,
});

describe("placeMenu", () => {
  it("默认右对齐到按钮，并落在按钮下方 4px", () => {
    const pos = placeMenu(button(300, 100), { width: 176, height: 200 }, viewport);
    expect(pos.x).toBe(124);
    expect(pos.y).toBe(100 + MENU_GAP);
  });

  it("靠右沿时横向夹进视口（留 8px）", () => {
    const pos = placeMenu(button(1180, 100), { width: 176, height: 200 }, viewport);
    expect(pos.x).toBe(1180 - 176 - MENU_MARGIN);
  });

  it("下方放不下时翻到按钮上方", () => {
    const pos = placeMenu(button(300, 780, 500), { width: 176, height: 200 }, viewport);
    expect(pos.y).toBe(500 - 200 - MENU_GAP);
  });

  it("上下都放不下时贴着下沿（配合 max-height 滚动）", () => {
    // 高度 700 时竖直上限 = 800 - 700 - 8 = 92：既放不下方、也放不下上方 ⇒ 贴上限位。
    const pos = placeMenu(button(300, 780, 100), { width: 176, height: 700 }, viewport);
    expect(pos.y).toBe(800 - 700 - MENU_MARGIN);
  });

  it("拿不到高度时只做横向夹取，纵向仍然贴着按钮下方", () => {
    const pos = placeMenu(button(300, 100), { width: 176, height: 0 }, viewport);
    expect(pos.y).toBe(100 + MENU_GAP);
  });
});
