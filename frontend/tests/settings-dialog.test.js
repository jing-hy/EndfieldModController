// SPDX-License-Identifier: AGPL-3.0-only
// 设置浮窗的**行为**断言：真挂载 SettingsDialog.vue / SettingsPage.vue，看渲染与点击结果。
//
// 取代 tests/frontend/test_frontend_settings_dialog.py 里的源码文本断言
// （原断言是"SettingsDialog.vue 里有没有 data-mc-id=\"settings:about\" 这行字"）。
// 这里改成：打开浮窗 → 8 个分类真的渲染出来 → 点分类/说明/关闭 → store 与界面跟着变。
//
// 唯一保留在 pytest 的是两条**纯 CSS 不变量**（z-index 40 < DialogHost 的 50、背景 backdrop-filter
// blur）：SFC 的 <style> 在 vitest 里不注入（css:false），jsdom 拿不到计算样式，行为层无从断言。
import { mount } from "@vue/test-utils";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent, h, nextTick } from "vue";

const mocks = vi.hoisted(() => ({
  calls: [],
  stateBox: { value: { mods: [], config: {} } },
  saveSetting: vi.fn(async () => ({})),
}));

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async (method, ...args) => {
    mocks.calls.push([method, ...args]);
    if (method === "get_state") return mocks.stateBox.value;
    if (method === "get_app_info") return { version: "1.2.3", edition: "full" };
    if (method === "debug_info") return { version: "1.2.3", edition_label: "完整版", os: "Windows", arch: "x64" };
    if (method === "ui_api_status") return { running: false };
    if (method === "get_download_settings") return { lines: [], status: {} };
    return {};
  }),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", async () => {
  const { reactive } = await import("vue");
  return {
    settings: reactive({
      use_builtin_runtime: true, ui_api_enabled: false, ui_api_port: 0,
      log_retention_days: 14, ui_background_opacity: 80, update_channel: "stable",
      mod_backup_dir: "", poser_loader_vulkan: false,
    }),
    settingsReady: reactive({ value: true }),
    loadSettings: vi.fn(),
    saveSetting: mocks.saveSetting,
    syncConfig: vi.fn(),
  };
});
vi.mock("../src/lib/dialog.js", () => ({
  showModalDialog: vi.fn(async () => true),
  showAlert: vi.fn(),
  showToast: vi.fn(),
  showProgressToast: vi.fn(),
  hideProgressToast: vi.fn(),
}));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));

import App from "../src/App.vue";
import AboutPage from "../src/pages/AboutPage.vue";
import LaunchPage from "../src/pages/LaunchPage.vue";
import SettingsPage from "../src/pages/SettingsPage.vue";
import SettingsDialog from "../src/components/SettingsDialog.vue";
import { i18n, applyLang } from "../src/lib/i18n.js";
import { PAGE_IDS, backToSettings, closeSettings, openSettings, showAbout, store } from "../src/store.js";

const SETTINGS_SECTIONS = ["maintenance", "general", "appearance", "downloads", "paths", "webserver", "about"];

const flush = async () => {
  for (let i = 0; i < 4; i += 1) { await Promise.resolve(); await nextTick(); }
};
const sameArg = (a, b) => (
  a && b && typeof a === "object" && typeof b === "object"
    ? JSON.stringify(a) === JSON.stringify(b)
    : a === b
);
const calledWith = (method, ...args) => mocks.calls.some(
  (c) => c[0] === method && c.length - 1 === args.length && args.every((v, i) => sameArg(c[i + 1], v)),
);

// 浮窗骨架用例：设置正文与说明页桩掉，只测浮窗本身。
const SettingsPageStub = defineComponent({
  name: "SettingsPage",
  setup: () => () => h("div", { "data-test": "settings-page" }, "设置正文桩"),
});
const AboutPageStub = defineComponent({
  name: "AboutPage",
  setup: () => () => h("div", { "data-test": "about-page" }, "说明正文桩"),
});

