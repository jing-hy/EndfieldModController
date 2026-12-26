// SPDX-License-Identifier: AGPL-3.0-only
// Mod 库页的**视图模型**：这一屏该显示什么、动作怎么走。
//
// 分工（整洁架构）：
//   · 领域层 `domain/modlib` 管判断（分组 / 过滤 / 勾选互斥 / 分类标签）；
//   · 本层管编排与状态（拉数据、封面串行队列、角色墙轮询、菜单定位与动作）；
//   · 视图层（ModLibraryPage + ModCard + ItemMenu）只吃属性、只发事件。
//
// 唯一从视图借来的东西是"打开选角色弹窗"（那是组件实例，不是数据），由页面注入 openAssign。
import { computed, nextTick, onActivated, onMounted, onUnmounted, ref, watch } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { loadSettings, saveSetting, settings } from "../lib/settings.js";
import { placeMenu } from "../lib/floatingMenu.js";
import { showAlert, showModalDialog, showToast } from "../lib/dialog.js";
import { refreshState, store } from "../store.js";
import { groupLibraryMods, OTHER_GROUP_NAME, selectedIds, toggleSelection } from "../domain/modlib";
import type { AppConfig, ModItem } from "../domain/types";

/** 页面要提供给视图模型的唯一外部能力（组件实例，不是数据）。 */
export interface ModLibraryDeps {
  openAssign: (mod: unknown) => void | Promise<void>;
}

export interface MenuState {
  id: string;
  name: string;
  kind: string;
  x: number;
  y: number;
}

