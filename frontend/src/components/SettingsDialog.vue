<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置浮窗：
//   * 点底部齿轮在窗口中央浮出一个小窗，背景虚化；
//   * 左侧为 7 个独立分类导航（按使用频率排，最常用的「维护与诊断」放最上面）；
//   * 右侧只显示当前选中的独立分区，不再把所有分类拼成整页长滚动；
//   * 「说明」入口在左栏底部，点开在同一小窗内切换内容（左上角可返回）。
//
// ⚠️ 层级必须是 z-40：设置里的「还原游戏本体」等操作会弹 DialogHost（z-50），
//    浮层高了就把确认框盖住了（用户会以为按钮没反应）。
import {
  Settings2, Palette, FolderOpen, Download, Globe, Wrench, Info, X, ArrowLeft,
} from "lucide-vue-next";
import { store, closeSettings, showAbout, backToSettings } from "../store.js";
import { t } from "../lib/i18n.js";
import SettingsPage from "../pages/SettingsPage.vue";
import AboutPage from "../pages/AboutPage.vue";
import { useSettingsDialog } from "../viewmodels/useSettingsDialog";

// 左栏图标（顺序来自领域层的分区表，这里只按 id 映射图标，不另立一份分类表）。
const ICONS = {
  maintenance: Wrench,
  general: Settings2,
  appearance: Palette,
  downloads: Download,
  paths: FolderOpen,
  webserver: Globe,
  about: Info,
};

const {
  sections, activeSection, bodyRef, closeBtn, versionText, isAbout, title,
  pickSection,
} = useSettingsDialog();

/**
 * 左栏高亮（设计稿的 .settings-nav-item.active）。
 * 说明模式下不高亮任何一项（SPEC：「打开·说明」时左栏无高亮）。
 */
function navActive(id) {
  return store.settingsMode === "settings" && activeSection.value === id;
}
function navCurrent(id) {
  return store.settingsMode === "settings" && activeSection.value === id ? "true" : "false";
}
</script>

<template>
  <div v-if="store.settingsOpen" class="settings-overlay" role="dialog" aria-modal="true"
       :aria-label="t('设置')" @click.self="closeSettings">
    <div class="settings-dialog">
      <!-- 顶行：说明模式下多一个「返回设置」 -->
      <div class="settings-topbar">
        <button v-if="isAbout" class="btn btn-ghost btn-sm"
                data-mc-id="settings:back" @click="backToSettings">
          <ArrowLeft :size="14" />
          <span>{{ t("返回设置") }}</span>
        </button>
        <span class="settings-topbar-title">{{ title }}</span>
        <button ref="closeBtn" class="btn btn-ghost btn-sm"
                data-mc-id="settings:close" :aria-label="t('关闭设置')" :title="t('关闭（Esc）')"
                @click="closeSettings">
          <X :size="16" />
        </button>
      </div>

      <!-- 主体：左栏导航 + 右侧正文 -->
      <div class="settings-body">
        <nav class="settings-nav" :aria-label="t('设置分类')">
          <div class="settings-nav-title">{{ t("设置") }}</div>

          <button v-for="section in sections" :key="section.id"
                  class="settings-nav-item"
                  :class="navActive(section.id) ? 'active' : ''"
                  :aria-current="navCurrent(section.id)"
                  :data-mc-id="'settings:section:' + section.id"
                  @click="pickSection(section.id)">
            <component :is="ICONS[section.id]" :size="16" class="settings-nav-icon" />
            <span>{{ t(section.name) }}</span>
          </button>

          <div class="settings-nav-footer">
            <button class="settings-nav-item" data-mc-id="settings:about" @click="showAbout">
              <Info :size="16" class="settings-nav-icon" />
              <span>{{ t("说明") }}</span>
            </button>
            <div class="settings-version">{{ versionText }}</div>
          </div>
        </nav>

        <!-- 右侧内容区：独立展示当前选中的设置分区或说明页 -->
        <div ref="bodyRef" class="settings-content">
          <AboutPage v-if="isAbout" />
          <SettingsPage v-else :active-section="activeSection" />
        </div>
      </div>
    </div>
  </div>
</template>

<style src="../styles/pages/settings.css"></style>