const mountDialog = (stubPages = true) => mount(SettingsDialog, {
  global: { stubs: stubPages ? { SettingsPage: SettingsPageStub, AboutPage: AboutPageStub } : {} },
});

beforeAll(() => {
  // jsdom 没实现元素的 scrollTo；设置正文点分类时会滚到锚点（行为无关紧要，补个空实现即可）
  Element.prototype.scrollTo = () => {};
});

beforeEach(() => {
  mocks.calls.length = 0;
  mocks.saveSetting.mockClear();
  applyLang("zh");
  store.ready = false;
  store.state = {};
  store.config = {};
  store.settingsOpen = false;
  store.settingsMode = "settings";
  store.settingsSection = "maintenance";
  mocks.stateBox.value = store.state;
});

describe("设置浮窗骨架（SettingsDialog）", () => {
  it("没打开时不渲染任何浮层；打开后才出现应用内窗口", async () => {
    const wrapper = mountDialog();
    await nextTick();
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false);

    openSettings();
    await flush();
    const overlay = wrapper.find('[role="dialog"]');
    expect(overlay.exists()).toBe(true);
    expect(overlay.attributes("aria-label")).toBe("设置");
    expect(wrapper.find('[data-test="settings-page"]').exists()).toBe(true);
    wrapper.unmount();
  });

  it("左栏渲染 7 个独立分类（维护与诊断置顶）、底部「说明」入口与关闭按钮", async () => {
    openSettings();
    const wrapper = mountDialog();
    await flush();
    const navButtons = wrapper.findAll('[data-mc-id^="settings:section:"]');
    expect(navButtons.map((b) => b.attributes("data-mc-id"))).toEqual(
      SETTINGS_SECTIONS.map((id) => "settings:section:" + id),
    );
    const text = wrapper.text();
    for (const label of ["维护与诊断", "通用", "外观", "下载", "路径", "Web 服务", "关于"]) {
      expect(text).toContain(label);
    }
    expect(wrapper.find('[data-mc-id="settings:about"]').exists()).toBe(true);
    expect(wrapper.find('[data-mc-id="settings:close"]').exists()).toBe(true);
    wrapper.unmount();
  });

  it("点「通用」把 store.settingsSection 切过去并高亮该项", async () => {
    openSettings();
    const wrapper = mountDialog();
    await flush();
    const general = wrapper.find('[data-mc-id="settings:section:general"]');
    await general.trigger("click");
    await flush();
    expect(store.settingsSection).toBe("general");
    expect(general.attributes("aria-current")).toBe("true");
    expect(general.classes()).toContain("active");
    // 其它项不再高亮（同时只该有一个当前项）
    const current = wrapper.findAll('[data-mc-id^="settings:section:"]')
      .filter((b) => b.attributes("aria-current") === "true");
    expect(current.map((b) => b.attributes("data-mc-id"))).toEqual(["settings:section:general"]);
    wrapper.unmount();
  });

  it("带分类打开（引导第 4 步 / #settings 深链）时该项就是高亮项", async () => {
    openSettings("maintenance");
    const wrapper = mountDialog();
    await flush();
    await flush();
    expect(wrapper.find('[data-mc-id="settings:section:maintenance"]').attributes("aria-current")).toBe("true");
    wrapper.unmount();
  });

  it("点关闭按钮收起浮窗", async () => {
    openSettings();
    const wrapper = mountDialog();
    await flush();
    await wrapper.find('[data-mc-id="settings:close"]').trigger("click");
    await flush();
    expect(store.settingsOpen).toBe(false);
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false);
    wrapper.unmount();
  });

  it("Esc 也能收起浮窗", async () => {
    openSettings();
    const wrapper = mountDialog();
    await flush();
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    await flush();
    expect(store.settingsOpen).toBe(false);
    expect(wrapper.find('[role="dialog"]').exists()).toBe(false);
    wrapper.unmount();
  });

  it("点「说明」在同一浮窗内切换内容，再「返回设置」回到设置", async () => {
    openSettings();
    const wrapper = mountDialog();
    await flush();
    await wrapper.find('[data-mc-id="settings:about"]').trigger("click");
    await flush();
    expect(store.settingsMode).toBe("about");
    expect(wrapper.find('[data-test="about-page"]').exists()).toBe(true);
    expect(wrapper.find('[data-mc-id="settings:back"]').exists()).toBe(true);

    await wrapper.find('[data-mc-id="settings:back"]').trigger("click");
    await flush();
    expect(store.settingsMode).toBe("settings");
    expect(wrapper.find('[data-test="settings-page"]').exists()).toBe(true);
    expect(wrapper.find('[data-test="about-page"]').exists()).toBe(false);
    wrapper.unmount();
  });

  it("底部显示后端版本号（get_app_info）", async () => {
    store.ready = true;
    openSettings();
    const wrapper = mountDialog();
    await flush();
    expect(wrapper.text()).toContain("v1.2.3");
    wrapper.unmount();
  });

  it("行内真的挂载了设置正文：四个必需分类的分区内容都在浮窗里", async () => {
    openSettings();
    const wrapper = mountDialog(false);          // 不桩页面：正文真的渲染进浮窗
    await flush();
    for (const id of ["general", "paths", "downloads", "maintenance"]) {
      expect(wrapper.find("#settings-section-" + id).exists(), "浮窗里缺少分区 " + id).toBe(true);
    }
    wrapper.unmount();
  });
});

