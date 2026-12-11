// SPDX-License-Identifier: AGPL-3.0-only
// 辅助页的**视图模型**：这一屏该显示什么、动作怎么走。
//
// 分工（整洁架构）：
//   · 领域层 `domain/assist` 管判断（清单过滤 / 子类分组与顺序 / 壁纸互斥）；
//       通用的**选择与互斥**规则仍只有一份，在 `domain/modlib`（本页直接复用，不复制）；
//   · 本层管编排与状态（封面串行队列、就地菜单定位、弹窗动作、合并同步）；
//   · 视图层（AssistPage + components/assist/*）只吃属性、只发事件。
//
// 唯一从视图借来的东西是"打开选分类弹窗"（组件实例，不是数据），由页面注入 openAssign。
import { computed, nextTick, onActivated, onMounted, onUnmounted, ref, watch } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { loadSettings } from "../lib/settings.js";
import { placeMenu } from "../lib/floatingMenu.js";
import { showAlert, showModalDialog, showToast } from "../lib/dialog.js";
import { refreshState, store } from "../store.js";
import { selectedIds } from "../domain/modlib";
import { assistGroups, assistMods, assistToggle, autoDisabledNames, WALLPAPER_GROUP } from "../domain/assist";
import type { ModItem } from "../domain/types";

/** 页面要提供给视图模型的唯一外部能力（组件实例，不是数据）。 */
export interface AssistDeps {
  openAssign: (mod: unknown) => void | Promise<void>;
}

/** 「⋯ 更多」就地菜单的状态：位置由页面算，动作名发给视图模型。 */
export interface AssistMenuState {
  id: string;
  name: string;
  isTouch: boolean;
  x: number;
  y: number;
}

