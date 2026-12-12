<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置浮窗（2026-11-28 用户要求）：
//   * 侧栏不再有「设置」「说明」两个页面；点底部齿轮在窗口中央浮出一个小窗，背景虚化；
//   * 小窗内左侧是设置导航（8 类），但右侧是**一整页可连续滚动**的内容 ——
//     点左栏只是滚到对应分组，不再"切标签"（用户明确：要能直接滑到底）；
//   * 「说明」入口在左栏底部，点开在同一小窗内切换内容（左上角可返回）。
//
// ⚠️ 层级必须是 z-40：设置里的「还原游戏本体」等操作会弹 DialogHost（z-50），
//    浮层高了就把确认框盖住了（用户会以为按钮没反应）。
//
// 结构 / 类名 100% 照设计稿 design-ref/pages/settings/preview.html：
//   .settings-overlay > .settings-dialog > (.settings-topbar, .settings-body)
//   .settings-body > (.settings-nav, .settings-content)
// 样式整份在 styles/pages/settings.css（下面 <style src> 引入），本文件不再写视觉。
//
// 视图只管结构与样式：导航高亮/滚动联动、版本号、Esc 与焦点归还在
// viewmodels/useSettingsDialog（纯 TS，可单测）。
import {
  Settings2, Palette, FolderOpen, Download, Globe, Wrench, FileText, Info, X, ArrowLeft,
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
  log: FileText,
  about: Info,
};

const {
  sections, activeSection, bodyRef, closeBtn, versionText, isAbout, title,
  pickSection, onBodyScroll,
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

        <!-- 正文滚动区：设置正文（8 个分区）或说明层，两态共用同一个滚动容器 -->
        <div ref="bodyRef" class="settings-content" @scroll="onBodyScroll">
          <AboutPage v-if="isAbout" />
          <SettingsPage v-else />
        </div>
      </div>
    </div>
  </div>
</template>

<style src="../styles/pages/settings.css"></style>
