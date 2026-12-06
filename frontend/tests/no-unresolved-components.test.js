// SPDX-License-Identifier: AGPL-3.0-only
// 模板里用到的组件**必须 import** —— 这条现在靠"真挂载"证明，不再读源码正则。
//
// 取代 tests/frontend/test_frontend_components.py（它读 .vue 文本、用正则比对标签与 import 语句）。
// 事故复述（2026-10-03 真因）：ModLibraryPage.vue 的模板里一直写着
//   <CharacterAssignDialog ref="assignRef" />  却没有 import 它
// ⇒ Vue 当成"未知自定义元素"：弹窗永不渲染；assignRef.value 拿到的是 DOM 元素，
//   调 openFor() 抛 TypeError，被当场 catch 吞掉，用户只看到"点了没反应"。
// 生产构建对未解析组件**静默跳过**（只有 dev 才 warn），所以只能用测试钉住。
//
// 断言只碰**结构、状态与后端调用**，不比对任何界面文案（改措辞不该让它们红）：
//   ① 挂载后 HTML 里没有"未解析组件的标签被当成原生元素渲染出来"；
//   ② Vue 没报 Failed to resolve component；
//   ③ 两个页面真的能把「归类」弹窗打开：ref 是组件实例、两个下拉与其选项来自后端数据。
// 只靠源码形态才能穷尽确认的那份契约（v-if 关着的分支挂载时根本不渲染）放在
// tests/architecture/test_frontend_component_imports.py，一条断言。
import { mount } from "@vue/test-utils";
import { defineComponent, h, nextTick, resolveComponent } from "vue";
import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("../src/lib/bridge.js", () => ({
  call: vi.fn(async () => ({})),
  waitForBridge: vi.fn(async () => true),
  bridgeReady: () => true,
  reportFrontendError: () => {},
}));
vi.mock("../src/lib/settings.js", () => ({
  settings: {},
  loadSettings: vi.fn(async () => {}),
  saveSetting: vi.fn(),
  syncConfig: vi.fn(),
}));
vi.mock("../src/lib/importMod.js", () => ({ dragHasFiles: () => false, importDroppedFile: vi.fn() }));
vi.mock("../src/lib/announce.js", () => ({ normalizeAnnouncements: () => [] }));

import { call } from "../src/lib/bridge.js";
// dialog.js 是纯状态模块（不碰桥），**不要** mock：DialogHost / ToastHost 要真的渲染出来。
import { showModalDialog, showToast, uiState } from "../src/lib/dialog.js";
import { store } from "../src/store.js";
import { applyLang } from "../src/lib/i18n.js";
import CharacterAssignDialog from "../src/components/CharacterAssignDialog.vue";

const PAGES = import.meta.glob("../src/pages/*.vue", { eager: true });
const COMPONENTS = import.meta.glob("../src/components/**/*.vue", { eager: true });
const OVERLAY = import.meta.glob("../src/overlay/*.vue", { eager: true });

// jsdom 没有布局/滚动，也没有 IntersectionObserver：补最小的壳，别让被测组件挂在环境上。
class FakeObserver { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } }
globalThis.IntersectionObserver = globalThis.IntersectionObserver || FakeObserver;
globalThis.ResizeObserver = globalThis.ResizeObserver || FakeObserver;
Element.prototype.scrollTo = Element.prototype.scrollTo || function scrollTo() {};
Element.prototype.scrollIntoView = Element.prototype.scrollIntoView || function scrollIntoView() {};

// 原生标签白名单：出现在渲染结果里不算"未解析组件"。
const NATIVE_TAGS = new Set([
  "html", "head", "body", "base", "link", "meta", "style", "title", "script", "noscript",
  "div", "span", "p", "a", "img", "br", "hr", "b", "i", "u", "s", "em", "strong", "small",
  "sub", "sup", "code", "pre", "kbd", "samp", "var", "mark", "abbr", "cite", "q", "blockquote",
  "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "dl", "dt", "dd", "figure", "figcaption",
  "table", "thead", "tbody", "tfoot", "tr", "td", "th", "caption", "colgroup", "col",
  "form", "label", "input", "textarea", "button", "select", "option", "optgroup", "datalist",
  "output", "progress", "meter", "fieldset", "legend", "details", "summary", "dialog",
  "video", "audio", "source", "track", "canvas", "map", "area", "iframe", "embed", "object",
  "param", "picture", "svg", "path", "circle", "rect", "line", "polyline", "polygon", "g",
  "defs", "use", "symbol", "text", "tspan", "clippath", "mask", "pattern", "lineargradient",
  "radialgradient", "stop", "filter", "fegaussianblur", "ellipse",
  "section", "article", "aside", "header", "footer", "main", "nav", "hgroup", "address",
  "time", "wbr", "ruby", "rt", "rp", "bdi", "bdo", "data", "dfn", "ins", "del", "menu", "search",
  // Vue 内置
  "template", "slot", "component", "transition", "transitiongroup", "keepalive",
  "teleport", "suspense", "fragment",
]);

