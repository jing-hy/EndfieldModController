<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 运行日志卡（本页的主角）：等宽字体、低对比底、按行着色、贴底才自动跟随。
// 自动滚动**复用** lib/autoscroll.js（用户翻上去看历史时绝不抢鼠标）。
//
// DOM 与类名照 design-ref/pages/launch/preview.html ④「运行日志」区块；
// 样式在 src/styles/pages/launch.css。
import { computed, ref } from "vue";
import { t } from "../../lib/i18n.js";
import { useLogAutoScroll } from "../../lib/autoscroll.js";
import { logLines, logLineTone } from "../../domain/launch";

const props = defineProps({
  text: { type: String, default: "" },
  badge: { type: Object, default: () => ({ key: "未开始", tone: "muted" }) },
});
const emit = defineEmits(["clear"]);

// 日志框只在有日志时渲染（空态与它同高，卡片高度不跳变）
const box = ref(null);
// 语气类名由 domain 判完（logLineTone），这里只做「语气 → 设计稿类名」的查表
const rows = computed(() => logLines(props.text).map((line) => {
  const tone = logLineTone(line);
  return {
    line,
    is: {
      error: tone === "error",
      warn: tone === "warn",
      success: tone === "ok",
      active: tone === "busy",
    },
  };
}));
/** 卡头状态行：跟随中 = accent，停了 / 未开始 = muted（设计稿的两个变体）。 */
const statusCls = computed(() => ({
  running: props.badge.tone === "accent",
  stopped: props.badge.tone !== "accent",
}));
useLogAutoScroll(box, () => props.text);
</script>

<template>
  <section class="card">
    <div class="log-card-head">
      <span class="log-card-title">{{ t("运行日志") }}</span>
      <span class="log-card-status"
            :class="{
              'log-card-status--running': statusCls.running,
              'log-card-status--stopped': statusCls.stopped,
            }">{{ t(badge.key) }}</span>
      <button class="btn btn-secondary btn-sm" @click="emit('clear')">{{ t("清空") }}</button>
    </div>
    <div class="log-box-wrap">
      <!-- 空态：与日志框等高，切换「有/无日志」时卡片不跳变 -->
      <div v-if="!rows.length" class="log-empty">
        <svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.4" viewBox="0 0 24 24"
             style="opacity: .5; color: var(--text-muted)"><path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" /><polyline points="14 2 14 8 20 8" /></svg>
        <div class="log-empty-title">{{ t("还没有启动日志") }}</div>
        <div class="log-empty-desc">{{ t("点「一键启动」之后，启动过程的每一行都会实时出现在这里。") }}</div>
      </div>
      <!-- 日志框：按行渲染 + 行级着色（只改 color，不改背景） -->
      <div v-else ref="box" class="log-box">
        <div v-for="(row, index) in rows"
             :key="index"
             class="log-line"
             :class="{
               'log-line--error': row.is.error,
               'log-line--warn': row.is.warn,
               'log-line--success': row.is.success,
               'log-line--active': row.is.active,
             }">{{ row.line }}</div>
      </div>
    </div>
  </section>
</template>
