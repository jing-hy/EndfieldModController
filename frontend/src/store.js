// SPDX-License-Identifier: AGPL-3.0-only
// 全局状态：与后端 get_state() 的返回同构，页面组件只读它 + 调后端后刷新。
import { reactive } from "vue";
import { call } from "./lib/bridge.js";
import { applyLang } from "./lib/i18n.js";
import { applyThemeToDocument, readStoredTheme } from "./viewmodels/useTheme";
import {
  DEFAULT_SETTINGS_SECTION,
  SETTINGS_SECTIONS as SETTINGS_SECTION_LIST,
  normalizeSettingsSection,
} from "./domain/settings";

// 页签白名单 —— **必须与 App.vue 的 pages/tabs 一一对应**（深链 `index.html#store` 也读它）。
// 2026-11-28：设置与说明不再是页面 —— 从导航里拿掉，改为底部「设置」按钮 + 应用内浮窗。
// 旧深链 `#settings` / `#about` 仍然可用（App.vue 启动时会把浮窗打开，底层落到上次的页面）。
export const PAGE_IDS = ["library", "assist", "store", "downloads", "dependencies", "launch"];

// 设置浮窗的分类 id 列表（与领域层同源，按使用频率从高到低）。
export const SETTINGS_SECTIONS = SETTINGS_SECTION_LIST.map((section) => section.id);