export function useModLibrary(deps: ModLibraryDeps) {
  const covers = computed(() => store.covers as Record<string, string>);
  const busy = ref(false);
  /** 「⋯ 更多」的就地菜单（用户准则：就地小菜单，不弹窗）。 */
  const menu = ref<MenuState | null>(null);
  const chars = ref<string[]>([]);
  const keyword = ref("");

  // ── 角色视图（config.library_character_view）────────────────────────────
  const characterView = computed(() => {
    const s = settings as Record<string, unknown>;
    if (typeof s.library_character_view === "boolean") return s.library_character_view;
    const cfg = (store.state.config || {}) as Record<string, unknown>;
    return !!cfg.library_character_view;
  });
  const gallery = ref<{ characters: Array<{ name: string; count?: number; avatar?: string; codename?: string; mods?: Array<{ id: string }> }>; base: string; other: { count: number; mods?: Array<{ id: string }> } }>({ characters: [], base: "", other: { count: 0 } });
  const avatarMissing = ref(0);
  const character = ref("");
  let avatarTimer: ReturnType<typeof setInterval> | null = null;

  // ⚠️ 勾选真源是 config.selected_mods（后端 get_state 顶层没有 selected）。
  const selected = computed(() => selectedIds(store.state.config as { selected_mods?: unknown }));
  const OTHER_NAME = OTHER_GROUP_NAME;
  const otherIds = computed(
    () => new Set(((gallery.value.other || {}).mods || []).map((m) => String(m.id))),
  );
  const characterIds = computed(() => {
    if (!character.value || character.value === OTHER_NAME) return undefined;
    const row = gallery.value.characters.find((c) => c.name === character.value);
    if (!row || !Array.isArray(row.mods)) return undefined;
    return new Set(row.mods.map((m) => String(m.id)));
  });

  // ── 角色墙数据 ─────────────────────────────────────────────────────────
  async function loadGallery() {
    try {
      const result = (await call("character_gallery")) as Record<string, unknown> | null;
      if (!result || result.ok === false) return;
      gallery.value = {
        characters: (result.characters as never) || [],
        base: String(result.base || ""),
        other: (result.other as never) || { count: 0 },
      };
      avatarMissing.value = Number(result.avatar_missing || 0);
      pollAvatars((result.pending as string[]) || []);
    } catch {
      /* 拿不到就退化成占位块，不是错误 */
    }
  }

  // 头像下载是**显式任务**（下载页可见）；这里只负责"下完把新图刷进来"，400ms × 最多 40 轮。
  function pollAvatars(pending: string[]) {
    if (avatarTimer || !(pending || []).length) return;
    let rounds = 0;
    let avatarPolling = false;
    avatarTimer = setInterval(async () => {
      if (document.hidden || avatarPolling) return;
      avatarPolling = true;
      rounds += 1;
      try {
        const result = (await call("character_gallery")) as Record<string, unknown> | null;
        if (result && result.ok !== false) {
          gallery.value = {
            characters: (result.characters as never) || [],
            base: String(result.base || ""),
            other: (result.other as never) || { count: 0 },
          };
          if (!((result.pending as string[]) || []).length || rounds > 40) {
            if (avatarTimer) clearInterval(avatarTimer);
            avatarTimer = null;
          }
        }
      } catch {
        /* 忽略这次，下一轮再来 */
      } finally {
        avatarPolling = false;
      }
    }, 400);
  }

  // 角色立绘是**显式下载**（不该每次启动都连接）；点一下建下载任务并切到下载页。
  async function downloadAvatars() {
    try {
      const result = (await call("download_character_avatars")) as Record<string, unknown> | null;
      if (result && result.ok === false) {
        showToast(String(result.message || t("下载失败")), "danger");
        return;
      }
      if (result && result.started === false) {
        showToast(String(result.message || t("立绘已就绪")), "info");
      }
      store.tab = "downloads";
    } catch {
      /* call 已经弹过错误窗 */
    }
  }

  // 切回本页：角色墙要重拉；**封面也要补一轮**（在别的页下载完再切回来时，
  // 挂载时的队列早跑完了，新入库的那些没有图 —— 2026-12-12 用户实测）。
  onActivated(() => {
    if (characterView.value) loadGallery();
    queueCovers((store.state.mods || []) as Array<{ id?: string }>);
  });

  // 头像文件名在**每一行的 c.avatar** 上（不是 result.files 那个映射）。
  function avatarSrc(item: { avatar?: string } | null | undefined) {
    return item && item.avatar && gallery.value.base ? `${gallery.value.base}/${item.avatar}` : "";
  }

  function openCharacter(name: string) {
    character.value = name;
  }

  const listTitle = computed(() => {
    if (!characterView.value) return t("Mod 列表");
    return character.value ? `${character.value} ${t("的 Mod")}` : t("角色");
  });
  const listBadge = computed(() => {
    if (!characterView.value) return t("按角色分组显示");
    if (character.value === OTHER_NAME) return `${gallery.value.other.count || 0} ${t("个")}`;
    if (character.value) {
      const row = gallery.value.characters.find((c) => c.name === character.value) || ({} as { count?: number });
      return `${row.count || 0} ${t("个")}`;
    }
    return `${t("共")} ${gallery.value.characters.length} ${t("位 · 点进去看 Mod")}`;
  });

  function backToCharacters() {
    character.value = "";
    loadGallery(); // 回来时顺手再拉一次，把期间下好的头像补上
  }

  // ⚠️ 切开关时必须自己取数据（旧实现挂错了地方 ⇒ 开关打开但角色表一直不出现）。
  async function setCharacterView(next: boolean) {
    await saveSetting("library_character_view", !!next);
    character.value = "";
    if (next) loadGallery();
  }

  watch(characterView, (on) => {
    if (on && !gallery.value.characters.length) loadGallery();
  });

  // 搜索是全局的：一输入关键字就退出角色详情（否则被角色过滤吃掉，像"搜了没结果"）。
  watch(keyword, (text) => {
    if (String(text || "").trim()) character.value = "";
  });

  const groups = computed(() =>
    groupLibraryMods((store.state.mods || []) as ModItem[], selected.value, {
      keyword: keyword.value,
      character: character.value,
      otherIds: otherIds.value,
      characterIds: characterIds.value,
    }),
  );

  // ── 封面：串行加载（后端逐张 PIL 编码，并发会卡界面）────────────────────
  async function loadCover(id: string) {
    if (covers.value[id]) return;
    const preset = ((store.demoCovers || {}) as Record<string, string>)[id];
    if (preset) {
      store.covers[id] = preset;
      return;
    }
    try {
      const r = (await call("get_mod_cover", id)) as Record<string, unknown> | null;
      // ⚠️ 后端字段名是 data_uri（其余是历史写法，留着兜底）。
      const uri = r && (r.data_uri || r.data || r.uri || r.image || r.base64);
      if (r && r.ok && uri) store.covers[id] = String(uri);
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
        await new Promise((resolve) => setTimeout(resolve, 0)); // 让出主线程，界面不被卡住
      }
    } finally {
      coverRunning = false;
    }
  }
  function queueCovers(mods: Array<{ id?: string }>) {
    const ids = (mods || []).map((m) => m.id).filter((id): id is string => !!id && !store.covers[id]);
    if (!ids.length) return;
    coverQueue = ids;
    pumpCovers();
  }

  // ── 勾选与同角色互斥（判断在领域层）────────────────────────────────────
  async function toggleMod(mod: ModItem) {
    const next = toggleSelection(Array.from(selected.value), mod, (store.state.mods || []) as ModItem[], {
      allowSameCharacter: !!(settings as Record<string, unknown>).allow_same_character_mods,
    });
    const ids = new Set(next);
    try {
      // ⚠️ 不要调 refreshState()：那会全量重扫库，点开关要等它跑完（用户反馈"按钮反应慢"）。
      const result = (await call("save_config", { selected_mods: Array.from(ids) })) as Record<string, unknown> | null;
      const applied = ((result &&
        (result.config as Record<string, unknown> | undefined)?.selected_mods) ||
        Array.from(ids)) as string[];
      if (store.state) {
        if (!store.state.config || typeof store.state.config !== "object") {
          store.state.config = {} as AppConfig;
        }
        store.state.config.selected_mods = applied;
      }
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
        const r = (await call("apply_selection")) as Record<string, unknown> | null;
        if (token !== applyToken) return;
        // queued 表示后端已接住本次改动，会在当前同步结束后自动追平最新开关，不打扰用户
        if (r && r.queued) return;
        if (r && r.message) showToast(String(r.message), r.ok === false ? "danger" : "success");
      } catch {
        /* call 已弹窗 */
      }
    }, 600);
  }

  // ── ⋯ 菜单：定位（实测尺寸）+ 悬停宽限 + 动作编排 ───────────────────────
  let menuEl: HTMLElement | null = null;
  function setMenuElement(el: { $el?: HTMLElement; el?: HTMLElement } | null) {
    menuEl = (el && ((el as { el?: HTMLElement }).el || (el as { $el?: HTMLElement }).$el)) || null;
  }

  async function openMenu(mod: ModItem, event: MouseEvent) {
    event.stopPropagation();
    const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const viewport = { width: window.innerWidth || 1200, height: window.innerHeight || 800 };
    // 第一遍不知道菜单多高（传 0 = 只夹横向），nextTick 后按实测高度再摆一次。
    const first = placeMenu(box, { width: 176, height: 0 }, viewport);
    menu.value = { id: String(mod.id), name: String(mod.name || ""), kind: String(mod.kind || ""), x: first.x, y: first.y };
    await nextTick();
    if (!menuEl || !menu.value || menu.value.id !== String(mod.id)) return;
    const pos = placeMenu(box, { width: menuEl.offsetWidth || 176, height: menuEl.offsetHeight || 0 }, viewport);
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

  // ⚠️ 三处历史 bug 的防线：第二个参数优先（卡片黄标直接调用）、assign 与 character 同一分支、
  // 本地异常不静默吞（否则用户看到"点了没反应"、日志里什么都没有）。
  async function menuAct(act: string, mod: MenuState | null = null) {
    const m = mod || menu.value;
    if (!m) return;
    closeMenu();
    try {
      if (act === "delete") {
        const ok = await showModalDialog({
          title: t("移出服装 Mod？"),
          message: `${m.name}\n\n${t("会从库里移出并留备份，之后不再加载。")}` +
            `\n${t("其它 Mod 和游戏本体不受影响。")}`,
          okText: t("移出并备份"), cancelText: t("保留在库"), focusCancel: true,
        });
        if (!ok) return;
        const r = (await call("delete_mod", m.id)) as Record<string, unknown> | null;
        if (r && r.ok === false) await showAlert(t("移出失败"), String(r.message || t("未知原因")));
        else showToast(r && r.moved_to ? `${t("已移出库：")}${r.moved_to}` : t("已移出服装"), "success");
      } else if (act === "rename") {
        const name = await showModalDialog({
          title: `${t("重命名「")}${m.name}${t("」")}`,
          message: `${t("库里的文件夹会一起改名。")}` +
            `\n${t("勾选、预览图和内容都不变。")}`,
          okText: t("改名"), cancelText: t("不改了"),
          input: { label: t("新名字"), value: m.name, maxlength: 80 },
        });
        if (!name) return;
        const r = (await call("rename_mod", m.id, name)) as Record<string, unknown> | null;
        if (r && r.ok === false) await showAlert(t("改名失败"), String(r.message || t("未知原因")));
        else if (r && r.unchanged) showToast(t("名字没变"), "info");
        else showToast(`${t("已改名为「")}${(r && r.name) || name}${t("」")}`, "success");
      } else if (act === "cover") {
        const r = (await call("set_mod_cover", m.id)) as Record<string, unknown> | null;
        if (r && r.ok === false && r.cancelled) return; // 用户自己关掉选图框，不算失败
        if (r && r.ok === false) await showAlert(t("换预览图失败"), String(r.message || t("未知原因")));
        else {
          if (store.covers) delete store.covers[m.id];
          await loadCover(m.id);
          showToast(`${t("「")}${m.name}${t("」的预览图已更新")}`, "success");
        }
      } else if (act === "purge") {
        const typed = await showModalDialog({
          title: `${t("彻底删除「")}${m.name}${t("」？")}`,
          message: `${m.name}\n\n${t("直接从库删掉，不进回收站。")}` +
            `${t("**删了就找不回来**。")}\n${t("会同时取消勾选；游戏本体不变。")}` +
            `\n\n${t("输入 ok 才能删。")}`,
          okText: t("彻底删除"), cancelText: t("不删了"), focusCancel: true,
          requireText: "ok",
          input: { label: t("输入 ok 确认"), placeholder: "ok", maxlength: 8 },
        });
        if (!typed) return;
        const r = (await call("purge_mod", m.id, String(typed))) as Record<string, unknown> | null;
        if (r && r.ok === false) await showAlert(t("删除失败"), String(r.message || t("未知原因")));
        else showToast(`${t("已彻底删除「")}${m.name}${t("」")}`, "success");
      } else if (act === "character" || act === "assign") {
        if (!chars.value.length) {
          const r = await call("known_characters");
          // ⚠️ 后端返回的是纯数组 list[str]（不是 {characters:[...]}）。
          chars.value = Array.isArray(r) ? r : ((r && ((r as Record<string, unknown>).characters || (r as Record<string, unknown>).items)) as string[]) || [];
        }
        await deps.openAssign(m);
        return;
      } else if (act === "open") {
        const mod = ((store.state.mods || []) as ModItem[]).find((x) => String(x.id) === m.id);
        if (mod && mod.path) await call("open_path_in_explorer", mod.path);
      }
      await refreshState();
      loadSettings();
    } catch (e) {
      // 不许静默吞：本地异常也要留痕并在界面上说一句。
      console.error("[ModLibrary] menuAct failed", act, e);
      await showAlert(t("操作没能完成"), e instanceof Error ? e.message : String(e));
    }
  }

  async function scan() {
    busy.value = true;
    try {
      await call("scan");
      await refreshState();
      loadSettings();
      // ⚠️ 重新扫描之后**必须补一次封面队列**（2026-12-12 用户实测：「商城下载入库后
      // 列表不显示图片，点重新扫描也无效」）：封面是按 id 一张张问后端的，
      // 队列只在挂载时排过一次 ⇒ 新入库的 Mod 永远没人去要图。
      // 与辅助页的 rescan() 同一做法（那边早就有这一行）。
      queueCovers((store.state.mods || []) as Array<{ id?: string }>);
    } catch {
      /* call 已弹窗 */
    } finally {
      busy.value = false;
    }
  }

  // Esc 关闭菜单（回调必须具名，才能在卸载时解绑；否则切页 N 次挂 N 个监听）。
  function onEscapeKey(e: KeyboardEvent) {
    if (e.key === "Escape" && menu.value) closeMenu();
  }
  onMounted(() => {
    window.addEventListener("keydown", onEscapeKey);
  });
  onMounted(async () => {
    if (!store.ready) await refreshState().catch(() => {});
    loadSettings();
    queueCovers((store.state.mods || []) as Array<{ id?: string }>);
    if (characterView.value) loadGallery();
  });
  onUnmounted(() => {
    window.removeEventListener("keydown", onEscapeKey);
    if (avatarTimer) {
      clearInterval(avatarTimer);
      avatarTimer = null;
    }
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

  // ⚠️ 子组件 onMounted 先于父组件：demo 模式的封面是 App.vue 挂载后才灌进 store 的。
  watch(
    () => store.demoCovers,
    (val) => {
      if (!val) return;
      queueCovers((store.state.mods || []) as Array<{ id?: string }>);
    },
    { immediate: true },
  );

  // ⚠️ **列表里出现新 Mod 就要补图**（2026-12-12 用户实测：「商城下载入库后列表不显示
  // 图片，点重新扫描也无效」）。旧实现只在挂载时排一次队列，而下载入库 / 重新扫描 /
  // 切页回来都会换一批 id ⇒ 新来的那些卡片永远是空图。用 id 串做依赖：
  // 同一批 id 重排时不重复进队（queueCovers 自己也按已缓存过滤）。
  watch(
    () => ((store.state.mods || []) as Array<{ id?: string }>).map((mod) => String((mod && mod.id) || "")).join("|"),
    () => queueCovers((store.state.mods || []) as Array<{ id?: string }>),
  );

  return {
    covers, busy, menu, keyword, gallery, avatarMissing, character, characterView,
    selected, otherIds, groups, listTitle, listBadge, OTHER_NAME,
    loadGallery, downloadAvatars, avatarSrc, openCharacter, backToCharacters, setCharacterView,
    toggleMod, openMenu, cancelMenuClose, scheduleMenuClose, closeMenu, menuAct, scan, setMenuElement,
  };
}
