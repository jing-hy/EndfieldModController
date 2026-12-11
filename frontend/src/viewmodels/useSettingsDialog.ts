// SPDX-License-Identifier: AGPL-3.0-only
// 设置浮窗的**视图模型**：左栏导航与正文的滚动联动、版本号、Esc 与焦点归还。
//
// 分工：视图（SettingsDialog.vue）只负责结构与样式；这里决定"现在高亮哪一项、滚到哪里、
// 什么时候聚焦关闭按钮"。分类表来自领域层 domain/settings（顺序即信息架构，冻结）。
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { loadSettings } from "../lib/settings.js";
import { backToSettings, closeSettings, refreshState, store } from "../store.js";
import { SETTINGS_SECTIONS, isSettingsSection } from "../domain/settings";

export function useSettingsDialog() {
  /** 左栏分类（图标由视图按 id 映射，视图不认识"有哪些分类"这件事）。 */
  const sections = SETTINGS_SECTIONS;
  const activeSection = ref(isSettingsSection(store.settingsSection) ? store.settingsSection : "general");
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

  // ── 滚动联动 ────────────────────────────────────────────────────────────
  let scrollRaf = 0;

  function sectionEl(id: string): HTMLElement | null {
    return document.getElementById("settings-section-" + id);
  }

  /** 分组相对正文滚动容器的偏移（用 getBoundingClientRect 而不是 offsetTop：
   *  offsetTop 会因为分组里有定位上下文而算错）。 */
  function sectionTop(el: HTMLElement): number {
    const body = bodyRef.value;
    if (!body) return 0;
    return el.getBoundingClientRect().top - body.getBoundingClientRect().top + body.scrollTop;
  }

  function scrollToSection(id: string, smooth = true): void {
    const el = sectionEl(id);
    const body = bodyRef.value;
    if (!el || !body) return;
    body.scrollTo({ top: Math.max(0, sectionTop(el) - 8), behavior: smooth ? "smooth" : "auto" });
  }

  /** 点左栏：从「说明」回到设置，并滚到该分组。 */
  function pickSection(id: string): void {
    if (!isSettingsSection(id)) return;
    if (store.settingsMode === "about") backToSettings();
    store.settingsSection = id;
    activeSection.value = id;
    void nextTick(() => scrollToSection(id));
  }

  /**
   * 滚动时高亮左栏。
   * ⚠️ 只改本地 activeSection，**不回写 store** —— 否则"打开到某分类"与"滚到哪算哪"
   * 两个真源互相打架，会出现点了分类马上又跳回上一个的情况。
   */
  function onBodyScroll(): void {
    if (scrollRaf) return;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      if (!bodyRef.value || store.settingsMode !== "settings") return;
      const marker = bodyRef.value.scrollTop + 24;
      let current = sections[0].id;
      for (const section of sections) {
        const el = sectionEl(section.id);
        if (el && sectionTop(el) <= marker) current = section.id;
      }
      activeSection.value = current;
    });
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
    const wanted = isSettingsSection(store.settingsSection) ? store.settingsSection : "general";
    activeSection.value = wanted;
    await nextTick();
    await nextTick();
    scrollToSection(wanted, false);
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

  // 外部（新手引导第 4 步 / #settings 深链 / UI 自动化）指定了分类 ⇒ 滚过去
  watch(
    () => store.settingsSection,
    (id) => {
      if (!store.settingsOpen || store.settingsMode !== "settings") return;
      if (!isSettingsSection(id)) return;
      activeSection.value = id;
      void nextTick(() => scrollToSection(id));
    },
  );

  // 设置 ↔ 说明切换：说明从**顶部**开始看（否则停在设置正文上次滚到的位置，
  // 用户会说"点说明跳到了中间"）；回设置时回到原来的分类。
  watch(
    () => store.settingsMode,
    (mode) => {
      if (!store.settingsOpen) return;
      void nextTick(() => {
        const body = bodyRef.value;
        if (!body) return;
        if (mode === "about") {
          body.scrollTo({ top: 0, behavior: "auto" });
          return;
        }
        const wanted = isSettingsSection(store.settingsSection) ? store.settingsSection : "general";
        scrollToSection(wanted, false);
      });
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
    if (scrollRaf) {
      cancelAnimationFrame(scrollRaf);
      scrollRaf = 0;
    }
  });

  return {
    sections, activeSection, bodyRef, closeBtn, version, versionText,
    isAbout, title, pickSection, onBodyScroll, scrollToSection, loadVersion,
  };
}

export type SettingsDialogViewModel = ReturnType<typeof useSettingsDialog>;