export const store = reactive({
  // ⚠️ 依赖页的日志框内容放**全局**（2026-10-03 用户实测：「下载的时候切到其他页面，
  // 再切回依赖，就会清空日志」）。原先是 `DepsPage.vue` 里的局部 `ref` ——
  // 组件一销毁内容就没了；而后端的任务状态其实还在跑，回来却看到空白。
  // 放 store 里，组件重建时直接接着显示。
  depLogLines: [],
  depSpeedBps: 0,
  depModDlActive: false,
  ready: false,
  state: {},            // get_state() 原样存
  // **界面主题的唯一真源**（2026-10-04）：侧栏菜单与设置页下拉都读写它，
  // 别再各自维护一份（见文件末尾 setTheme 的说明）。初值取 localStorage，
  // 与 index.html `<head>` 里的内联脚本保持一致。
  theme: currentTheme(),
  // 强调色（与底色分开选；2026-11-28 用户要求）
  themeAccent: currentAccent(),
  // 初始页支持深链（`index.html#settings`）—— 截图 / 排查时能直接落到某一页
  tab: (() => {
    try {
      const hash = String(location.hash || "").replace(/^#/, "");
      return PAGE_IDS.includes(hash) ? hash : "library";
    } catch (e) { return "library"; }
  })(),
  // 若干页面共用的派生信息
  // ⚠️ 2026-10-04 删掉 `mods`（**只写不读**：全项目 grep 只有两处赋值，所有页面读的都是
  // `store.state.mods`）—— 两个"真源"并存最容易让人改错那一份。
  config: {},
  // **封面缓存放在 store 里**（不是页面组件里）—— 后端每张封面都要 PIL 打开+缩放+JPEG 编码，
  // 放在组件里的话"切走再切回来 = 组件销毁 = 缓存清空 = 全部重新请求"，
  // 用户看到的就是"图片加载很慢"（2026-10-03 反馈）。放这里整个会话只取一次。
  covers: {},
  demoCovers: null,
  // ⚠️ `demoPending` 原先**没有在这里声明**，只在 App.vue 里动态赋值（`store.demoPending = …`），
  // 而 `CharacterPickerDialog` 会读它 —— Vue 3 的 reactive 支持新增属性，但"先读后写"时
  // 拿到的是 undefined（demo 模式下表现为"角色确认窗是空的"）。显式声明成 null（2026-10-04）。
  demoPending: null,
  // ── 设置浮窗（2026-11-28）────────────────────────────────────────────────
  // 单一真源：侧栏底部按钮 / 新手引导 / 深链 / UI 自动化都只改这里，浮窗自己读。
  settingsOpen: false,
  settingsSection: DEFAULT_SETTINGS_SECTION,   // maintenance | general | appearance | downloads | paths | webserver | about
  settingsMode: "settings",     // settings | about（说明在同一浮窗内切换）
  // 设置页点「依赖清空并重新下载」→ 清完跳到依赖页，由依赖页读这个标志自动开跑
  autoStartDeps: false,
  // 跳过去时在依赖页日志框里写的第一行（缺省用"已清空 runtime 与 assets…"那套文案；
  // 从「完整性检查」跳过来时写明"是缺哪一类"，用户一眼知道这次为什么在下）
  autoStartDepsNote: "",
  // Mod 下载开始后跳到依赖页（那儿的日志框显示下载过程）
  autoStartModDownload: false,
  // ── 缺系统模块 ⇒ 官方文件修复 ⇒ 回启动页继续启动（2026-12-05 用户要求）──────
  // 启动页发现游戏目录缺 d3dcompiler_47.dll / vulkan-1.dll（净化后补不回原版）时：
  // ① 提示缺哪些 dll；② 切到「下载」页，那一页看到 `autoStartOfficialRepair` 就自动
  //    从官方 CDN 补回；③ 补完切回启动页，`autoLaunchPending` 让它直接再启动一次。
  autoStartOfficialRepair: false,
  autoStartOfficialNote: "",      // 下载页提示用的一句话（缺了哪些 dll）
  resumeLaunchAfterRepair: false, // 修复跑完要回启动页继续启动（用户主动取消时清掉）
  autoLaunchPending: false,       // 启动页 onActivated 看到就直接再点一次一键启动
  // 全局冲突处理弹窗（启动前风险与崩溃弹窗可直接打开，不必跳去 Mod 库干等）
  conflictDialogOpen: false,
  conflictGroups: [],
  // **侧栏「下载」徽标 + 商城页"已加入下载"的同一份真源**（2026-10-07）：
  // 用户要求「看商城不用下一个就跳转一次，**但是要有动态**」—— 那个"动态"就是它：
  // App.vue 每 2 秒问一次 `downloads_active_count`，商城/下载页都读这一个数字，
  // 不再各自维护计数器。
  activeDownloads: 0,
});

// 「每次状态刷新之后要做的事」注册表。
// 背景（2026-09-30 踩过、2026-10-03 仍然存在）：公告由后端**后台线程**拉取，而它要先等
// 前端首屏就绪（最多 15 秒）再请求 —— 前端只在启动那一刻读一次 state.announcements，
// 那时数据还没到，之后 refreshState() 刷了很多次却**没有人再读**，于是公告永远不弹。
// 定式：把消费做成**幂等函数**并挂在数据刷新点上，而不是指望某个固定时刻数据已就位。
const afterRefresh = [];

export function onStateRefreshed(hook) {
  if (typeof hook === "function" && !afterRefresh.includes(hook)) afterRefresh.push(hook);
}

// 给 get_state 加超时：没有桥、或后端卡住时 `call()` 可能**既不 resolve 也不 reject**，
// 直接把 await 它的调用方（例如公告消费）永久挂住。超时后按"这次没拿到"处理。
function withTimeout(promise, ms, fallback) {
  return Promise.race([
    promise,
    new Promise((resolve) => setTimeout(() => resolve(fallback), ms)),
  ]);
}

let refreshInFlight = null;

export async function refreshState() {
  if (refreshInFlight) return refreshInFlight;
  const run = (async () => {
    try {
      const data = await withTimeout(call("get_state"), 8000, null);
      if (!data) return null;      // 没拿到就保持原样，别把 store 清空
      store.state = data || {};
      store.config = (data && data.config) || {};
      store.ready = true;
      const cfgLanguage = String((data && data.config && data.config.language) || "");
      if (cfgLanguage) applyLang(cfgLanguage);
      const cfgTheme = String((data && data.config && data.config.theme) || "");
      const cfgAccent = String((data && data.config && data.config.theme_accent) || "");
      if (cfgTheme || cfgAccent) {
        const [base, accent] = normalizeTheme(cfgTheme || store.theme,
                                              cfgAccent || store.themeAccent);
        if (base !== store.theme || accent !== store.themeAccent) {
          applyTheme(base, accent);
          store.theme = base;
          store.themeAccent = accent;
        }
      }
      for (const hook of afterRefresh) {
        try { hook(store.state); } catch (e) { /* 单个消费方出错不影响刷新本身 */ }
      }
      return data;
    } finally {
      if (refreshInFlight === run) refreshInFlight = null;
    }
  })();
  refreshInFlight = run;
  return run;
}

// 主题拆成两件事（2026-11-28 用户：「背景色应该和强调色应该分开能选择」）：
//   data-theme = light/dark（底色）；data-theme-accent = blue/amber/cyan/violet/emerald。
// 旧版把强调色当整套主题存（mc-theme=amber）—— normalizeTheme 负责迁移，localStorage 键名不变。
// 白名单与归一规则收敛到领域层 `domain/theme.ts`：这里只做 re-export，不再维护第二份。
// （原先后端配置 / 本文件 / index.html 内联脚本各有一份白名单，改一处漏两处。）
import { THEME_BASES as THEME_BASES_IMPL, THEME_ACCENTS as THEME_ACCENTS_IMPL, normalizeTheme } from "./domain/theme";
export const THEME_BASES = THEME_BASES_IMPL;
export const THEME_ACCENTS = THEME_ACCENTS_IMPL;
export { normalizeTheme };

// 落 DOM / localStorage 的动作在视图模型 `viewmodels/useTheme.ts`（判断在 `domain/theme.ts`）。
// 这两个函数保留旧签名（返回元组），只是不再自己写第二份。
export function applyTheme(base, accent) {
  const next = applyThemeToDocument(base, accent);
  return [next.base, next.accent];
}

export function currentTheme() {
  return readStoredTheme().base;
}

export function currentAccent() {
  return readStoredTheme().accent;
}

/** 打开设置浮窗（section 非法时保持当前分类；旧名 log 自动映射到 maintenance）。 */
export function openSettings(section) {
  store.settingsMode = "settings";
  const resolved = normalizeSettingsSection(section);
  if (resolved) store.settingsSection = resolved;
  store.settingsOpen = true;
}

/** 关闭设置浮窗（说明模式也一起退出，下次打开回到设置）。 */
export function closeSettings() {
  store.settingsOpen = false;
  store.settingsMode = "settings";
}

/** 在同一个浮窗里打开「说明」。 */
export function showAbout() {
  store.settingsMode = "about";
  store.settingsOpen = true;
}

/** 打开全局冲突处理弹窗。 */
export function openConflictDialog(groups) {
  store.conflictGroups = Array.isArray(groups) ? groups : [];
  store.conflictDialogOpen = store.conflictGroups.length > 0;
}

/** 关闭全局冲突处理弹窗。 */
export function closeConflictDialog() {
  store.conflictDialogOpen = false;
  store.conflictGroups = [];
}

/** 从说明返回设置（保留上次的分类）。 */
export function backToSettings() {
  store.settingsMode = "settings";
}

/**
 * 切换主题 —— **唯一入口**（2026-10-04 用户拍板"统一两套真相"）。
 *
 * 原先有两个各自为政的入口：侧栏菜单（`App.vue.pickTheme`）**只写 localStorage**，
 * 设置页下拉（`SettingsPage.changeTheme`）写 config.json + localStorage —— 于是
 * 侧栏切完设置页下拉不动、设置页切完侧栏标签不变，用户看不出"到底设上没有"。
 *
 * 现在：`store.theme` 是**界面上的单一真源**，三件事一起做 ——
 *   ① `applyTheme()` 立刻生效（data-theme + localStorage，首屏内联脚本读的就是它）；
 *   ② `store.theme` 更新（侧栏标签与设置页下拉都读它）；
 *   ③ 写进 config.json（持久化；失败**静默**，主题不该因为写盘失败而不生效）。
 */
export async function setTheme(name) {
  // 仍接受旧版值（amber/...）—— 引导/旧脚本不用改，会迁移成「深色 + 该强调色」。
  const [base, accent] = normalizeTheme(name, store.themeAccent);
  applyTheme(base, accent);
  store.theme = base;
  store.themeAccent = accent;
  try {
    if (store.state && store.state.config) {
      store.state.config.theme = base;
      store.state.config.theme_accent = accent;
    }
  } catch (e) { /* 忽略 */ }
  try {
    await call("save_config", { theme: base, theme_accent: accent });
  } catch (e) { /* 写盘失败不影响本次生效 */ }
  return base;
}

/** 只换强调色（底色不变）。与 setTheme 共用同一套持久化与真源。 */
export async function setThemeAccent(name) {
  const [base, accent] = normalizeTheme(store.theme, name);
  applyTheme(base, accent);
  store.theme = base;
  store.themeAccent = accent;
  try {
    if (store.state && store.state.config) {
      store.state.config.theme = base;
      store.state.config.theme_accent = accent;
    }
  } catch (e) { /* 忽略 */ }
  try {
    await call("save_config", { theme: base, theme_accent: accent });
  } catch (e) { /* 写盘失败不影响本次生效 */ }
  return accent;
}