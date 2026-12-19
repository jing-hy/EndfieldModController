<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 侧栏：页签导航 + 下载徽标 + 自更新入口 + 设置入口。
//
// 只吃属性、只发事件（视图层不碰状态与桥接）：tabs 由外壳给，当前页从 current 来，
// 点一下把 id 发出去，切页逻辑仍在外壳的 goTab。
// ⚠️ `data-mc-current-tab` 必须留在根节点上：无障碍/自动化通道按它回报"现在在哪一页"。
// ⚠️ `data-mc-id` 形如 tab:library：AI 用 GET /state 拿到它就能直接切页。
import { Settings } from "lucide-vue-next";
import { t } from "../../lib/i18n.js";
import UpdateBadge from "../UpdateBadge.vue";

defineProps({
  tabs: { type: Array, required: true },
  current: { type: String, default: "library" },
  activeDownloads: { type: Number, default: 0 },
});
const emit = defineEmits(["navigate", "settings"]);
</script>
<template>
  <nav class="sidebar" :data-mc-current-tab="current">
    <div class="sidebar-title">
      <span class="sidebar-brand">{{ t("终末地 Mod 管理器") }}</span>
    </div>
    <div class="nav-list">
      <!-- ⚠️ v-for 的别名不能叫 t：它会遮蔽 i18n 的 t() 函数（2026-11-28 白屏事故）。 -->
      <button v-for="tab in tabs" :key="tab.id"
              :class="['nav-item', { active: current === tab.id }]"
              :data-mc-id="'tab:' + tab.id"
              :aria-current="current === tab.id ? 'page' : undefined"
              @click="emit('navigate', tab.id)">
        <component :is="tab.icon" :size="16" />
        <span class="nav-label">{{ t(tab.name) }}</span>
        <!-- 下载徽标：只在真有活跃下载时出现（2 秒轮询，商城/下载页读同一份数字） -->
        <span v-if="tab.id === 'downloads' && activeDownloads > 0" class="nav-badge">{{ activeDownloads }}</span>
      </button>
    </div>
    <div class="sidebar-footer">
      <UpdateBadge />
      <button id="settings-btn" data-mc-id="settings:open" class="nav-item" @click="emit('settings')">
        <Settings :size="16" />
        <span class="nav-label">{{ t("设置") }}</span>
      </button>
    </div>
  </nav>
</template>
