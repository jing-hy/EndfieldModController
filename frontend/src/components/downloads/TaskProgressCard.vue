<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 单任务进度卡（区块 4：角色立绘）。结构照设计稿：.dl-message-line 一行说明 +
// 一根 .dl-progress-bar。没有暂停语义（后端也没有），所以卡里不放控制按钮。
import Card from "../ui/Card.vue";
import ProgressBar from "./ProgressBar.vue";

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
    <template #badge><span class="card-badge">{{ badge }}</span></template>
    <div v-if="message" class="dl-message-line">{{ message }}</div>
    <ProgressBar :value="percent" :label="text" />
  </Card>
</template>