export function useAssist(deps: AssistDeps) {
  const covers = computed(() => store.covers as Record<string, string>);
  const busy = ref(false);
  const menu = ref<AssistMenuState | null>(null);

  const list = computed(() => assistMods(store.state.mods));
  // ⚠️ 选中状态的真源是 `config.selected_mods`（get_state 顶层没有 selected），与服装页同一个来源。
  const selected = computed(() => selectedIds(store.state.config));
  const groups = computed(() => assistGroups(store.state.mods, selected.value));
  const wallpaperCount = computed(
    () => list.value.filter((mod) => String(mod.group || "") === WALLPAPER_GROUP).length,
  );

  // ── 预览图：串行加载（后端逐张 PIL 编码，并发会卡界面）──────────────────
  async function loadCover(id: string) {
    if (!id || covers.value[id]) return;
    const preset = ((store.demoCovers || {}) as Record<string, string>)[id];
    if (preset) {
      store.covers[id] = preset;
      return;
    }
    try {
      const result = (await call("get_mod_cover", id)) as Record<string, unknown> | null;
      // 后端字段名是 data_uri（其余是历史写法，留着兜底）。
      const uri = result && (result.data_uri || result.data || result.uri || result.image || result.base64);
      if (result && result.ok && uri) store.covers[id] = String(uri);
    } catch {
      /* 没有封面很正常 */
    }
  }

  let coverQueue: string[] = [];
  let coverRunning = false;
  async function pumpCovers() {
    if (coverRunning) return;
    coverRunning = true;
    try {
      while (coverQueue.length) {
        const id = coverQueue.shift() as string;
        if (!store.covers[id]) await loadCover(id);
        // 让出主线程：一次只编一张，界面不被卡住（一张一张出现是对的）
        await new Promise((resolve) => setTimeout(resolve, 0));
      }
    } finally {
      coverRunning = false;
    }
  }

  function queueCovers(mods: readonly ModItem[]) {
    const ids = (mods || []).map((mod) => String(mod.id || "")).filter((id) => id && !store.covers[id]);
    if (!ids.length) return;
    coverQueue = ids;
    void pumpCovers();
  }

  // ── 开关（壁纸互斥的判断在领域层）──────────────────────────────────────
  async function toggleMod(mod: ModItem) {
    const allMods = (store.state.mods || []) as ModItem[];
    const before = Array.from(selected.value);
    const next = assistToggle(before, mod, allMods);
    const autoOff = autoDisabledNames(before, next, allMods);
    const ids = new Set(next);
    try {
      // 同服装页：**不调 refreshState()**（全量重拉会重新扫整个库，点一下要等很久）；
      // 直接写回派生来源，界面立刻响应。
      const result = (await call("save_config", { selected_mods: Array.from(ids) })) as Record<string, unknown> | null;
      const applied = ((result && (result.config as Record<string, unknown> | undefined)?.selected_mods)
        || Array.from(ids)) as string[];
      if (store.state) {
        if (!store.state.config || typeof store.state.config !== "object") {
          store.state.config = {} as typeof store.state.config;
        }
        store.state.config.selected_mods = applied;
      }
      // 自动关掉的要说一声，否则用户以为是"点一下把别的也弄没了"。
      if (autoOff.length) {
        showToast(`${t("壁纸是互斥的，已自动关掉：")}${autoOff.join(t("、"))}`, "warn");
      }
      // 开关要**真的落到 EFMI 的 Mods 目录**，否则用户拨了开关去文件夹里看，文件纹丝不动。
      scheduleApplyToStaging();
    } catch {
      /* call 已弹窗 */
    }
  }

  // 切开关后 600ms 合并一次「同步到游戏目录」；旧返回晚到就丢弃（token）。
  let applyTimer: ReturnType<typeof setTimeout> | null = null;
  let applyToken = 0;
  function scheduleApplyToStaging() {
    const token = ++applyToken;
    if (applyTimer) clearTimeout(applyTimer);
    applyTimer = setTimeout(async () => {
      applyTimer = null;
      if (token !== applyToken) return;
      try {
        const result = (await call("apply_selection")) as Record<string, unknown> | null;
        if (token !== applyToken) return;
        if (result && result.message) {
          showToast(String(result.message), result.ok === false ? "danger" : "success");
        }
      } catch {
        /* call 已弹窗 */
      }
    }, 600);
  }

  // ── ⋯ 菜单：定位（实测尺寸）+ 悬停宽限 + 动作编排 ───────────────────────
  let menuEl: HTMLElement | null = null;
  // 组件通过 `defineExpose({ el })` 暴露菜单根节点；拿到的可能是解包后的 DOM，
  // 也可能是组件实例（`.$el`）—— 两种都认，否则实测尺寸永远拿不到、菜单不会往上翻。
  function setMenuElement(component: { el?: HTMLElement; $el?: HTMLElement } | null) {
    menuEl = (component && (component.el || component.$el)) || null;
  }

  async function openMenu(mod: ModItem, event: MouseEvent) {
    event.stopPropagation();
    const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const viewport = { width: window.innerWidth || 1200, height: window.innerHeight || 800 };
    // 第一遍不知道菜单多高（传 0 = 只夹横向），nextTick 后按实测高度再摆一次。
    const first = placeMenu(box, { width: 176, height: 0 }, viewport);
    menu.value = {
      id: String(mod.id), name: String(mod.name || ""), isTouch: !!mod.is_touch,
      x: first.x, y: first.y,
    };
    await nextTick();
    const element = menuEl;
    if (!element || !menu.value || menu.value.id !== String(mod.id)) return;
    const pos = placeMenu(box, { width: element.offsetWidth || 176, height: element.offsetHeight || 0 }, viewport);
    menu.value = { ...menu.value, x: pos.x, y: pos.y };
  }

  // 悬停关闭要**延迟**：按钮与菜单之间有 4px 缝，鼠标横穿时两边都不在，立即关就点不到。
  let menuCloseTimer: ReturnType<typeof setTimeout> | null = null;
  function cancelMenuClose() {
    if (menuCloseTimer) {
      clearTimeout(menuCloseTimer);
      menuCloseTimer = null;
    }
  }
  function scheduleMenuClose() {
    cancelMenuClose();
    menuCloseTimer = setTimeout(() => {
      menuCloseTimer = null;
      closeMenu();
    }, 180);
  }
  function closeMenu() {
    cancelMenuClose();
    menu.value = null;
  }

  function findMod(id: string): ModItem | undefined {
    return ((store.state.mods || []) as ModItem[]).find((item) => String(item.id) === String(id));
  }

  /**
   * 菜单动作。
   *
   * ⚠️ 三处历史 bug 的防线：
   *  ① 「更改分类…」必须把**完整那一条 Mod**（带 `kind: "assist"`）交给弹窗，
   *     否则弹窗会按"服装"打开、辅助的分类下拉根本不出现；
   *  ② 本地异常不许静默吞（否则用户看到"点了没反应"、日志里什么都没有）；
   *  ③ 危险动作默认聚焦"取消"，彻底删除要手输 ok。
   */
  async function menuAct(act: string) {
    const current = menu.value;
    if (!current) return;
    closeMenu();
    try {
      if (act === "character" || act === "assign") {
        const full = findMod(current.id);
        await deps.openAssign(full || current);
        return;
      }
      if (act === "toSkin") {
        const result = (await call("set_mod_kind", current.id, "character")) as Record<string, unknown> | null;
        if (result && result.ok === false) await showAlert(t("移动失败"), String(result.message || t("未知原因")));
        else showToast(`${t("「")}${current.name}${t("」已移到服装 Mod")}`, "success");
      } else if (act === "jiggle_update") {
        // 触摸 Mod（后端在 state 里给了 `is_touch`）：把 EndfieldJiggle 重铺成最新版。
        const result = (await call("jiggle_update")) as Record<string, unknown> | null;
        if (result && result.ok === false) await showAlert(t("更新到最新版失败"), String(result.message || t("未知原因")));
        else showToast(`${t("「")}${current.name}${t("」已更新到最新版")}`, "success");
      } else if (act === "open") {
        const mod = findMod(current.id);
        if (mod && mod.path) await call("open_path_in_explorer", mod.path);
      } else if (act === "delete") {
        const ok = await showModalDialog({
          title: t("移出 辅助 Mod？"),
          message: `${current.name}\n\n${t("它会从辅助 Mod 列表里移出并留一份备份，之后不再加载。")}`
            + `\n${t("不会删除你的其它 Mod，也不会动游戏本体。")}`,
          okText: t("移出并备份"), cancelText: t("保留在库"), focusCancel: true,
        });
        if (!ok) return;
        const result = (await call("delete_mod", current.id)) as Record<string, unknown> | null;
        if (result && result.ok === false) await showAlert(t("移出失败"), String(result.message || t("未知原因")));
        else {
          showToast(result && result.moved_to
            ? `${t("已移出库：")}${String(result.moved_to)}`
            : t("已移出 辅助 Mod"), "success");
        }
      } else if (act === "rename") {
        // 输入型弹窗：确认时 resolve 的是**用户输入的那串文本**（不是 true）
        const name = await showModalDialog({
          title: `${t("重命名「")}${current.name}${t("」")}`,
          message: `${t("新名字会同时改到库里那个文件夹上（你在资源管理器里看到的也是它）。")}`
            + `\n${t("已经启用/勾选的状态、预览图和 Mod 内容都不受影响。")}`,
          okText: t("改名"), cancelText: t("不改了"),
          input: { label: t("新名字"), value: current.name, maxlength: 80 },
        });
        if (!name) return;
        const result = (await call("rename_mod", current.id, name)) as Record<string, unknown> | null;
        if (result && result.ok === false) await showAlert(t("改名失败"), String(result.message || t("未知原因")));
        else if (result && result.unchanged) showToast(t("名字没变"), "info");
        else showToast(`${t("已改名为「")}${(result && result.name) || name}${t("」")}`, "success");
      } else if (act === "cover") {
        const result = (await call("set_mod_cover", current.id)) as Record<string, unknown> | null;
        if (result && result.ok === false && result.cancelled) return; // 用户自己关掉了选图框，不算失败
        if (result && result.ok === false) {
          await showAlert(t("换预览图失败"), String(result.message || t("未知原因")));
        } else {
          // 封面有缓存（store.covers，与服装页共用）—— 不清掉的话界面上还是旧图。
          if (store.covers) delete store.covers[current.id];
          await loadCover(current.id);
          showToast(`${t("「")}${current.name}${t("」的预览图已更新")}`, "success");
        }
      } else if (act === "purge") {
        // 真删、恢复不了 —— 破坏性最强的一档：红字入口 + **手输 ok** 才放行。
        const typed = await showModalDialog({
          title: `${t("彻底删除「")}${current.name}${t("」？")}`,
          message: `${current.name}\n\n${t("这会把这个 Mod 的文件夹从库里**直接删掉**：不进回收站、")}`
            + `${t("**删了就找不回来**。")}\n${t("已经启用/勾选的话会同时从勾选里去掉；游戏本体和别的 Mod 不受影响。")}`
            + `\n\n${t("确定要删，请在下面输入 ok。")}`,
          okText: t("彻底删除"), cancelText: t("不删了"), focusCancel: true,
          requireText: "ok",
          input: { label: t("输入 ok 确认"), placeholder: "ok", maxlength: 8 },
        });
        if (!typed) return;
        const result = (await call("purge_mod", current.id, String(typed))) as Record<string, unknown> | null;
        if (result && result.ok === false) await showAlert(t("删除失败"), String(result.message || t("未知原因")));
        else showToast(`${t("已彻底删除「")}${current.name}${t("」")}`, "success");
      }
      await call("scan");
      await refreshState();
      loadSettings();
    } catch (error) {
      // 与服装页同一处理：本地异常不许被空 catch 吞掉，否则就是"点了没反应"。
      console.error("[Assist] menuAct 失败", act, error);
      await showAlert(t("这个操作没能完成"), error instanceof Error ? error.message : String(error));
    }
  }

  /** 「重新扫描」：扫一遍库 + 重读状态（改造前只调 scan 不刷新，界面不会变）。 */
  async function rescan() {
    busy.value = true;
    try {
      await call("scan");
      await refreshState();
      loadSettings();
      queueCovers(list.value);
    } catch {
      /* call 已弹窗 */
    } finally {
      busy.value = false;
    }
  }

  /** 「打开 Mod 文件夹」：后端要**真实路径**，不是 "library" 这个标签。 */
  async function openLib() {
    try {
      const dirs = (await call("log")) as Record<string, unknown> | null;
      const path = String((dirs && dirs.library) || "");
      if (!path) {
        showToast(t("拿不到 Mod 库路径"), "danger");
        return;
      }
      const result = (await call("open_path_in_explorer", path)) as Record<string, unknown> | null;
      if (result && result.ok === false) showToast(String(result.message || t("打不开 Mod 库")), "danger");
    } catch {
      /* call 已提示 */
    }
  }

  // Esc 关闭菜单（回调必须具名，才能在卸载时解绑；否则切页 N 次挂 N 个监听）。
  function onEscapeKey(event: KeyboardEvent) {
    if (event.key === "Escape" && menu.value) closeMenu();
  }

  onMounted(async () => {
    window.addEventListener("keydown", onEscapeKey);
    await refreshState().catch(() => {});
    queueCovers(list.value);
  });
  onActivated(() => {
    queueCovers(list.value);
  });
  // 子组件 onMounted 先于父组件：demo 模式的封面是 App.vue 挂载后才灌进 store 的。
  watch(
    () => [list.value.length, store.demoCovers],
    () => queueCovers(list.value),
  );
  onUnmounted(() => {
    window.removeEventListener("keydown", onEscapeKey);
    if (applyTimer) {
      clearTimeout(applyTimer);
      applyTimer = null;
    }
    if (menuCloseTimer) {
      clearTimeout(menuCloseTimer);
      menuCloseTimer = null;
    }
    coverQueue = [];
  });

  return {
    covers, busy, menu, list, selected, groups, wallpaperCount,
    toggleMod, openMenu, cancelMenuClose, scheduleMenuClose, closeMenu, menuAct,
    setMenuElement, rescan, openLib,
  };
}
