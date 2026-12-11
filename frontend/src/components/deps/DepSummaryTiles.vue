<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页的状态摘要三格：已就位 / 缺失 / 下载中（第三格是去「下载」页的入口）。
// 这里**不画进度条** —— 依赖页只留「状态 + 入口」，进度与日志在「下载」页（两个真相会打架）。
//
// 模板照设计稿 `design-ref/pages/deps/preview.html` 的 `.dep-summary` 区块：
// 三格等宽（.dep-summary grid 3×1fr），第三格是可点的 `.stat-tile--clickable`。
import { t } from "../../lib/i18n.js";

defineProps({
  ok: { type: Number, default: 0 },
  missing: { type: Number, default: 0 },
  downloading: { type: Number, default: 0 },
});
const emit = defineEmits(["navigate"]);
</script>

<template>
  <div class="dep-summary">
    <div class="stat-tile">
      <span class="stat-tile-num">{{ ok }}</span>
      <span class="stat-tile-label">{{ t("已就位组件") }}</span>
    </div>
    <div class="stat-tile">
      <span :class="['stat-tile-num', { 'stat-tile-num--danger': missing > 0 }]">{{ missing }}</span>
      <span class="stat-tile-label">{{ t("缺失组件") }}</span>
    </div>
    <!-- 下载中整格可点 → 跳「下载」页；没有下载时数字退成 muted 的「—」 -->
    <div
      class="stat-tile stat-tile--clickable"
      role="button"
      tabindex="0"
      aria-label="前往下载页查看下载进度"
      @click="emit('navigate')"
      @keydown.enter="emit('navigate')"
      @keydown.space.prevent="emit('navigate')"
    >
      <span :class="['stat-tile-num', downloading > 0 ? 'stat-tile-num--active' : 'stat-tile-num--muted']">
        {{ downloading > 0 ? downloading : "—" }}
      </span>
      <span class="stat-tile-label">
        {{ downloading > 0 ? t("下载进行中 · 点此查看") : t("当前没有下载") }}
      </span>
    </div>
  </div>
</template>
