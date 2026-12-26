<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
import { ref, computed, onMounted, watch } from "vue";
import {
  Library, Wrench, PackageCheck, Rocket, Settings, Download, ShoppingBag,
} from "lucide-vue-next";
import {
  store, refreshState, PAGE_IDS, onStateRefreshed, openSettings, showAbout, closeConflictDialog,
} from "./store.js";
import { waitForBridge, reportFrontendError } from "./lib/bridge.js";
import { currentPort } from "./lib/bridge/index";
import { useAnnouncements } from "./viewmodels/useAnnouncements";
import { useCrashWatch } from "./viewmodels/useCrashWatch";
import { useDownloadsBadge } from "./viewmodels/useDownloadsBadge";
import { useModDownloadWatch } from "./viewmodels/useModDownloadWatch";
import { t } from "./lib/i18n.js";
import { loadSettings } from "./lib/settings.js";
import { dragHasFiles, importDroppedFile } from "./lib/importMod.js";
import { normalizeAnnouncements } from "./lib/announce.js";
import { showModalDialog, showToast } from "./lib/dialog.js";
import { call } from "./lib/bridge.js";
import DialogHost from "./components/DialogHost.vue";
import BootOverlay from "./components/shell/BootOverlay.vue";
import DropOverlay from "./components/shell/DropOverlay.vue";
import SideBar from "./components/shell/SideBar.vue";
import TopBar from "./components/shell/TopBar.vue";
import OnboardingTour from "./components/OnboardingTour.vue";
import CharacterPickerDialog from "./components/CharacterPickerDialog.vue";
import ConflictDialog from "./components/ConflictDialog.vue";
import ToastHost from "./components/ToastHost.vue";
import SettingsDialog from "./components/SettingsDialog.vue";
import AssistPage from "./pages/AssistPage.vue";
import DepsPage from "./pages/DepsPage.vue";
import LaunchPage from "./pages/LaunchPage.vue";
import ModLibraryPage from "./pages/ModLibraryPage.vue";
import StorePage from "./pages/StorePage.vue";
import DownloadsPage from "./pages/DownloadsPage.vue";
import UiPreviewPage from "./pages/UiPreviewPage.vue";

const pages = {
  preview: UiPreviewPage,
  library: ModLibraryPage, assist: AssistPage, store: StorePage, downloads: DownloadsPage,
  dependencies: DepsPage, launch: LaunchPage,
};
// 侧栏顺序：**服装 Mod | 辅助 Mod | Mod 商城 | 下载 | 依赖 | 启动**
// 「下载」紧跟在「Mod 商城」后面 —— 商城点下载不再跳走，进度都汇到那一页看。
// 2026-11-28：「设置」「说明」不再是页面 —— 设置改为侧栏底部按钮（应用内浮窗），
// 说明在设置浮窗最下面；主题色也搬进了设置。
const tabs = [
  { id: "library", name: "服装 Mod", icon: Library },
  { id: "assist", name: "辅助 Mod", icon: Wrench },
  { id: "store", name: "Mod 商城", icon: ShoppingBag },
  { id: "downloads", name: "下载", icon: Download },
  { id: "dependencies", name: "依赖", icon: PackageCheck },
  { id: "launch", name: "启动", icon: Rocket },
];
// 2026-11-28：主题色搬进「设置 → 通用 → 外观」（侧栏不再有主题菜单）。
// 主题仍只有 `store.theme` 一个真源，切换走 `setTheme()`。
// 版本号与更新入口统一在左侧栏的 UpdateBadge 里（顶栏不再显示，这里也就没有 versionText 了）
// 拖放导入：提示层**松开鼠标就消失**（用户要求「应该是释放就消失」），拖拽计数避免子元素抖动
// 新手引导浮层（挖孔高亮 + 气泡）；公告要等它结束才弹（不能被公告弹窗盖住）。
const tourVisible = ref(false);
// 公告消费与下载徽标轮询交给视图模型（可单测、不与模板耦合）。
const { maybeShowAnnouncements, maybePromptDesktopRoot, refreshThenShowAnnouncements } = useAnnouncements({ hold: () => tourVisible.value });
const badge = useDownloadsBadge();
const crashWatch = useCrashWatch();
const modDownloadWatch = useModDownloadWatch({
  onNeedConfirm: async () => { await pickerRef.value?.reload?.(); },
});
let modDlTimer = null;

