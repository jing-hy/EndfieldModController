// SPDX-License-Identifier: AGPL-3.0-only
// 商城侧边栏：管理员必须区分「女管理员 / 男管理员」，点击各自派发对应英文筛选名。
import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import StoreRail from "../src/components/store/StoreRail.vue";

describe("商城侧边栏区分男女管理员", () => {
  it("同时展示女管理员和男管理员，且点击派发各自独立的筛选值", async () => {
    const wrapper = mount(StoreRail, {
      props: {
        total: 75,
        roots: [{ id: 35464, name: "Skins", name_zh: "皮肤", count: 75 }],
        characters: [
          { id: 42719, name: "Endministrator (F)", name_zh: "女管理员", count: 58 },
          { id: 42720, name: "Endministrator (M)", name_zh: "男管理员", count: 17 },
        ],
        category: 0,
        character: "",
      },
    });

    const buttons = wrapper.findAll("button.cat-item");
    const femaleBtn = buttons.find((b) => b.text().includes("女管理员"));
    const maleBtn = buttons.find((b) => b.text().includes("男管理员"));
    expect(femaleBtn, "缺少「女管理员」筛选项").toBeTruthy();
    expect(maleBtn, "缺少「男管理员」筛选项").toBeTruthy();
    expect(femaleBtn.text()).toContain("58");
    expect(maleBtn.text()).toContain("17");

    await femaleBtn.trigger("click");
    await maleBtn.trigger("click");
    const emitted = wrapper.emitted("pick-character") || [];
    expect(emitted).toEqual([["Endministrator (F)"], ["Endministrator (M)"]]);
    wrapper.unmount();
  });
});
