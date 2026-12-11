<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 运行日志卡（本页的主角）：等宽字体、低对比底、按行着色、贴底才自动跟随。
// 自动滚动**复用** lib/autoscroll.js（用户翻上去看历史时绝不抢鼠标）。
import { computed, ref } from "vue";
import { t } from "../../lib/i18n.js";
import { Terminal } from "lucide-vue-next";
import Btn from "../ui/Btn.vue";
import { useLogAutoScroll } from "../../lib/autoscroll.js";
import { logLines, logLineTone } from "../../domain/launch";

const props = defineProps({
  text: { type: String, default: "" },
  badge: { type: Object, default: () => ({ key: "未开始", tone: "muted" }) },
});
const emit = defineEmits(["clear"]);

const box = ref(null);
const lines = computed(() => logLines(props.text));
useLogAutoScroll(box, () => props.text);
</script>

<template>
  <section class="log-card launch-log">
    <div class="log-card-head launch-log-head">
      <span class="launch-log-title">
        <Terminal :size="15" class="launch-log-icon" />{{ t("运行日志") }}
      </span>
      <span class="launch-log-state" :class="`is-${badge.tone}`">{{ t(badge.key) }}</span>
      <Btn size="sm" @click="emit('clear')">{{ t("清空") }}</Btn>
    </div>
    <div class="launch-log-body">
      <div ref="box" class="log-box launch-log-box">
        <div v-if="!lines.length" class="launch-log-empty">
          <div class="launch-log-empty-title">{{ t("还没有启动日志") }}</div>
          <div>{{ t("点「一键启动」之后，启动过程的每一行都会实时出现在这里。") }}</div>
        </div>
        <template v-else>
          <div v-for="(line, index) in lines"
               :key="index"
               class="launch-log-line"
               :class="`is-${logLineTone(line)}`">{{ line }}</div>
        </template>
      </div>
    </div>
  </section>
</template>

<style scoped>
.launch-log { display: flex; flex-direction: column; }

.launch-log-head { gap: var(--sp-2); }

.launch-log-title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: var(--fs-md);
  font-weight: 650;
  color: var(--text);
}

.launch-log-icon { color: var(--text-muted); }

/* 日志状态行：在卡头右侧，告诉用户「现在还在跟 / 已经停了」 */
.launch-log-state {
  margin-left: auto;
  font-size: var(--fs-xs);
  font-weight: 600;
  letter-spacing: 0.02em;
  color: var(--text-muted);
  white-space: nowrap;
}

.launch-log-state.is-accent { color: var(--accent); }

/* 日志区：卡片内缩一圈留白，日志框自己带圆角（与设计稿一致，比贴边更像"一块面板"） */
.launch-log-body { padding: var(--sp-3) var(--sp-4); flex: 1 1 auto; }

.launch-log-box {
  position: relative;
  height: clamp(240px, 36vh, 420px);
  flex: 1 1 auto;
}

.launch-log-line {
  white-space: pre-wrap;
  word-break: break-word;
}

.launch-log-line.is-error { color: var(--danger); font-weight: 600; }
.launch-log-line.is-warn { color: var(--warn); }
.launch-log-line.is-ok { color: var(--success); }
.launch-log-line.is-busy { color: var(--accent); }
.launch-log-line.is-normal { color: var(--log-text); }

/* 空态绝对定位铺满日志区：日志框高度是固定的，用 100% 高度会被 padding 顶出去 */
.launch-log-empty {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: var(--sp-4);
  text-align: center;
  font-size: var(--fs-sm);
  color: var(--text-muted);
}

.launch-log-empty-title {
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text);
}
</style>
