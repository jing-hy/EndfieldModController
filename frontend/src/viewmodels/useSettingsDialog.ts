// SPDX-License-Identifier: AGPL-3.0-only
// 设置浮窗的**视图模型**：左栏独立分区切换、版本号、Esc 与焦点归还。
//
// 分工：视图（SettingsDialog.vue）只负责结构与样式；这里决定"当前显示哪一独立分区、
// 切换时回顶、什么时候聚焦关闭按钮"。分类表来自领域层 domain/settings。
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { loadSettings } from "../lib/settings.js";
import { backToSettings, closeSettings, refreshState, store } from "../store.js";
import {
  DEFAULT_SETTINGS_SECTION,
  SETTINGS_SECTIONS,
  normalizeSettingsSection,
} from "../domain/settings";

export function useSettingsDialog() {
  /** 左栏分类（图标由视图按 id 映射，视图不认识"有哪些分类"这件事）。 */
  const sections = SETTINGS_SECTIONS;
  const resolveSection = (value: unknown): string =>
    normalizeSettingsSection(value) || DEFAULT_SETTINGS_SECTION;

  const activeSection = ref(resolveSection(store.settingsSection));
  const bodyRef = ref<HTMLElement | null>(null);
  const closeBtn = ref<HTMLElement | null>(null);
  const version = ref("");

  const isAbout = computed(() => store.settingsMode === "about");
  const title = computed(() => t(isAbout.value ? "说明" : "设置"));
  const versionText = computed(() => {
    const parts: string[] = [];
    if (version.value) parts.push("v" + version.value);
    if (((store.state as Record<string, unknown>).edition as string) === "lite") parts.push(t("轻量版"));
    return parts.join(" · ");
  });

  function scrollTop(): void {
    const body = bodyRef.value;
    if (body && body.scrollTo) body.scrollTo({ top: 0, behavior: "auto" });
  }

  /** 点左栏：从「说明」回到设置，并切换到该独立分区（回到顶部）。 */
  function pickSection(id: string): void {
    const resolved = normalizeSettingsSection(id);
    if (!resolved) return;
    if (store.settingsMode === "about") backToSettings();
    store.settingsSection = resolved;
    activeSection.value = resolved;
    void nextTick(() => scrollTop());
  }

  // ── 版本号（与 UpdateBadge 同源：get_app_info，等桥就绪后再问）─────────
  async function loadVersion(): Promise<void> {
    if (version.value) return;
    try {
      const info = (await call("get_app_info")) as Record<string, unknown> | null;
      if (info && info.version) version.value = String(info.version);
    } catch {
      /* 拿不到就不显示版本 */
    }
  }

  // ── 打开 / 关闭 ────────────────────────────────────────────────────────
  let lastFocus: Element | null = null;

  async function onOpen(): Promise<void> {
    lastFocus = document.activeElement;
    loadSettings();
    // 设置里的路径/状态卡依赖 store.state：刷新放后台，别卡住开窗。
    void refreshState().then(() => loadSettings()).catch(() => {});
    const wanted = resolveSection(store.settingsSection);
    store.settingsSection = wanted;
    activeSection.value = wanted;
    await nextTick();
    scrollTop();
    if (closeBtn.value && closeBtn.value.focus) closeBtn.value.focus();
  }

  function onClose(): void {
    if (lastFocus && (lastFocus as HTMLElement).focus) {
      try {
        (lastFocus as HTMLElement).focus();
      } catch {
        /* 焦点还回去失败无所谓 */
      }
    }
    lastFocus = null;
  }

  watch(
    () => store.settingsOpen,
    (open) => {
      if (open) void onOpen();
      else onClose();
    },
    { immediate: true },
  );

  // 外部（新手引导第 4 步 / #settings 深链 / UI 自动化）指定了分类 ⇒ 切过去并回顶
  watch(
    () => store.settingsSection,
    (id) => {
      const resolved = normalizeSettingsSection(id);
      if (!resolved) return;
      activeSection.value = resolved;
      if (!store.settingsOpen || store.settingsMode !== "settings") return;
      void nextTick(() => scrollTop());
    },
  );

  // 设置 ↔ 说明切换：回到顶部
  watch(
    () => store.settingsMode,
    () => {
      if (!store.settingsOpen) return;
      void nextTick(() => scrollTop());
    },
  );

  // 版本号：等桥就绪再问（子组件 onMounted 早于桥就绪）
  watch(
    () => store.ready,
    (ready) => {
      if (ready) void loadVersion();
    },
    { immediate: true },
  );

  function onKeydown(event: KeyboardEvent): void {
    if (!store.settingsOpen) return;
    if (event.key === "Escape") {
      event.preventDefault();
      closeSettings();
    }
  }

  onMounted(() => window.addEventListener("keydown", onKeydown));
  onUnmounted(() => {
    window.removeEventListener("keydown", onKeydown);
  });

  return {
    sections, activeSection, bodyRef, closeBtn, version, versionText,
    isAbout, title, pickSection, loadVersion,
  };
}

export type SettingsDialogViewModel = ReturnType<typeof useSettingsDialog>;
