<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页的状态摘要三格：已就位 / 缺失 / 下载中（第三格是去「下载」页的入口）。
// 这里**不画进度条** —— 依赖页只留「状态 + 入口」，进度与日志在「下载」页（两个真相会打架）。
import { t } from "../../lib/i18n.js";

defineProps({
  ok: { type: Number, default: 0 },
  missing: { type: Number, default: 0 },
  downloading: { type: Number, default: 0 },
});
const emit = defineEmits(["navigate"]);
</script>

<template>
  <div class="stat-grid">
    <div class="stat-tile">
      <div class="stat-value">{{ ok }}</div>
      <div class="stat-label">{{ t("已就位组件") }}</div>
    </div>
    <div :class="['stat-tile', { 'is-danger': missing > 0 }]">
      <div class="stat-value">{{ missing }}</div>
      <div class="stat-label">{{ t("缺失组件") }}</div>
    </div>
    <button type="button" class="stat-tile is-clickable" @click="emit('navigate')">
      <div class="stat-value">{{ downloading > 0 ? downloading : "—" }}</div>
      <div class="stat-label">
        {{ downloading > 0 ? t("下载进行中 · 点此查看") : t("当前没有下载") }}
      </div>
    </button>
  </div>
</template>

<style scoped>
.stat-grid {
  display: grid;
  gap: var(--sp-3);
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
}

/* 摘要格：数字 + 副标题。可点的那格用边框变化表达可点，不额外加按钮。 */
.stat-tile {
  display: flex;
  flex-direction: column;
  gap: 2px;
  text-align: left;
  padding: var(--sp-3) var(--sp-4);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
  box-shadow: var(--sh-sm);
  color: var(--text);
}

.stat-tile.is-clickable {
  cursor: pointer;
  transition: border-color 0.12s, background 0.12s, box-shadow 0.12s;
}

.stat-tile.is-clickable:hover {
  border-color: var(--border-strong);
  background: var(--surface-2);
}

.stat-tile.is-clickable:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}

.stat-value {
  font-size: var(--fs-xl);
  line-height: 28px;
  font-weight: 650;
  letter-spacing: -0.01em;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

.stat-tile.is-danger .stat-value {
  color: var(--danger);
}

.stat-label {
  font-size: var(--fs-xs);
  color: var(--text-muted);
  line-height: 16px;
}
</style>
