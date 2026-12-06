// SPDX-License-Identifier: AGPL-3.0-only
// Mod 卡片「⋯ 更多」菜单的**行为**断言：打开菜单、点每一项，断言它真的调到了后端接口。
//
// 取代 tests/frontend/test_frontend_menu_actions.py 里的源码文本断言
// （原断言是"模板里传的动作名必须能在 menuAct() 的分支里 grep 到"这种纯文本比对）。
// 用户当年报的真 bug 是「点了更改角色归属没反应」—— 那只有"点了之后后端有没有被调用"
// 才证明得了。
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick } from "vue";

const mocks = vi.hoisted(() => ({
  calls: [],
  stateBox: { value: { mods: [], config: {} } },
  openFor: vi.fn(),
  showModalDialog: vi.fn(async () => true),
  showAlert: vi.fn(),
  showToast: vi.fn(),
}));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return mocks.stateBox.value;
    if (method === "known_characters") return ["角色A", "角色B"];   // 后端返回的是纯数组
    return {};
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", async () => {
  const { reactive } = await import("vue");
  return {
    settings: reactive({ allow_same_character_mods: false, efmi_injection: true }),
    settingsReady: reactive({ value: true }),
    loadSettings: vi.fn(),
    saveSetting: vi.fn(async () => ({})),
    syncConfig: vi.fn(),
  };
});
vi.mock("../src/lib/dialog.js", () => ({
  showModalDialog: mocks.showModalDialog,
  showAlert: mocks.showAlert,
  showToast: mocks.showToast,
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
}));

import AssistPage from "../src/pages/AssistPage.vue";
import ModLibraryPage from "../src/pages/ModLibraryPage.vue";
import { store } from "../src/store.js";

// 「选角色 / 选分类」窗按组件桩掉，但必须暴露 openFor —— 那就是菜单项要调用的入口。
const AssignDialogStub = defineComponent({
  name: "CharacterAssignDialog",
  setup(_props, { expose }) {
    expose({ openFor: mocks.openFor });
    return () => h("div", { "data-test": "assign-dialog" });
  },
});
const STUBS = { CharacterAssignDialog: AssignDialogStub, ConflictDialog: true };

const LIBRARY_MODS = [{ id: "m1", name: "测试皮肤", group: "", confidence: "none", path: "C:\\lib\\m1" }];
const ASSIST_MODS = [{
  id: "a1", name: "隐藏界面", kind: "assist", group: "界面功能类", is_touch: true, path: "C:\\lib\\a1",
}];

const flush = async () => {
  for (let i = 0; i < 4; i += 1) { await Promise.resolve(); await nextTick(); }
};
const callsOf = (method) => mocks.calls.filter((c) => c[0] === method);
function arrEq(a, b) {
  return a.length === b.length && a.every((v, i) => v === b[i]);
}
const calledWith = (method, ...args) => mocks.calls.some((c) => c[0] === method && arrEq(c.slice(1), args));

/** 打开某一行的「⋯」菜单（页面上每张卡右边都有一个）。 */
async function openMenu(wrapper) {
  const more = wrapper.findAll("button").find((b) => b.text() === "⋯");
  expect(more, "卡片上没有「⋯ 更多」按钮").toBeTruthy();
  await more.trigger("click");
  await flush();
}

/** 点菜单里某一项（按可见文案精确匹配）。 */
async function clickMenuItem(wrapper, text) {
  const item = wrapper.findAll("button").find((b) => b.text() === text);
  expect(item, "菜单里没有这一项：" + text + "（菜单项改了就要同步这条用例）").toBeTruthy();
  await item.trigger("click");
  await flush();
}

beforeEach(() => {
  mocks.calls.length = 0;
  mocks.openFor.mockClear();
  mocks.showModalDialog.mockReset();
  mocks.showModalDialog.mockImplementation(async () => true);
  mocks.showAlert.mockClear();
  mocks.showToast.mockClear();
  store.ready = true;
  store.covers = {};
  store.demoCovers = null;
  store.state = { mods: LIBRARY_MODS, config: { selected_mods: [] } };
  store.config = store.state.config;
  mocks.stateBox.value = store.state;
});

