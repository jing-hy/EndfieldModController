<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Mod 下载队列卡（区块 3）：控制条 + 队列项列表。
// 结构照设计稿：.dl-ctrl-bar（按钮 + 右侧一句 .dl-ctrl-hint）/ .dl-queue-item 列表 /
// 全下完后用 .dl-queue-done-line 顶替列表。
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
const hasResumable = computed(() => (props.pending || []).some((item) => item && (
  item.resumable || item.status === "已暂停" || item.status === "已终止"
)));
/** 「继续」在未全部完成且处于暂停/终止/有可续传项时显示；边下边有失败项也允许直接续传。 */
const canResume = computed(() => !props.allDone
  && (hasResumable.value || (!running.value && !!(props.task && (props.task.paused || props.task.stopped)))));
async function retryStalled() {
  emit("control", "pause");
  await new Promise((r) => setTimeout(r, 400));
  emit("control", "resume");
}
const busy = (act) => props.busyAction === act;
const stallOf = (item) => (props.stalls && props.stalls[String(item && item.id)]) || { verdict: "idle", seconds: 0 };
</script>

<template>
  <Card :title="t('Mod 下载')" data-dl-card="queue">
    <template #badge>
      <span class="card-badge">
        {{ stats.imported }} {{ t("入库") }} · {{ stats.failed }} {{ t("失败") }}
        <template v-if="stats.active"> · {{ stats.active }} {{ t("项在跑") }}</template>
      </span>
    </template>

    <div class="dl-ctrl-bar">
      <template v-if="running">
        <Btn size="sm" data-dl="pause" :disabled="busy('pause')" @click="emit('control', 'pause')">{{ t("暂停") }}</Btn>
        <Btn size="sm" variant="danger" data-dl="cancel" :disabled="busy('cancel')" @click="emit('control', 'cancel')">{{ t("终止") }}</Btn>
      </template>
      <Btn v-if="canResume" size="sm" data-dl="resume" :disabled="busy('resume')" @click="emit('control', 'resume')">{{ t("继续") }}</Btn>
      <Btn size="sm" data-dl="clear" :disabled="busy('clear')" @click="emit('control', 'clear')">{{ t("清除记录") }}</Btn>
      <span class="dl-ctrl-hint">{{ t("暂停保断点，终止清半成品。") }}</span>
    </div>

    <div v-if="allDone" class="dl-queue-done-line">
      {{ t("都下完了，已入库的在下方「已下载」。") }}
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
      @retry-stalled="retryStalled"
    />
  </Card>
</template>