async function onResolveConflicts(keepIds) {
  closeConflictDialog();
  try {
    const r = await call("resolve_mod_conflicts", keepIds);
    if (r && r.ok === false) {
      showToast(String(r.message || t("处理冲突失败")), "danger");
      return;
    }
    showToast(String((r && r.message) || t("已整理冲突并重铺 Mod")), "success");
    await refreshState();
  } catch { /* call 已弹窗 */ }
}

const dragging = ref(false);
// ⚠️ 原来这里还有一个 `notices` 公告条 ref（以及模板里那块卡片）——公告改成**弹窗**之后
// 它再也没有被赋过值，属于死代码，2026-10-04 一并删除（见 `maybeShowAnnouncements`）。
let firstRunChecked = false;
let dragDepth = 0;

// ── 首屏加载页（用户 2026-10-07：「**我要一进去就能出，要是要等待，就显示加载页面**」）──
// 为什么需要：窗口一出现就渲染了侧栏与页面骨架，而 Mod 列表要等**第一次 `get_state()`
// 回来**才有（首次启动要扫库 + 补每个 Mod 的修复状态）。在那之前 Mod 库页显示的是
// 空态「还没有发现 Mod」—— 用户看到的是"库是空的"，过一会儿又自己冒出来，很像界面坏了。
// 现在用一层加载页盖住：拿到状态就消失；**超过 12 秒还没拿到也放行**（下面那个按钮），
// 免得桥/后端出问题时把人永久锁在加载页上。
const bootStuck = ref(false);
const bootError = ref("");
let bootFallbackTimer = null;
// 加载页上显示"已经等了多少秒"（用户 2026-11-05：「出加载页面和在加载页面都很久」——
// 干等没有反馈最像卡死；给个在走的数字，至少能分清真慢和真卡）。
const bootStartedAt = Date.now();
const bootElapsed = ref(0);
let bootTicker = null;
const bootPhase = ref(t("正在启动界面"));   // 桥就绪前 / 之后就绪；文案跟着走
function stopBootTicker() {
  if (bootTicker) { clearInterval(bootTicker); bootTicker = null; }
}
function retryBoot() {
  bootError.value = "";
  const inv = window.__TAURI_INTERNALS__?.invoke;
  if (typeof inv === "function") {
    void inv("retry_backend");
  }
  location.reload();
}
function openBootLogs() {
  const inv = window.__TAURI_INTERNALS__?.invoke;
  if (typeof inv === "function") {
    void inv("open_logs_dir");
  }
}
function enterAnyway() {
  bootStuck.value = true;
  store.ready = true;              // 只影响这层遮罩：界面照常工作、列表读到了会自己补上
  // 先放行也别放弃取数：再补一次（成功后会覆盖空列表）
  refreshState().catch(() => {});
}
// 自定义背景图（设置 → 外观）：配置里的图片转成 file:// URL 设到根节点变量上，
// 由 tokens.css 的 body::before 显示；透明度 0-100 → 0-1。
function applyUiBackground() {
  const cfg = (store.state && store.state.config) || {};
  const style = document.documentElement.style;
  const raw = String(cfg.ui_background_image || "").trim();
  if (!raw) {
    style.removeProperty("--ui-bg-image");
    style.removeProperty("--ui-bg-opacity");
    return;
  }
  const root = String(store.state.data_root || "").replace(/[\\/]+$/, "");
  const isAbs = /^[A-Za-z]:[\\/]/.test(raw) || raw.startsWith("\\\\") || raw.startsWith("/");
  const abs = isAbs ? raw : (root ? root + "\\" + raw.replace(/\//g, "\\") : raw);
  const encoded = encodeURI(abs.replace(/\\/g, "/")).replace(/#/g, "%23").replace(/\?/g, "%3F");
  const url = "file:///" + encoded.replace(/^\/+/, "");
  const opacity = Math.max(0, Math.min(100, Number(cfg.ui_background_opacity ?? 80))) / 100;
  style.setProperty("--ui-bg-image", "url(\"" + url + "\")");
  style.setProperty("--ui-bg-opacity", String(opacity));
}

watch(
  () => [
    store.ready,
    store.state && store.state.config && store.state.config.ui_background_image,
    store.state && store.state.config && store.state.config.ui_background_opacity,
  ],
  applyUiBackground,
  { immediate: true },
);

onMounted(() => {
  bootFallbackTimer = setTimeout(() => { bootStuck.value = true; }, 12000);
  bootTicker = setInterval(() => {
    bootElapsed.value = Math.round((Date.now() - bootStartedAt) / 500) / 2;
  }, 500);
  badge.start();
  modDlTimer = setInterval(() => {
    if (!document.hidden && currentPort()) void modDownloadWatch.check();
  }, 2000);
});

// ── 终末地异常退出的**弹窗**（用户 2026-10-03：「我需要崩溃的弹窗」）──────────
// 后端早就有现成的：`crash_bundle_status()` 返回 `{watch, fresh, latest}`，
// 其中 `fresh` 是 `crashwatch.take_bundle()` 的**"取走"语义** —— 一次调用就消费掉，
// 天然不会重复弹。但**前端从来没调用过它**，于是用户看到的是
// 「管理器好像捕捉不到终末地崩溃」：日志里明明写了
// `[crash] 已生成诊断包 reason=process_disappeared`、包也生成了，只是没人告诉他。
// 打开外部链接（弹窗里的网址点了直接开，与"能点的网址不另外配按钮"一致）
// 打开外部链接（弹窗里的网址点了直接开，与"能点的网址不另外配按钮"一致）
// ⚠️ 这里是**唯一实现**（2026-10-04）：`lib/util.js` 里那份 `openExternal` 已删 ——
// 它直接调 `window.pywebview.api`，绕过了 `call()` 的"失败弹窗 + 桥未就绪重试"。
async function openExternal(url) {
  if (!url) return;
  try { await call("open_external", String(url)); } catch (e) { /* call 已弹窗 */ }
}

async function onDrop(event) {
  event.preventDefault();
  dragDepth = 0;
  dragging.value = false;
  const files = Array.from((event.dataTransfer && event.dataTransfer.files) || []);
  for (const file of files) {
    await importDroppedFile(file, {
      onDone: async () => {
        await refreshState();
        loadSettings();
      },
      // ⚠️ **B12**：导入后立刻让「角色归属待确认」那张表刷新一次 ——
      // 认不出角色的包会**当场弹选择窗**，而不是留一句"你稍后自己去改"。
      onNeedConfirm: async () => { pickerRef.value?.reload?.(); },
    });
  }
}
// 角色归属待确认弹窗的引用（导入 Mod 后要主动刷新它）
const pickerRef = ref(null);
const currentPage = computed(() => pages[store.tab]);
const currentName = computed(() => tabs.find((t) => t.id === store.tab)?.name || "");

// 切页签要**写回** config.last_tab —— 之前只有启动时读、从不保存，"记住上次页签"实际不成立。
// ── 下载中关窗口的确认（后端 `app.py::_on_closing` 会调 `window.mcAskExit()`）──────
// ⚠️ **2026-10-03 补上**：后端那条链路早就写好了（有活跃下载时取消关闭、并执行
// `window.mcAskExit && window.mcAskExit()`），但**前端从来没有定义它** ——
// 于是用户点关闭时：什么也不弹、窗口也关不掉（现象就是"卡死、也没出弹窗"）。
// 这里按后端约定实现：弹确认框；选「仍然退出」→ 调 `confirm_exit()` 让后端放行，
// 然后再关一次窗；选「继续下载」→ 什么都不做（窗口保持打开）。
window.mcAskExit = async function () {
  try {
    const ok = await showModalDialog({
      title: t("还在下载，确定要退出吗？"),
      message:
        t("现在退出会**中断正在进行的下载**（已下完的部分会保留，下次可以继续）。\n\n" +
        "想让它跑完的话，选「继续下载」就行。"),
      okText: t("仍然退出"), cancelText: t("继续下载"),
    });
    if (!ok) return;
    // ⚠️ 这里**只调后端**，不要再调 JS 的 `window.close()` ——
    // 那个 `window` 是浏览器的 window，关不掉 pywebview 的窗口（还会让人以为"关过了"）。
    // 后端 `confirm_exit` 会自己收尾并 `os._exit`，这条调用不返回是正常的。
    try { await call("confirm_exit"); } catch (e) { /* 后端已经在退出了，忽略即可 */ }
  } catch (e) { /* 弹窗都失败了就别再挡着，交给后端超时放行 */ }
};

async function goTab(id) {
  const changed = store.tab !== id;
  store.tab = id;
  // ⚠️ **切页要回到顶部**（2026-10-03 用户：「换页不应该保留滑动的位置，应该到最上」）。
  // 滚动发生在**页面里的滚动容器**上（不是 window），所以两处都要复位：
  //   ① 主内容区 `#main-scroll`（各页共享的那个滚动容器）；
  //   ② window / documentElement（兜底，防止某些页自己滚 window）。
  // 用 `nextTick` 之外的微任务时机：先滚，再渲染新页，避免"先渲染出新页再跳动"。
  if (changed) {
    const reset = () => {
      const el = document.getElementById("main-scroll");
      if (el) el.scrollTop = 0;
      try { window.scrollTo({ top: 0, behavior: "auto" }); } catch (e) { window.scrollTo(0, 0); }
      if (document.documentElement) document.documentElement.scrollTop = 0;
      if (document.body) document.body.scrollTop = 0;
    };
    reset();
    requestAnimationFrame(reset);      // 新页挂载后可能又设了一次滚动位置，再复位一遍
  }
  try { await call("save_config", { last_tab: id }); } catch (e) { /* 记不上不影响使用 */ }
}

onMounted(async () => {
  // UI 预览页（#preview?d=xxx）：只截图/回归用，不碰后端
  if (String(location.hash || "").startsWith("#preview")) {
    store.tab = "preview";
    return;
  }
  // 旧深链 #settings / #about（2026-11-28）：设置与说明已不是页面 —— 打开浮窗即可，
  // 底层页面仍按 last_tab / 默认走（截图与排查脚本照旧能用）。
  const deepLink = String(location.hash || "").replace(/^#/, "");
  if (deepLink === "settings") openSettings(store.settingsSection);
  else if (deepLink === "about") showAbout();
  // `?demo=1`：用真实库快照渲染 —— **只在 `VITE_UI_DEMO=1 npm run build` 的构建里存在**。
  // 正式构建会被下面这行 `import.meta.env.VITE_UI_DEMO` 判断整段摇掉（rollup 常量折叠），
  // 所以正式包既没有这段逻辑、也不会去读任何本地文件（用户准则：正式版不含测试通道）。
  if (import.meta.env.VITE_UI_DEMO === "1"
      && new URLSearchParams(location.search).get("demo") === "1") {
    await new Promise((resolve) => {
      const el = document.createElement("script");
      el.src = "./demo-state.js";
      el.onload = resolve;
      el.onerror = resolve;
      document.head.appendChild(el);
    });
    if (window.__DEMO_STATE__) {
      store.state = window.__DEMO_STATE__;
      // ⚠️ 不再往 `store.mods` 写一份（2026-10-04：那个字段只写不读，页面统一读 `store.state.mods`）
      // 快照里预置的封面（data URI）——file:// 下前端拿不到本地图片，只能内联
      store.demoCovers = window.__DEMO_STATE__.demo_covers || {};
      store.demoPending = window.__DEMO_STATE__.demoPending || null;
      store.config = store.state.config || {};
      store.ready = true;
      loadSettings();
      // demo 模式也要能看引导：快照里把 first_run.onboarding_done 置 false 即可复现首启
      const demoFr = store.state.first_run || {};
      if (demoFr.first_run && !demoFr.onboarding_done) tourVisible.value = true;
      // demo 模式走一遍公告消费（否则快照里给了公告也看不到，等于没法验证这条链路）
      await maybeShowAnnouncements();
      // 调试用：模拟"公告迟到" —— 后端后台线程稍后才填进去，看兜底定时器能不能补上。
      // 只在 `?demo=late` 时启用，正式包不含这段（整个 VITE_UI_DEMO 分支都会被摇掉）。
      if (new URLSearchParams(location.search).get("demo") === "late") {
        setTimeout(() => {
          store.state.announcements = [{
            id: "late-arrival", level: "info",
            title: "Late announcement: the fallback poll caught it",
            body: "Injected after boot on purpose, to verify the fallback poll works.",
          }];
        }, 3000);
      }
      return;
    }
  }
  // 拖放导入（全局：任何页都能拖）
  window.addEventListener("dragenter", (e) => {
    if (!dragHasFiles(e)) return;
    e.preventDefault();
    dragDepth += 1;
    dragging.value = true;
  });
  window.addEventListener("dragover", (e) => {
    if (!dragHasFiles(e)) return;
    e.preventDefault();                       // 不 preventDefault 就不会派发 drop
    if (e.dataTransfer) e.dataTransfer.dropEffect = "copy";
  });
  window.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) dragging.value = false;
  });
  window.addEventListener("drop", onDrop);
  window.addEventListener("error", (e) => reportFrontendError("window.error", e.message || ""));
  window.addEventListener("unhandledrejection", (e) =>
    reportFrontendError("unhandledrejection", String((e.reason && e.reason.message) || e.reason)));
  // 桥没就绪时等一会儿（旧版有 pywebviewready + DOMContentLoaded 两道兜底，这里等价处理）
  // ⚠️ 2026-10-03：**要等到具体方法就绪**，不能只看"api 对象在不在"。
  // pywebview 的 `api` 对象先出现、方法随后逐个注入 —— 原来只等"api 对象在"，
  // 于是紧跟其后的 `call("ui_ready")` 撞上"api 在、方法还没挂上"的窗口期，
  // 抛 `api[e] is not a function`（用户截图反馈的那条红框）。
  // 现在等的是 boot 真正要用的第一个方法 `ui_ready` 出现为止。
  const onBootError = (e) => {
    stopBootTicker();
    bootError.value = String((e && e.detail) || t("后台服务启动失败"));
  };
  window.addEventListener("emc-boot-error", onBootError);
  if (await waitForBridge(15000, "ui_ready")) {
    bootPhase.value = t("正在读取 Mod 库与配置");
    // 告诉后端"界面已经起来了" —— `_warm_up` 第一件事就是等这个信号（最多 15 秒），
    // 等不到它就会白等满 15 秒才开始拉公告/角色表。前端此前**从没调用过**它（grep 无结果），
    // 所以公告要等 15 秒后才可能到。这里一进 boot 就先发信号。
    try { await call("ui_ready"); } catch (e) { /* 不支持也不影响 */ }
    try {
      // 首次扫描大库时后端可能超过一次超时窗口（refreshState 内部 8 秒）—— 再给一次机会，
      // 别让加载页只能干等 12 秒后的「先进界面」按钮（用户 2026-11-05 抱怨的正是这段）。
      let bootData = await refreshState();
      if (!bootData) bootData = await refreshState();
      stopBootTicker();
      // ⚠️ 必须把 config 灌进 settings —— 否则所有设置项/开关都显示成空（2026-10-02 实测：
      // 注入开关全显示"关"，因为 settings 从没被填充过）。
      loadSettings();
      // 旧版会记住上次停留的页签（config.last_tab）；带 hash 深链时以 hash 为准
      // 校验后再用：配置里残留的旧页签名会让 currentPage 变成 undefined、页面一片空白
      const lastTab = store.state.config && store.state.config.last_tab;
      // 带 hash 深链时以 hash 为准；但 #settings/#about 不是页面（只开浮窗），
      // 底层仍落到上次的页面。
      const hashTab = String(location.hash || "").replace(/^#/, "");
      const hashIsOverlay = hashTab === "settings" || hashTab === "about";
      if ((!location.hash || hashIsOverlay) && PAGE_IDS.includes(lastTab)) store.tab = lastTab;
      // 首次启动：**只提示一次**（判据用后端持久化的 onboarding_done，而不是"当前还没就绪"
      // 这类会一直为真的状态 —— 否则会连环弹）。
      const fr = store.state.first_run || {};
      if (!firstRunChecked && fr.first_run && !fr.onboarding_done) {
        firstRunChecked = true;
        // 用户 2026-10-03：「现在首次使用引导变成只有文字的了，我需要那种一个箭头指向按钮的
        // 那种」—— 原来那个纯文字弹窗是评审建议下改的，但他要的是**高亮 + 箭头指向**的
        // 分步引导（0.4.0 那版就是分步 tour，本次移植回来并补上箭头）。
        tourVisible.value = true;
      }
      // 首启先跑新手引导；没有引导时才立刻消费公告（引导期间由 hold 压住）。
      if (!tourVisible.value) await maybeShowAnnouncements();
    } catch (e) { /* call() 已经弹过窗 */ }
  }
});

// 引导步骤（沿用 0.4.0 的四步，内容按现在的界面更新）。
// ⚠️ 2026-11-05 用户要求：第二步改成**展示 Mod 商城**，并把「拖进来 / 商城 / 粘贴网址」
// 三种添加方式都写清楚（原来只讲拖入 + 下载页那个框，商城只是一句带过）。
const TOUR_STEPS = [
  {
    tab: "dependencies", target: "dep-update-all-btn",
    title: "第一步：先把组件装齐",
    body: "这里是「依赖」页。点这个「下载并补齐」按钮，程序会自动下载并安装\n"
      + "XXMI Launcher、XXMI 库、EFMI 等全部依赖（需要联网；完整版还会一并装 DLSS5 等组件）。\n\n"
      + "点下去会跳到「下载」页 —— 进度、速度与日志都在那儿看。装完再回启动页。",
  },
  {
    // 2026-11-05 用户要求：这一步改成**展示 Mod 商城**，并把「拖入 / 商城 / 粘贴网址」三种方式都讲清。
    // 落点是商城的「Mod 商城」卡片（id 在 StorePage.vue）；换页面 / 换卡片时这边必须一起改，
    // 否则第 2 步会去高亮一个本页不存在的元素（0.9.5 踩过这个坑，高亮框会退化成不可见）。
    tab: "store", target: "store-browse-head",
    title: "第二步：把 Mod 弄进来（三种方式任选）",
    body: "① 拖进来 —— 把 .zip / .7z / .rar 拖到窗口任意位置，松手自动解压进库并识别角色；\n"
      + "② 在这里逛 —— 就是当前这页「Mod 商城」：按角色 / 分类找，看中哪个点「下载」；\n"
      + "   进度都汇到左侧「下载」页，可以接着逛，不用守着。\n"
      + "③ 有链接就粘贴 —— 去「下载」页，把网址贴进「下载 Mod」框（一行一个，香蕉网页面地址也行），\n"
      + "   程序会自动取到真实文件直链并带出封面。\n\n"
      + "同一个角色默认只保留一个 Mod（自动互斥），避免游戏崩。",
  },
  {
    tab: "launch", target: "oneclick-launch-btn",
    title: "第三步：一键启动",
    body: "点这个「一键启动」：程序会补齐缺失组件、同步注入库、跑一遍初始化自检，\n"
      + "然后拉起 XXMI Launcher（不会自动进游戏，进游戏在 XXMI 里点 Start）。\n\n"
      + "第一次可能会提示「请再点一次一键启动」，看到后再点一次即可。",
  },
  {
    // 2026-12-15 用户要求：新手引导不放进弹窗/浮窗 —— 第 4 步只高亮左下角「设置」入口，
    // 说明还原功能在「设置 → 维护 → 还原游戏本体」里，不再自动打开设置浮窗。
    tab: "launch", target: "settings-btn",
    title: "第四步：随时可以还原",
    body: "左下角这个「设置」→「维护」里有「还原游戏本体」：\n"
      + "本程序对游戏目录做的任何改动都可回滚（净化前会完整备份、只移动不删除）。\n\n"
      + "组件装坏了就去「依赖」页点「下载并补齐」重装一遍。",
  },
];

async function finishTour() {
  tourVisible.value = false;
  try { await call("save_config", { onboarding_done: true }); } catch (e) { /* 记不上也不影响本次 */ }
  // 教程结束/跳过后再补弹之前被压住的公告。
  void maybeShowAnnouncements();
}

// 挂在"每次状态刷新之后"（切页、改设置、下载进度刷新……都会触发），
// 这样公告一到就能补上；再留几个延迟兜底，覆盖"后台线程 15 秒内才拉到"的情况。
onStateRefreshed(() => { maybeShowAnnouncements(); });

// 崩溃轮询：常驻但很轻（一次 get_state 级别的小调用）。游戏异常退出后
// 后端会自动收集现场并放进 `fresh`，这里取到就弹窗。
crashWatch.start();
// ⚠️ 这两个兜底 setTimeout **也要登记**（2026-10-04 修）：它们原先没进 `announceTimers`，
// 而下面 `clearAnnounceTimers()` 只清登记过的 —— 用户正好在 4~10 秒窗口内关窗口时，
// pywebview 会等这两个回调跑完（与历史上"关程序卡死"同源）。
// 启动后的一段时间里**每 5 秒轮询一次**：公告是后端后台线程稍后才填进去的
// （实测启动后约 4 秒到），具体到几点不确定，所以用轮询兜住，而不是猜几个时刻。
// 60 秒后自然停下，不做常驻轮询。消费一旦成功，`shownNoticeKeys` 会去重，不会重复弹。
// ⚠️ 这些定时器**必须在窗口关闭时清掉**：App.vue 是根组件、永远不会 unmount，
// 而 pywebview(WebView2) 关闭时要等 JS 把未完成的定时器跑完 —— 之前那个 60 秒轮询
// 就导致**关程序时卡死**（用户 2026-10-03 反馈「mod 管理器现在又关闭时卡死」）。
// 轮询本身也收紧：8 次 × 3 秒 = 24 秒足够（实测公告启动后约 4 秒就到）。
const announceTimers = [];
let announceTicks = 0;
announceTimers.push(setInterval(() => {
  announceTicks += 1;
  refreshThenShowAnnouncements();
  if (announceTicks >= 8) { clearInterval(announceTimers[0]); }
}, 3000));
[1200, 2500, 5000].forEach((delay) => {
  announceTimers.push(setTimeout(() => { refreshThenShowAnnouncements(); }, delay));
});

// 关窗/刷新时一律清干净，绝不拖住退出流程
function clearAnnounceTimers() {
  stopBootTicker();
  if (bootFallbackTimer) { clearTimeout(bootFallbackTimer); bootFallbackTimer = null; }
  badge.stop();
  crashWatch.stop();
  if (modDlTimer) { clearInterval(modDlTimer); modDlTimer = null; }
  announceTimers.forEach((t) => { clearInterval(t); clearTimeout(t); });
  announceTimers.length = 0;
}
window.addEventListener("beforeunload", clearAnnounceTimers);
window.addEventListener("pagehide", clearAnnounceTimers);
</script>

<template>
  <div class="app-shell">
    <!-- 首屏加载页：状态没到之前盖住界面（主色跟着主题走，不闪默认色） -->
    <BootOverlay
      v-if="!store.ready"
      :stuck="bootStuck"
      :phase="bootPhase"
      :elapsed="bootElapsed"
      :error="bootError"
      @enter="enterAnyway"
      @retry="retryBoot"
      @open-logs="openBootLogs"
    />

    <!-- 侧栏：页签 + 下载徽标 + 自更新入口 + 设置入口（data-mc-current-tab 在它根节点上） -->
    <SideBar
      :tabs="tabs"
      :current="store.tab"
      :active-downloads="store.activeDownloads"
      @navigate="goTab"
      @settings="openSettings()"
    />

    <div class="main-area">
      <TopBar :title="t(currentName)" />
      <div id="main-scroll" class="content-scroll">
        <div class="page-inner stack">
          <!-- ⚠️ 必须 KeepAlive：切到别的标签再回商城，详情页/滚动位置/正在加载的请求都要还在 -->
          <KeepAlive v-if="currentPage">
            <component :is="currentPage" />
          </KeepAlive>
          <div v-else class="card">
            <div class="card-body" style="color: var(--text-muted)">
              「{{ t(currentName) }}」{{ t("还在迁移中（新前端逐页搬，这一页暂时用旧界面）。") }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 拖放提示层：松手即消失 -->
    <DropOverlay v-if="dragging" />

    <!-- 角色归属待确认 / 冲突处理 / 新手引导 / 设置浮窗 / 对话框 / 提示 -->
    <CharacterPickerDialog ref="pickerRef" />
    <ConflictDialog
      v-if="store.conflictDialogOpen"
      :groups="store.conflictGroups"
      @resolve="onResolveConflicts"
      @cancel="closeConflictDialog"
    />
    <OnboardingTour v-model="tourVisible" :steps="TOUR_STEPS" @finish="finishTour" />
    <SettingsDialog />
    <DialogHost @open-link="(url) => openExternal(url)" />
    <ToastHost />
  </div>
</template>