describe("设置正文（SettingsPage）", () => {
  const mountPage = () => mount(SettingsPage);

  it("7 个分区按独立切页显示：一次只展示当前选中的那一个分区", async () => {
    const wrapper = mountPage();
    await flush();
    const visibleIds = () => wrapper
      .findAll('section[id^="settings-section-"]')
      .filter((s) => s.element.style.display !== "none")
      .map((s) => s.attributes("id"));
    expect(visibleIds()).toEqual(["settings-section-maintenance"]);

    store.settingsSection = "paths";
    await flush();
    expect(visibleIds()).toEqual(["settings-section-paths"]);
    wrapper.unmount();
  });

  it("维护与诊断首屏同时包含「还原游戏本体」与「导出诊断包」两个常用主操作", async () => {
    const wrapper = mountPage();
    await flush();
    const restoreBtn = wrapper.find("#game-restore-btn");
    const exportBtn = wrapper.find("#export-log-btn");
    expect(restoreBtn.exists()).toBe(true);
    expect(restoreBtn.text()).toContain("还原游戏本体");
    expect(exportBtn.exists()).toBe(true);
    expect(exportBtn.text()).toContain("导出诊断包");
    const section = wrapper.find("#settings-section-maintenance");
    expect(section.element.contains(restoreBtn.element)).toBe(true);
    expect(section.element.contains(exportBtn.element)).toBe(true);
    wrapper.unmount();
  });

  it("MaaEnd 那几项设置都在（背景图 / 日志清理 / Web 服务 / 运行环境 / 关于 / 许可）", async () => {
    const wrapper = mountPage();
    await flush();
    const text = wrapper.text();
    for (const keyword of [
      "背景图片", "背景不透明度", "启动时自动清理日志", "保留天数",
      "本机 Web 服务", "运行环境", "关于 终末地 Mod 管理器", "许可与致谢",
    ]) {
      expect(text, "设置里缺少「" + keyword + "」").toContain(keyword);
    }
    wrapper.unmount();
  });

  it("「选择图片…」接到 choose_background_image", async () => {
    const wrapper = mountPage();
    await flush();
    const btn = wrapper.findAll("button").find((b) => b.text() === "选择图片…");
    expect(btn).toBeTruthy();
    await btn.trigger("click");
    await flush();
    expect(calledWith("choose_background_image")).toBe(true);
    wrapper.unmount();
  });

  it("Web 服务开关写 ui_api_enabled 并把服务状态重新拉一遍", async () => {
    const wrapper = mountPage();
    await flush();
    mocks.calls.length = 0;
    const row = wrapper.findAll(".switch-row").find((r) => r.text().includes("启用 Web 服务"));
    expect(row, "没有找到 Web 服务开关行").toBeTruthy();
    await row.trigger("click");
    await flush();
    expect(mocks.saveSetting).toHaveBeenCalledWith("ui_api_enabled", true);
    expect(mocks.calls.some((c) => c[0] === "ui_api_status")).toBe(true);
    wrapper.unmount();
  });

  it("Mod 备份仓大小经 humanSize 渲染（漏 import 会整张卡渲染失败）", async () => {
    store.state = { mods: [], config: {}, mod_backup: { count: 3, bytes: 2048 } };
    const wrapper = mountPage();
    await flush();
    expect(wrapper.text()).toContain("3 个");
    expect(wrapper.text()).toContain("2.0 KB");
    wrapper.unmount();
  });

  it("底色与强调色分开选：点「紫罗兰」立刻生效并落盘", async () => {
    const wrapper = mountPage();
    await flush();
    const violet = wrapper.find('[data-mc-id="theme-accent:violet"]');
    expect(violet.exists()).toBe(true);
    await violet.trigger("click");
    await flush();
    expect(store.themeAccent).toBe("violet");
    expect(document.documentElement.getAttribute("data-theme-accent")).toBe("violet");
    expect(mocks.calls.some((c) => c[0] === "save_config" && c[1] && c[1].theme_accent === "violet")).toBe(true);
    wrapper.unmount();
  });

  it("语言按钮（data-mc-id=language:en）切英文并落盘", async () => {
    const wrapper = mountPage();
    await flush();
    const en = wrapper.find('[data-mc-id="language:en"]');
    expect(en.exists()).toBe(true);
    await en.trigger("click");
    await flush();
    expect(i18n.lang).toBe("en");
    expect(calledWith("save_config", { language: "en" })).toBe(true);
    applyLang("zh");
    wrapper.unmount();
  });
});