/**
 * 一段渲染结果"有没有未解析的组件"。
 * 判据取两条，都是真挂载才能拿到的信号：
 *   * Vue 在 dev 模式下的 "Failed to resolve component" 警告；
 *   * HTML 里出现了原生标签白名单以外、又不是真组件渲染出来的标签名。
 */
function unresolvedProblems(html, warns) {
  const problems = [];
  for (const w of warns) {
    if (/Failed to resolve component/i.test(w)) problems.push("Vue 警告：" + w.split("\n")[0]);
  }
  for (const match of html.matchAll(/<([A-Za-z][\w-]*)/g)) {
    const tag = match[1].toLowerCase();
    if (!NATIVE_TAGS.has(tag)) problems.push("渲染出未解析的标签 <" + tag + ">");
  }
  return problems;
}

// 每个文件怎么让它"真的把模板渲染出来"（缺省：直接挂载即可）。
// 根节点是 v-if 的弹窗类组件必须在这里驱动一下，否则空挂载等于没测。
const PROPS = {
  "SettingPath.vue": { k: "library_path" },
  "SettingPathBrowse.vue": { k: "library_path" },
  "SettingSelect.vue": { k: "theme" },
  "SettingSwitch.vue": { k: "first_run" },
  "TextField.vue": { modelValue: "" },
  "Switch.vue": { modelValue: false },
  "ConflictDialog.vue": { groups: [{ checked_at: "2026-01-01 00:00", mods: [{ id: "a", name: "A", slot: "head" }] }] },
};

const DRIVE = {
  // 浮层宿主：靠 lib/dialog.js 的命令式 API 把内容推上去，再让它们渲染
  "DialogHost.vue": async () => {
    showModalDialog({ title: "标题", message: "正文", okText: "好", showCancel: true });
    await nextTick();
  },
  "ToastHost.vue": async () => {
    showToast("提示一条", "success");
    await nextTick();
  },
  // 设置浮窗：store.settingsOpen 为真才会渲染（里面是真的 SettingsPage / AboutPage）
  "SettingsDialog.vue": async () => {
    store.settingsOpen = true;
    store.settingsMode = "settings";
    await nextTick();
  },
  // 「归类」弹窗：openFor 之后才渲染两个下拉
  "CharacterAssignDialog.vue": async (wrapper) => {
    await wrapper.vm.openFor({ id: "m1", name: "测试 Mod", kind: "character", group: "" });
    await nextTick();
  },
  // 「待确认角色」弹窗：后端有待办才会渲染
  "CharacterPickerDialog.vue": async (wrapper) => {
    await wrapper.vm.reload();
    await nextTick();
  },
  // 新手引导：modelValue 为真才渲染
  "OnboardingTour.vue": async () => {
    store.tab = "library";
    await nextTick();
  },
};

/** 挂载一个组件，收集它的 Vue 警告与渲染结果。 */
async function mountAndRender(Comp, props) {
  const warns = [];
  const warnSpy = vi.spyOn(console, "warn").mockImplementation((...args) => {
    warns.push(args.map((a) => (a instanceof Error ? a.message : String(a))).join(" "));
  });
  let wrapper = null;
  try {
    wrapper = mount(Comp, { props: props || {}, attachTo: document.body });
    const drive = DRIVE[Comp.__file ? Comp.__file.split(/[\\/]/).pop() : ""];
    if (drive) await drive(wrapper);
    await nextTick();
    return { wrapper, warns, html: wrapper.html() };
  } catch (e) {
    return { wrapper, warns, html: "", mountError: e };
  } finally {
    warnSpy.mockRestore();
  }
}

function reportFor(name, issues, mountError) {
  if (mountError) return name + " 挂载就抛了：" + (mountError && mountError.message);
  return issues.length ? name + "：" + issues.join("；") : "";
}

beforeEach(() => {
  applyLang("zh");
  store.state = {};
  store.ready = false;
  store.tab = "library";
  store.settingsOpen = false;
  store.settingsMode = "settings";
  store.settingsSection = "general";
  uiState.toasts.splice(0, uiState.toasts.length);
  uiState.dialog = null;
  vi.mocked(call).mockImplementation(async (method) => {
    if (method === "pending_characters") {
      return { pending: [{ id: "1", name: "认不出", confidence: "none", candidates: ["澄闪"] }], known: ["澄闪"] };
    }
    if (method === "known_characters") return ["澄闪", "陈"];
    return {};
  });
});

