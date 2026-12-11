<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Mod 下载队列卡（区块 3）：控制条 + 队列项列表。
// 控制按钮跟着任务状态出（running ⇒ 暂停/终止；否则 ⇒ 继续），**不发一个点了没反应的按钮**。
import { computed } from "vue";
import { t } from "../../lib/i18n.js";
import { itemPercent, itemTone, progressText, queueStats, speedText } from "../../domain/downloads";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import QueueItem from "./QueueItem.vue";

const props = defineProps({
  task: { type: Object, default: null },
  pending: { type: Array, default: () => [] },
  /** item.id → { verdict, seconds }（视图模型里由领域函数算出）。 */
  stalls: { type: Object, default: () => ({}) },
  /** 正在请求中的控制动作名（空 = 空闲）。 */
  busyAction: { type: String, default: "" },
  /** 队列里没有待办、但还留着已入库记录（给一句"都下完了"的说明）。 */
  allDone: { type: Boolean, default: false },
});
const emit = defineEmits(["control"]);

const stats = computed(() => queueStats(
  (props.task && props.task.items) || [],
  (props.task && props.task.counts) || null,
));
const running = computed(() => !!(props.task && props.task.running));
/** 「继续」在暂停/终止之后才有意义；跑着的队列不给一个点了没反应的继续。 */
const canResume = computed(() => !running.value);
const busy = (act) => props.busyAction === act;
const stallOf = (item) => (props.stalls && props.stalls[String(item && item.id)]) || { verdict: "idle", seconds: 0 };
</script>

<template>
  <Card :title="t('Mod 下载')" data-dl-card="queue">
    <template #badge>
      <span class="q-head-badge">
        <span>{{ stats.imported }} {{ t("入库") }} · {{ stats.failed }} {{ t("失败") }}</span>
        <span v-if="stats.active" class="q-head-active">{{ stats.active }} {{ t("项在跑") }}</span>
      </span>
    </template>

    <div class="q-controls">
      <template v-if="running">
        <Btn size="sm" data-dl="pause" :disabled="busy('pause')" @click="emit('control', 'pause')">{{ t("暂停") }}</Btn>
        <Btn size="sm" variant="danger" data-dl="cancel" :disabled="busy('cancel')" @click="emit('control', 'cancel')">{{ t("终止") }}</Btn>
      </template>
      <Btn v-else-if="canResume" size="sm" data-dl="resume" :disabled="busy('resume')" @click="emit('control', 'resume')">{{ t("继续") }}</Btn>
      <Btn size="sm" data-dl="clear" :disabled="busy('clear')" @click="emit('control', 'clear')">{{ t("清除记录") }}</Btn>
      <span class="q-controls-note">{{ t("「暂停」保留断点，「终止」会清掉半成品。") }}</span>
    </div>

    <div class="q-list">
      <div v-if="allDone" class="q-done-hint">
        {{ t("队列里的都下完了 —— 已入库的都在下面「已下载」里。") }}
      </div>
      <QueueItem
        v-for="(item, index) in pending"
        :key="item.id || index"
        :item="item"
        :stall="stallOf(item)"
        :percent="itemPercent(item)"
        :progress-text="progressText(item)"
        :speed-text="speedText(item.speed_bps)"
        :tone="itemTone(item.status)"
      />
    </div>
  </Card>
</template>

<style scoped>
.q-head-badge {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.q-head-active {
  color: var(--accent);
  border: 1px solid color-mix(in srgb, var(--accent) 30%, transparent);
  background: var(--accent-soft);
  border-radius: var(--r-sm);
  padding: 1px 6px;
  line-height: 16px;
}
.q-controls {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex-wrap: wrap;
  padding-bottom: var(--sp-3);
  border-bottom: 1px solid var(--border);
}
.q-controls-note {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.q-list {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding-top: var(--sp-3);
}
.q-done-hint {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
</style>