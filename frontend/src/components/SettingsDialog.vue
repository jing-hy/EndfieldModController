<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置浮窗（2026-11-28 用户要求）：
//   * 侧栏不再有「设置」「说明」两个页面；点底部齿轮在窗口中央浮出一个小窗，背景虚化；
//   * 小窗内左侧是设置导航（8 类），但右侧是**一整页可连续滚动**的内容 ——
//     点左栏只是滚到对应分组，不再"切标签"（用户明确：要能直接滑到底）；
//   * 「说明」放在小窗底部，点开在同一小窗内切换内容（左上角可返回）。
//
// ⚠️ 层级必须是 z-40：设置里的「还原游戏本体」等操作会弹 DialogHost（z-50），
//    浮层高了就把确认框盖住了（用户会以为按钮没反应）。
//
// 视图只管结构与样式：导航高亮/滚动联动、版本号、Esc 与焦点归还在
// viewmodels/useSettingsDialog（纯 TS，可单测）。
import {
  Settings2, Palette, FolderOpen, Download, Globe, Wrench, Bug, Info, X, ArrowLeft,
} from "lucide-vue-next";
import { store, closeSettings, showAbout, backToSettings } from "../store.js";
import { t } from "../lib/i18n.js";
import SettingsPage from "../pages/SettingsPage.vue";
import AboutPage from "../pages/AboutPage.vue";
import { useSettingsDialog } from "../viewmodels/useSettingsDialog";

// 左栏图标（顺序来自领域层的分区表，这里只按 id 映射图标，不另立一份分类表）。
const ICONS = {
  general: Settings2,
  appearance: Palette,
  paths: FolderOpen,
  downloads: Download,
  webserver: Globe,
  maintenance: Wrench,
  debug: Bug,
  about: Info,
};

const {
  sections, activeSection, bodyRef, closeBtn, versionText, isAbout, title,
  pickSection, onBodyScroll,
} = useSettingsDialog();
</script>

<template>
  <div v-if="store.settingsOpen" class="settings-overlay" role="dialog" aria-modal="true"
       :aria-label="t('设置')">
    <!-- 背景虚化：点遮罩关闭 -->
    <div class="settings-backdrop" @click="closeSettings"></div>
    <section class="settings-card" @click.stop>
      <div class="settings-columns">
        <aside class="settings-nav" :aria-label="t('设置分类')">
          <div class="settings-brand">{{ t("设置") }}</div>
          <nav class="settings-nav-list">
            <button v-for="section in sections" :key="section.id"
                    :data-mc-id="'settings:section:' + section.id"
                    class="settings-nav-item"
                    :class="{ active: store.settingsMode === 'settings' && activeSection === section.id }"
                    :aria-current="store.settingsMode === 'settings' && activeSection === section.id ? 'true' : 'false'"
                    @click="pickSection(section.id)">
              <component :is="ICONS[section.id]" :size="16" />
              <span>{{ t(section.name) }}</span>
            </button>
          </nav>
        </aside>
        <div class="settings-main">
          <header class="settings-head">
            <button v-if="isAbout" class="settings-back"
                    data-mc-id="settings:back" @click="backToSettings">
              <ArrowLeft :size="14" />
              <span>{{ t("返回设置") }}</span>
            </button>
            <span class="settings-title">{{ title }}</span>
            <button ref="closeBtn" class="settings-close" data-mc-id="settings:close"
                    :aria-label="t('关闭设置')" :title="t('关闭（Esc）')" @click="closeSettings">
              <X :size="16" />
            </button>
          </header>
          <div ref="bodyRef" class="settings-body" @scroll="onBodyScroll">
            <AboutPage v-if="isAbout" />
            <SettingsPage v-else />
          </div>
        </div>
      </div>
      <footer class="settings-foot">
        <button class="settings-link" data-mc-id="settings:about" @click="showAbout">
          <Info :size="14" />
          <span>{{ t("说明") }}</span>
        </button>
        <span class="settings-version">{{ versionText }}</span>
      </footer>
    </section>
  </div>
</template>

<style scoped>
.settings-overlay {
  position: fixed;
  inset: 0;
  z-index: 40;              /* 必须低于 DialogHost(50) / Toast(60) / 引导(800) */
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--sp-5);
}
.settings-backdrop {
  position: absolute;
  inset: 0;
  background: var(--overlay-mask);
  -webkit-backdrop-filter: blur(10px);
  backdrop-filter: blur(10px);
}
.settings-card {
  position: relative;
  display: flex;
  flex-direction: column;
  width: min(880px, 92vw);
  height: min(640px, 88vh);
  min-width: 0;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--r-lg);
  box-shadow: var(--sh-lg);
  overflow: hidden;
  animation: settings-in 0.16s ease-out;
}
@keyframes settings-in {
  from { opacity: 0; transform: scale(0.985) translateY(4px); }
  to { opacity: 1; transform: none; }
}
@media (prefers-reduced-motion: reduce) {
  .settings-card { animation: none; }
}
.settings-columns {
  display: flex;
  flex: 1;
  min-height: 0;
}
/* 左栏：窄、暗一层、工业标签风格（与侧栏 .sidebar-title 同一套语汇） */
.settings-nav {
  width: 176px;
  flex: none;
  display: flex;
  flex-direction: column;
  min-height: 0;
  border-right: 1px solid var(--border);
  background: var(--surface-2);
}
.settings-brand {
  height: 44px;
  display: flex;
  align-items: center;
  padding: 0 var(--sp-4);
  font-size: var(--fs-xs);
  font-weight: 700;
  letter-spacing: 0.1em;
  color: var(--text-muted);
  border-bottom: 1px solid var(--border);
}
.settings-nav-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--sp-2) var(--sp-2) var(--sp-3);
}
.settings-nav-item {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  width: 100%;
  height: 34px;
  padding: 0 var(--sp-2);
  margin: 1px 0;
  border: none;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-muted);
  font-size: var(--fs-base);
  text-align: left;
  cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.settings-nav-item:hover {
  background: var(--surface);
  color: var(--text);
}
.settings-nav-item.active {
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 600;
}
.settings-nav-item:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}
.settings-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.settings-head {
  flex: none;
  height: 44px;
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: 0 var(--sp-3) 0 var(--sp-4);
  border-bottom: 1px solid var(--border);
}
.settings-title {
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text);
}
.settings-back {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  padding: 4px var(--sp-2);
  border: none;
  border-radius: var(--r-md);
  background: transparent;
  font-size: var(--fs-sm);
  color: var(--text-muted);
  cursor: pointer;
}
.settings-back:hover {
  background: var(--surface-2);
  color: var(--text);
}
.settings-close {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
}
.settings-close:hover {
  background: var(--surface-2);
  color: var(--text);
}
.settings-close:focus-visible,
.settings-back:focus-visible,
.settings-link:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}
.settings-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--sp-4) var(--sp-5) var(--sp-4);
  scroll-behavior: smooth;
}
.settings-foot {
  flex: none;
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  padding: 6px var(--sp-4);
  border-top: 1px solid var(--border);
  background: var(--surface-2);
}
.settings-link {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-1);
  padding: 4px var(--sp-2);
  border: none;
  border-radius: var(--r-md);
  background: transparent;
  font-size: var(--fs-sm);
  color: var(--text-muted);
  cursor: pointer;
}
.settings-link:hover {
  background: var(--surface);
  color: var(--text);
}
.settings-version {
  margin-left: auto;
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
</style>
