<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 单任务进度卡（区块 4：角色立绘）。一条 message + 一根进度条，没有暂停语义（后端也没有）。
import Card from "../ui/Card.vue";
import ProgressBar from "../ui/ProgressBar.vue";

defineProps({
  title: { type: String, default: "" },
  badge: { type: String, default: "" },
  message: { type: String, default: "" },
  percent: { type: Number, default: 0 },
  text: { type: String, default: "" },
});
</script>

<template>
  <Card :title="title">
    <template #badge><span class="t-badge">{{ badge }}</span></template>
    <div v-if="message" class="t-message">{{ message }}</div>
    <ProgressBar :value="percent" :text="text" />
  </Card>
</template>

<style scoped>
.t-badge {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.t-message {
  margin-bottom: var(--sp-2);
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.5;
}
</style>
