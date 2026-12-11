<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 官方文件修复卡（区块 5）：逐个文件从官方 CDN 补回。
//
// 它与依赖任务同一口径：**不给暂停/终止按钮**（每项是一次性小文件，中途停下反而在游戏目录
// 里留半套文件）。所以这张卡只有读数 —— 别在这里加一个点了没反应的开关。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Badge from "../ui/Badge.vue";
import ProgressBar from "../ui/ProgressBar.vue";

defineProps({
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
});
</script>

<template>
  <Card :title="title">
    <template #badge><span class="o-badge">{{ badge }}</span></template>
    <div v-if="message" :class="['o-message', warning ? 'is-warn' : '']">{{ message }}</div>
    <ProgressBar :value="percent" :text="text" />
    <div v-if="rows.length" class="o-files">
      <div v-for="row in rows" :key="row.key" class="o-file">
        <Badge :tone="row.tone">{{ row.status || t("等待中") }}</Badge>
        <span class="o-file-name" :title="row.relative">{{ row.relative }}</span>
        <span v-if="row.size" class="o-file-size">{{ row.size }}</span>
        <span v-if="row.message" :class="['o-file-msg', row.tone === 'danger' ? 'is-danger' : '']">{{ row.message }}</span>
      </div>
    </div>
    <div v-if="remaining.length" class="o-remaining">
      {{ t("仍不一致：") }}{{ remaining.join(t("、")) }}
    </div>
  </Card>
</template>

<style scoped>
.o-badge {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.o-message {
  margin-bottom: var(--sp-2);
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.5;
}
.o-message.is-warn {
  color: var(--warn);
}
.o-files {
  display: flex;
  flex-direction: column;
  gap: 3px;
  margin-top: var(--sp-3);
  padding-top: var(--sp-2);
  border-top: 1px solid var(--border);
}
.o-file {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--text-muted);
  min-width: 0;
}
.o-file-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text);
}
.o-file-size {
  flex: none;
}
.o-file-msg {
  flex: none;
  max-width: 40%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.o-file-msg.is-danger {
  color: var(--danger);
}
.o-remaining {
  margin-top: var(--sp-2);
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--warn);
  word-break: break-all;
}
</style>
