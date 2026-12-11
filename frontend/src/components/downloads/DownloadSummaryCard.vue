<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 下载汇总卡（区块 2）：四格读数 + 打开下载目录 + 出错时的重试。
// 结构照设计稿：.stat-row > .stat-cell（.stat-label + .stat-value）/ 出错用
// .error-hint-bar（.err-msg + 重试）/ 读取中用 .dl-loading-row（.loading-spinner）。
// 纯装配：数值、状态与角标文案都在 viewmodels/useDownloads 里算好。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";

defineProps({
  /** loading | error | idle | active（决定角标与统计格显示"读数"还是"—"）。 */
  state: { type: String, default: "loading" },
  badge: { type: String, default: "" },
  /** [{ key, label, value }] —— 视图只负责摆位置。 */
  cells: { type: Array, default: () => [] },
  errorMessage: { type: String, default: "" },
});
const emit = defineEmits(["open-dir", "retry"]);
</script>

<template>
  <Card :title="t('下载')" data-dl-card="summary">
    <template #badge>
      <span class="card-badge" :title="badge">{{ badge }}</span>
    </template>

    <div class="stat-row">
      <div v-for="cell in cells" :key="cell.key" class="stat-cell">
        <span class="stat-label">{{ cell.label }}</span>
        <!-- 拿不到读数时（设计稿 .stat-value.placeholder）字号/字重退回常规灰字 -->
        <span :class="['stat-value', cell.value === '—' ? 'placeholder' : '']">{{ cell.value }}</span>
      </div>
    </div>

    <div v-if="errorMessage" class="error-hint-bar">
      <span class="err-msg">{{ errorMessage }}</span>
      <Btn size="sm" data-dl="retry" @click="emit('retry')">{{ t("重试") }}</Btn>
    </div>

    <div v-if="state === 'loading'" class="dl-loading-row">
      <div class="loading-spinner"></div>
      {{ t("正在读取下载状态…") }}
    </div>

    <div style="display:flex;align-items:center;gap:var(--sp-2);margin-top:var(--sp-3);">
      <Btn size="sm" data-dl="open-dir" @click="emit('open-dir')">{{ t("打开下载目录") }}</Btn>
      <span class="dl-footer-note" style="margin-top:0;">
        {{ t("下载在后台进行，切到别的页面也不会停；随时可以再往里加任务。") }}
      </span>
    </div>
  </Card>
</template>