describe("轻量版按 edition 分支", () => {
  it("设置页：lite 下不渲染 ReShade / DLSS5 卡片，并说明轻量版省了什么", async () => {
    store.state = { mods: [], config: {}, edition: "lite" };
    const lite = mount(SettingsPage);
    await flush();
    // 断的是"那一行开关在不在"（结构），不是卡片标题怎么措辞
    expect(lite.text()).not.toContain("自动停用喂帧组件");
    expect(lite.text()).toContain("轻量版");
    lite.unmount();

    store.state = { mods: [], config: {}, edition: "full" };
    const full = mount(SettingsPage);
    await flush();
    expect(full.text()).toContain("自动停用喂帧组件");
    full.unmount();
  });

  it("启动页：lite 下 ReShade 那组开关不渲染，但统一面板 / 快捷键锁定两版都有", async () => {
    store.state = { mods: [], config: {}, edition: "lite" };
    const lite = mount(LaunchPage);
    await flush();
    expect(lite.text()).not.toContain("禁用 ReShade 注入");
    expect(lite.text()).not.toContain("DLSS5 神经渲染");
    expect(lite.text()).not.toContain("第一人称视角");
    expect(lite.text()).toContain("统一面板");
    expect(lite.text()).toContain("Mod 快捷键锁定");
    lite.unmount();

    store.state = { mods: [], config: {}, edition: "full" };
    const full = mount(LaunchPage);
    await flush();
    expect(full.text()).toContain("禁用 ReShade 注入");
    expect(full.text()).toContain("DLSS5 神经渲染");
    full.unmount();
  });

  it("说明页：lite 下换成轻量版分支文案，并保留两版切换的说明", async () => {
    store.state = { mods: [], config: {}, edition: "lite" };
    const lite = mount(AboutPage);
    await flush();
    expect(lite.text()).toContain("轻量版：只保留换装与插件");
    expect(lite.text()).toContain("完整版与轻量版怎么切换");
    expect(lite.text()).not.toContain("当前路线：三件套");
    lite.unmount();

    store.state = { mods: [], config: {}, edition: "full" };
    const full = mount(AboutPage);
    await flush();
    expect(full.text()).toContain("当前路线：三件套");
    full.unmount();
  });
});