describe("模板里用到的组件都真的解析出来了（真挂载）", () => {
  it("9 个页面组件：渲染结果里没有未解析的标签，Vue 也没报 Failed to resolve component", async () => {
    const failures = [];
    for (const [path, mod] of Object.entries(PAGES)) {
      const { wrapper, warns, html, mountError } = await mountAndRender(mod.default, {});
      if (!mountError) {
        const name = path.split("/").pop();
        const issues = unresolvedProblems(html, warns);
        if (issues.length) failures.push(reportFor(name, issues));
        // 页面必须真的渲染出东西来 —— 空的 html 说明这段检查什么也没覆盖
        if (!mountError && html.replace(/<[^>]*>/g, "").trim().length < 2) {
          failures.push(name + "：渲染结果是空的，这条用例没覆盖到它的模板");
        }
      } else {
        failures.push(reportFor(path, [], mountError));
      }
      if (wrapper) wrapper.unmount();
    }
    expect(failures).toEqual([]);
  });

  it("其余组件（含浮层、弹窗宿主）同样没有未解析的组件", async () => {
    const failures = [];
    for (const [path, mod] of Object.entries({ ...COMPONENTS, ...OVERLAY })) {
      const name = path.split("/").pop();
      const props = PROPS[name] || {};
      if (name === "OnboardingTour.vue") {
        props.steps = [{ title: "第一步", body: "正文", target: "" }];
        props.modelValue = true;
      }
      const { wrapper, warns, html, mountError } = await mountAndRender(mod.default, props);
      if (mountError) {
        failures.push(reportFor(path, [], mountError));
      } else {
        failures.push(reportFor(path, unresolvedProblems(html, warns)));
        // 根节点是 v-if 的弹窗必须被 DRIVE 真正打开：空渲染等于这条用例什么都没测
        if (DRIVE[name] && html.replace(/<[^>]*>/g, "").trim().length < 2) {
          failures.push(path + "：DRIVE 没把它渲染出来（空 HTML），这条用例没覆盖到模板");
        }
      }
      if (wrapper) wrapper.unmount();
    }
    expect(failures.filter(Boolean)).toEqual([]);
  });

  it("自检：模板里漏 import 时这套检查确实会红（与当初那次事故同型）", async () => {
    // 复刻 Vue 对未解析组件的处理：resolveComponent 拿不到就返回字符串，标签照样进 DOM。
    const Broken = defineComponent({
      name: "BrokenHost",
      render() {
        return h("div", [h(resolveComponent("CharacterAssignDialog"))]);
      },
    });
    const { warns, html } = await mountAndRender(Broken, {});
    expect(unresolvedProblems(html, warns)).not.toEqual([]);
    expect(unresolvedProblems(html, warns).join("\n")).toMatch(/characterassigndialog/i);
  });
});

describe("「归类」弹窗：两个页面都真的能把弹窗打开（2026-10-03 事故的行为版）", () => {
  it("ModLibraryPage：⋯ 菜单里点「更换所属角色」→ 归类弹窗被真的打开（组件实例 + 两栏下拉）", async () => {
    const ModLibraryPage = PAGES["../src/pages/ModLibraryPage.vue"].default;
    const wrapper = mount(ModLibraryPage, { attachTo: document.body });
    const mod = { id: "42", name: "测试服装", kind: "character", group: "" };
    store.state.mods = [mod];

    await wrapper.vm.menuAct("assign", mod);
    await nextTick();

    // ① ref 拿到的是**组件实例**（漏 import 时是 DOM 元素，openFor 直接不存在 → 这两条红）
    const dialog = wrapper.findComponent(CharacterAssignDialog);
    expect(dialog.exists()).toBe(true);
    expect(typeof dialog.vm.openFor).toBe("function");
    // ② 弹窗真的渲染了（漏 import 时只剩一个空的自定义标签）
    expect(dialog.find(".card-head").exists()).toBe(true);
    // ③ 两栏下拉都在，第二栏的选项来自后端 known_characters（数据流，不是文案）
    const selects = dialog.findAll("select");
    expect(selects).toHaveLength(2);
    expect(selects[1].findAll("option").map((o) => o.element.value).filter(Boolean))
      .toEqual(["澄闪", "陈"]);
    // ④ 没有走"弹窗没准备好"那条告警分支（唯一的表现是 uiState 里冒出弹窗）
    expect(uiState.dialog).toBeNull();
    wrapper.unmount();
  });

  it("AssistPage：⋯ 菜单里点「更改角色归属」→ 弹窗按「辅助」打开，第二栏是分组（初始值取 mod.group）", async () => {
    const AssistPage = PAGES["../src/pages/AssistPage.vue"].default;
    const wrapper = mount(AssistPage, { attachTo: document.body });
    const mod = { id: "43", name: "测试辅助", kind: "assist", group: "界面功能类" };
    store.state.mods = [mod];
    // menuAct 从 menu.value 取当前操作对象（⋯ 菜单就是这么设的）
    wrapper.vm.menu = { id: "43", name: "测试辅助", kind: "assist" };

    await wrapper.vm.menuAct("assign");
    await nextTick();

    const dialog = wrapper.findComponent(CharacterAssignDialog);
    expect(dialog.exists()).toBe(true);
    expect(typeof dialog.vm.openFor).toBe("function");
    const selects = dialog.findAll("select");
    expect(selects).toHaveLength(2);
    // 辅助 Mod：第一栏是 assist，第二栏初始值 = 它当前的分组（不是角色名）
    expect(selects[0].element.value).toBe("assist");
    expect(selects[1].element.value).toBe("界面功能类");
    expect(uiState.dialog).toBeNull();
    wrapper.unmount();
  });
});