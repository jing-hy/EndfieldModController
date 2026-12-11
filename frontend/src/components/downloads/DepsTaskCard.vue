<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 依赖 / 组件下载卡（区块 7）：进度 + 提示 + 日志框。
//
// ⚠️ 日志框的内容**完全来自后端快照**（api._dep_task["log"]），这里不累积任何日志 ——
// 前端攒日志的旧做法在组件销毁时会整段丢失（用户 2026-10-03 实测）。
// 分级着色：行首 "!!" 危险色、"✓" 成功色，色值全部走令牌（旧实现里写死了 #ff6b6b）。
import { ref } from "vue";
import { t } from "../../lib/i18n.js";
import { useLogAutoScroll } from "../../lib/autoscroll.js";
import Card from "../ui/Card.vue";
import ProgressBar from "../ui/ProgressBar.vue";

const props = defineProps({
  title: { type: String, default: "" },
  badge: { type: String, default: "" },
  message: { type: String, default: "" },
  percent: { type: Number, default: 0 },
  text: { type: String, default: "" },
  /** [{ text, tone }] —— 分级判断在视图模型里做。 */
  entries: { type: Array, default: () => [] },
});

// 日志框自动滚到底（不抢鼠标、没新内容不动）
const logBox = ref(null);
useLogAutoScroll(logBox, () => props.entries);
</script>

<template>
  <Card :title="title">
    <template #badge><span class="x-badge">{{ badge }}</span></template>
    <div class="x-message">{{ message || t("（等待开始…）") }}</div>
    <ProgressBar :value="percent" :text="text" />
    <div class="x-note">
      {{ t('组件更新/补齐没有"暂停"（它是一条顺下来的流程）；要停下就关掉程序再开。') }}
    </div>
    <!-- ⚠️ 日志框任何情况都是深底（tokens.css 的 .log-box）：与页面底色区分边界，
         并且允许选中复制（user-select: text 在那里定了）。 -->
    <div v-if="entries.length" ref="logBox" class="log-box x-log">
      <div v-for="(line, i) in entries" :key="i" :class="['x-log-line', line.tone ? 'is-' + line.tone : '']">{{ line.text }}</div>
    </div>
  </Card>
</template>

<style scoped>
.x-badge {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.x-message {
  margin-bottom: var(--sp-2);
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.5;
}
.x-note {
  margin-top: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--text-muted);
  line-height: 1.5;
}
.x-log {
  margin-top: var(--sp-3);
  max-height: 420px;
  border-radius: var(--r-md);
}
.x-log-line.is-danger {
  color: var(--danger);
}
.x-log-line.is-success {
  color: var(--success);
}
</style>
