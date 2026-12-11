<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 依赖 / 组件下载卡（区块 7）：进度 + 提示 + 日志框。
// 结构照设计稿：.dl-message-line → 进度条 → .dl-footer-note → .dl-log-wrap > .log-box
// （日志行按分级挂 .log-line-err / .log-line-ok / .log-line-info）。
//
// ⚠️ 日志框的内容**完全来自后端快照**（api._dep_task["log"]），这里不累积任何日志 ——
// 前端攒日志的旧做法在组件销毁时会整段丢失（用户 2026-10-03 实测）。
// 分级着色：行首 "!!" 危险色、"✓" 成功色，色值全部走令牌（旧实现里写死了 #ff6b6b）。
import { ref } from "vue";
import { t } from "../../lib/i18n.js";
import { useLogAutoScroll } from "../../lib/autoscroll.js";
import Card from "../ui/Card.vue";
import ProgressBar from "./ProgressBar.vue";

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
    <template #badge><span class="card-badge">{{ badge }}</span></template>
    <div class="dl-message-line">{{ message || t("（等待开始…）") }}</div>
    <ProgressBar :value="percent" :label="text" />
    <div class="dl-footer-note">
      {{ t('组件更新/补齐没有"暂停"（它是一条顺下来的流程）；要停下就关掉程序再开。') }}
    </div>
    <!-- ⚠️ 日志框任何情况都是深底（tokens.css 的 .log-box）：与页面底色区分边界，
         并且允许选中复制（user-select: text 在那里定了）。 -->
    <div v-if="entries.length" class="dl-log-wrap">
      <div ref="logBox" class="log-box">
        <template v-for="(line, i) in entries" :key="i">
          <div v-if="line.tone === 'danger'" class="log-line-err">{{ line.text }}</div>
          <div v-else-if="line.tone === 'success'" class="log-line-ok">{{ line.text }}</div>
          <div v-else class="log-line-info">{{ line.text }}</div>
        </template>
      </div>
    </div>
  </Card>
</template>