describe("浮窗状态机与页面白名单（store）", () => {
  it("页面列表恰好 6 项，设置与说明不再是页面", () => {
    expect(PAGE_IDS).toEqual(["library", "assist", "store", "downloads", "dependencies", "launch"]);
    expect(PAGE_IDS).not.toContain("settings");
    expect(PAGE_IDS).not.toContain("about");
  });

  it("openSettings 默认打开「设置」，非法分类不覆盖当前分类", () => {
    store.settingsSection = "paths";
    openSettings();
    expect(store.settingsOpen).toBe(true);
    expect(store.settingsMode).toBe("settings");
    expect(store.settingsSection).toBe("paths");

    openSettings("不存在的分类");
    expect(store.settingsSection).toBe("paths");

    openSettings("maintenance");
    expect(store.settingsSection).toBe("maintenance");
  });

  it("closeSettings 关闭并把模式复位成设置", () => {
    showAbout();
    closeSettings();
    expect(store.settingsOpen).toBe(false);
    expect(store.settingsMode).toBe("settings");
  });

  it("showAbout 在同一浮窗里打开说明，backToSettings 回到设置并保留分类", () => {
    openSettings("downloads");
    showAbout();
    expect(store.settingsOpen).toBe(true);
    expect(store.settingsMode).toBe("about");
    backToSettings();
    expect(store.settingsMode).toBe("settings");
    expect(store.settingsSection).toBe("downloads");
  });
});

describe("侧栏入口（App.vue）", () => {
  const SettingsDialogStub = defineComponent({
    name: "SettingsDialog",
    setup: () => () => h("div", { "data-test": "settings-dialog" },
      store.settingsOpen ? "浮窗已打开" : "浮窗关闭"),
  });
  const APP_STUBS = {
    UpdateBadge: true, DialogHost: true, OnboardingTour: true, CharacterPickerDialog: true,
    ToastHost: true, SettingsDialog: SettingsDialogStub, ModLibraryPage: true, AssistPage: true,
    StorePage: true, DownloadsPage: true, DepsPage: true, LaunchPage: true, UiPreviewPage: true,
  };
  const mountApp = () => mount(App, { global: { stubs: APP_STUBS } });

  it("侧栏只有 6 个页签，且与 PAGE_IDS 一一对应（设置/说明不占页面）", async () => {
    const wrapper = mountApp();
    await flush();
    const ids = wrapper.findAll('[data-mc-id^="tab:"]').map((b) => b.attributes("data-mc-id"));
    expect(ids).toEqual(PAGE_IDS.map((id) => "tab:" + id));
    expect(ids).not.toContain("tab:settings");
    expect(ids).not.toContain("tab:about");
    wrapper.unmount();
  });

  it("底部设置按钮（稳定 id + settings:open）点一下把浮窗打开", async () => {
    const wrapper = mountApp();
    await flush();
    const btn = wrapper.find("#settings-btn");
    expect(btn.exists()).toBe(true);
    expect(btn.attributes("data-mc-id")).toBe("settings:open");
    // 浮窗组件必须真的挂在 App 里（否则点了什么都不出），且它的显隐由 store 驱动
    expect(wrapper.find('[data-test="settings-dialog"]').text()).toBe("浮窗关闭");
    await btn.trigger("click");
    await flush();
    expect(store.settingsOpen).toBe(true);
    expect(wrapper.find('[data-test="settings-dialog"]').text()).toBe("浮窗已打开");
    wrapper.unmount();
  });

  it("侧栏不再有主题菜单（主题只剩设置里一个入口）", async () => {
    const wrapper = mountApp();
    await flush();
    const text = wrapper.text();
    for (const leftover of ["主题", "琥珀", "青蓝", "紫罗兰", "翡翠"]) {
      expect(text).not.toContain(leftover);
    }
    expect(wrapper.findAll('[data-mc-id^="theme"]')).toHaveLength(0);
    wrapper.unmount();
  });
});