describe("服装 Mod 页的菜单动作（ModLibraryPage）", () => {
  const mountPage = () => mount(ModLibraryPage, { global: { stubs: STUBS } });

  it("「更改所属角色…」拉角色表并把这张卡交给选角色窗，菜单收起", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "更改所属角色…");
    expect(mocks.calls.some((c) => c[0] === "known_characters")).toBe(true);
    expect(mocks.openFor).toHaveBeenCalledTimes(1);
    expect(mocks.openFor.mock.calls[0][0].id).toBe("m1");
    expect(wrapper.text()).not.toContain("更改所属角色…");   // 菜单必须收起来
    wrapper.unmount();
  });

  it("「移到「辅助 Mod」」把类型改成 assist 并提示成功", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "移到「辅助 Mod」");
    expect(calledWith("set_mod_kind", "m1", "assist")).toBe(true);
    expect(mocks.showToast).toHaveBeenCalled();
    expect(String(mocks.showToast.mock.calls[0][0])).toContain("已移到辅助 Mod");
    wrapper.unmount();
  });

  it("「打开所在目录」传的是这张卡的真实路径（不是标签）", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "打开所在目录");
    expect(calledWith("open_path_in_explorer", "C:\\lib\\m1")).toBe(true);
    wrapper.unmount();
  });

  it("「重命名…」把用户输入的名字发给后端（不是布尔 true）", async () => {
    mocks.showModalDialog.mockResolvedValueOnce("新名字");
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "重命名…");
    expect(calledWith("rename_mod", "m1", "新名字")).toBe(true);
    wrapper.unmount();
  });

  it("「更换预览图…」调 set_mod_cover，并清缓存重新取封面", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    mocks.calls.length = 0;
    await clickMenuItem(wrapper, "更换预览图…");
    expect(calledWith("set_mod_cover", "m1")).toBe(true);
    expect(callsOf("get_mod_cover").length).toBeGreaterThan(0);
    wrapper.unmount();
  });

  it("「移出 服装 Mod」确认后调 delete_mod", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "移出 服装 Mod");
    expect(mocks.showModalDialog).toHaveBeenCalled();
    expect(calledWith("delete_mod", "m1")).toBe(true);
    wrapper.unmount();
  });

  it("「移出 服装 Mod」选了「保留在库」就什么都不动", async () => {
    mocks.showModalDialog.mockResolvedValueOnce(false);
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "移出 服装 Mod");
    expect(callsOf("delete_mod").length).toBe(0);
    wrapper.unmount();
  });

  it("「彻底删除…」要拿到用户输入的 ok 才真删", async () => {
    mocks.showModalDialog.mockResolvedValueOnce("ok");
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "彻底删除…");
    expect(calledWith("purge_mod", "m1", "ok")).toBe(true);
    wrapper.unmount();
  });

  it("卡片上的黄色「未识别 · 点此选角色」不打开浮层也能选角色（把这张卡自己传进去）", async () => {
    const wrapper = mountPage();
    await flush();
    const badge = wrapper.findAll("span").find((s) => s.text() === "未识别 · 点此选角色");
    expect(badge, "未识别角标没渲染出来").toBeTruthy();
    await badge.trigger("click");
    await flush();
    expect(mocks.calls.some((c) => c[0] === "known_characters")).toBe(true);
    expect(mocks.openFor).toHaveBeenCalledTimes(1);
    expect(mocks.openFor.mock.calls[0][0].id).toBe("m1");
    wrapper.unmount();
  });

  it("本地异常不许被空 catch 吞掉：控制台留痕 + 界面明说「这个操作没能完成」", async () => {
    const errorSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    mocks.showModalDialog.mockRejectedValueOnce(new Error("boom"));
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "重命名…");
    expect(errorSpy).toHaveBeenCalled();
    expect(mocks.showAlert).toHaveBeenCalledWith("这个操作没能完成", "boom");
    wrapper.unmount();
  });
});

describe("辅助 Mod 页的菜单动作（AssistPage）", () => {
  beforeEach(() => {
    store.state = { mods: ASSIST_MODS, config: { selected_mods: [] } };
    store.config = store.state.config;
    mocks.stateBox.value = store.state;
  });
  const mountPage = () => mount(AssistPage, { global: { stubs: STUBS } });

  it("「更改分类…」交给选分类窗，且传的是带 kind=assist 的完整那一条", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "更改分类…");
    expect(mocks.openFor).toHaveBeenCalledTimes(1);
    expect(mocks.openFor.mock.calls[0][0].id).toBe("a1");
    expect(mocks.openFor.mock.calls[0][0].kind).toBe("assist");
    wrapper.unmount();
  });

  it("「移到「服装 Mod」」把类型改成 character", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "移到「服装 Mod」");
    expect(calledWith("set_mod_kind", "a1", "character")).toBe(true);
    wrapper.unmount();
  });

  it("「更新到最新版」只对触摸 Mod 显示，点了调 jiggle_update", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    expect(wrapper.findAll("button").some((b) => b.text() === "更新到最新版")).toBe(true);
    await clickMenuItem(wrapper, "更新到最新版");
    expect(callsOf("jiggle_update").length).toBe(1);
    wrapper.unmount();

    // 不是触摸 Mod（is_touch 假）时这一项不该出现
    const plain = [{ id: "a2", name: "普通辅助", kind: "assist", group: "界面功能类", is_touch: false }];
    store.state = { mods: plain, config: { selected_mods: [] } };
    mocks.stateBox.value = store.state;
    const second = mountPage();
    await flush();
    await openMenu(second);
    expect(second.findAll("button").some((b) => b.text() === "更新到最新版")).toBe(false);
    second.unmount();
  });

  it("「打开所在目录」传真实路径", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "打开所在目录");
    expect(calledWith("open_path_in_explorer", "C:\\lib\\a1")).toBe(true);
    wrapper.unmount();
  });

  it("「重命名…」把输入的名字发给后端", async () => {
    mocks.showModalDialog.mockResolvedValueOnce("改名后");
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "重命名…");
    expect(calledWith("rename_mod", "a1", "改名后")).toBe(true);
    wrapper.unmount();
  });

  it("「更换预览图…」调 set_mod_cover", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "更换预览图…");
    expect(calledWith("set_mod_cover", "a1")).toBe(true);
    wrapper.unmount();
  });

  it("「移出 辅助 Mod」确认后调 delete_mod", async () => {
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "移出 辅助 Mod");
    expect(calledWith("delete_mod", "a1")).toBe(true);
    wrapper.unmount();
  });

  it("「彻底删除…」拿到 ok 才调 purge_mod", async () => {
    mocks.showModalDialog.mockResolvedValueOnce("ok");
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "彻底删除…");
    expect(calledWith("purge_mod", "a1", "ok")).toBe(true);
    wrapper.unmount();
  });

  it("本地异常不许被空 catch 吞掉（辅助页同一处理）", async () => {
    const errorSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    mocks.showModalDialog.mockRejectedValueOnce(new Error("kaboom"));
    const wrapper = mountPage();
    await flush();
    await openMenu(wrapper);
    await clickMenuItem(wrapper, "移出 辅助 Mod");
    expect(errorSpy).toHaveBeenCalled();
    expect(mocks.showAlert).toHaveBeenCalledWith("这个操作没能完成", "kaboom");
    wrapper.unmount();
  });
});
