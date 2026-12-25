// SPDX-License-Identifier: AGPL-3.0-only
// 统一面板快捷键录入器：点击进入录入并清空显示提示、按下组合键录入、Esc 取消、保存后同步 store。
import { describe, expect, it, vi } from "vitest";
import { mount } from "@vue/test-utils";
import SettingsGeneralSection from "../src/components/settings/SettingsGeneralSection.vue";

function mountSection(panelHotkey = "Ctrl+Alt+F9") {
  return mount(SettingsGeneralSection, {
    props: {
      values: { panel_hotkey: panelHotkey },
      lite: false,
      language: "zh",
      langOptions: [],
      retentionOptions: [],
    },
  });
}

describe("统一面板快捷键录入器", () => {
  it("点击后清空旧值并显示录入提示，按组合键后发出新值并退出录入", async () => {
    const wrapper = mountSection("Ctrl+Alt+F9");
    const btn = wrapper.get('button[aria-label="呼出 / 收起快捷键"]');
    expect(btn.text()).toBe("Ctrl+Alt+F9");

    await btn.trigger("click");
    expect(btn.text()).not.toContain("Ctrl+Alt+F9");
    expect(btn.text()).toContain("请按下");

    await btn.trigger("keydown", { key: "Control", ctrlKey: true });
    expect(btn.text()).toBe("Ctrl+…");

    await btn.trigger("keydown", { key: "f8", ctrlKey: true, shiftKey: true });
    expect(wrapper.emitted("panel-hotkey")).toEqual([["Ctrl+Shift+F8"]]);
    expect(btn.text()).toBe("Ctrl+Alt+F9");
  });

  it("按 Esc 取消录入且不触发保存", async () => {
    const wrapper = mountSection("Ctrl+Alt+F9");
    const btn = wrapper.get('button[aria-label="呼出 / 收起快捷键"]');
    await btn.trigger("click");
    expect(btn.text()).toContain("请按下");

    await btn.trigger("keydown", { key: "Escape" });
    expect(wrapper.emitted("panel-hotkey")).toBeUndefined();
    expect(btn.text()).toBe("Ctrl+Alt+F9");
  });

  it("values.panel_hotkey 更新后按钮文字实时同步", async () => {
    const wrapper = mountSection("Ctrl+Alt+F9");
    const btn = wrapper.get('button[aria-label="呼出 / 收起快捷键"]');
    await wrapper.setProps({ values: { panel_hotkey: "Ctrl+Shift+F10" } });
    expect(btn.text()).toBe("Ctrl+Shift+F10");
  });

  it("EFF 菜单快捷键录入支持单键 Insert 与组合键", async () => {
    const wrapper = mountSection("Ctrl+Alt+F9");
    const btn = wrapper.get('button[aria-label="EFF 菜单快捷键"]');
    expect(btn.text()).toBe("INSERT");

    await btn.trigger("click");
    await btn.trigger("keydown", { key: "Home" });
    expect(wrapper.emitted("eff-hotkey")).toEqual([["HOME"]]);

    await btn.trigger("click");
    await btn.trigger("keydown", { key: "Insert", ctrlKey: true });
    expect(wrapper.emitted("eff-hotkey")).toEqual([["HOME"], ["Ctrl+INSERT"]]);
  });
});
