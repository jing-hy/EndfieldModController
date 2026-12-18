<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 官方文件修复卡（区块 5）：逐个文件从官方 CDN 补回。
//
// 它与依赖任务同一口径：**不给暂停/终止按钮**（每项是一次性小文件，中途停下反而在游戏目录
// 里留半套文件）。所以这张卡只有读数 —— 别在这里加一个点了没反应的开关。
// 结构照设计稿：.dl-message-line（有文件没补回时加 warn 色）→ 进度条（fill 走 warn）
// → .dl-file-list（逐行 .dl-file-row）→ 底部 .dl-warn-line。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Badge from "../ui/Badge.vue";
import ProgressBar from "./ProgressBar.vue";

const props = defineProps({
  title: { type: String, default: "" },
  badge: { type: String, default: "" },
  message: { type: String, default: "" },
  /** 仍有文件没补回（警告色 + 不自动回启动页）。 */
  warning: { type: Boolean, default: false },
  percent: { type: Number, default: 0 },
  text: { type: String, default: "" },
  /** [{ key, relative, status, tone, size, message }] */
  rows: { type: Array, default: () => [] },
  /** 复检后仍不一致的文件列表。 */
  remaining: { type: Array, default: () => [] },
  running: { type: Boolean, default: false },
  canRetry: { type: Boolean, default: false },
});
const emit = defineEmits(["cancel", "retry"]);
/** 仍有文件没补回：说明行与进度条都转警告色（设计稿 .dl-message-line.warn / .dl-progress-fill.warn）。
 * 写成函数调用：模板表达式里不留裸标识符。 */
function isWarning() {
  return props.warning;
}
function isRunning() {
  return props.running;
}
function isRetryable() {
  return props.canRetry;
}
</script>

<template>
  <Card :title="title">
    <template #badge>
      <div style="display: flex; align-items: center; gap: 8px">
        <button v-if="isRunning()" type="button" class="btn btn-secondary btn-mini"
                data-official="cancel" @click="emit('cancel')">{{ t("取消") }}</button>
        <button v-else-if="isRetryable()" type="button" class="btn btn-primary btn-mini"
                data-official="retry" @click="emit('retry')">{{ t("重试") }}</button>
        <span class="card-badge">{{ badge }}</span>
      </div>
    </template>
    <div v-if="message" :class="['dl-message-line', isWarning() ? 'warn' : '']">{{ message }}</div>
    <ProgressBar :value="percent" :label="text" :tone="isWarning() ? 'warn' : ''" />
    <div v-if="rows.length" class="dl-file-list">
      <div v-for="row in rows" :key="row.key" class="dl-file-row">
        <Badge :tone="row.tone">{{ row.status || t("等待中") }}</Badge>
        <span class="dl-file-path" :title="row.relative">{{ row.relative }}</span>
        <span v-if="row.size" class="dl-file-size">{{ row.size }}</span>
        <span v-if="row.message" class="dl-file-msg">{{ row.message }}</span>
      </div>
    </div>
    <div v-if="remaining.length" class="dl-warn-line">
      {{ t("仍不一致：") }}{{ remaining.join(t("、")) }}
    </div>
  </Card>
</template>
