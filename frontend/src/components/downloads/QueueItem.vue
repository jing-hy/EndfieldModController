<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 队列里的一项（区块 3 的最小单元）：只吃属性，不发事件 —— 队列级的操作在卡片头上。
// 结构照设计稿 .dl-queue-item（封面 + 信息列：标题行 / 进度行 / 元信息行 / 条件行）。
//
// 「算不算停滞」是领域层的判断（domain/downloads.evaluateStall），这里只把结论翻成一句话：
// 停滞与不可达必须说出来，否则用户看到的就是"进度条一动不动"。
import { t } from "../../lib/i18n.js";
import { showsSpeed } from "../../domain/downloads";
import Badge from "../ui/Badge.vue";
import Btn from "../ui/Btn.vue";
import ProgressBar from "./ProgressBar.vue";

const emit = defineEmits(["retry-stalled"]);

const props = defineProps({
  item: { type: Object, default: () => ({}) },
  /** { verdict, seconds }：来自视图模型（领域函数算的）。 */
  stall: { type: Object, default: () => ({ verdict: "idle", seconds: 0 }) },
  percent: { type: Number, default: 0 },
  progressText: { type: String, default: "" },
  speedText: { type: String, default: "—" },
  tone: { type: String, default: "muted" },
});

const title = () => props.item.title || props.item.name || props.item.url || "";
const failed = () => String(props.item.status || "") === "失败";
const manual = () => String(props.item.status || "") === "需手动解压";
/** 失败项的进度条用危险色（设计稿 .dl-progress-fill.danger）。 */
const fillTone = () => (failed() ? "danger" : "");
</script>

<template>
  <div class="dl-queue-item">
    <div class="dl-cover">
      <img v-if="item.cover_data" :src="item.cover_data" alt="" loading="lazy" decoding="async" />
      <span v-else>{{ t("无图") }}</span>
    </div>

    <div class="dl-info">
      <div class="dl-title-row">
        <span class="dl-title" :title="title()">{{ title() }}</span>
        <Badge :tone="tone">{{ t(item.status || "等待中") }}</Badge>
        <span v-if="item.author" class="dl-author">{{ item.author }}</span>
      </div>

      <ProgressBar :value="percent" :label="progressText" :tone="fillTone()" />

      <div class="dl-meta-row">
        <!-- 速度只在「下载中」显示：解压中 / 已入库 的 speed_bps 是残留值（见 domain/downloads.showsSpeed） -->
        <span v-if="showsSpeed(item)" class="dl-speed">{{ t("速度") }} {{ speedText }}</span>
        <span v-if="item.site_category">{{ item.site_category }}</span>
        <span v-if="item.message" :class="['dl-message', failed() ? 'danger' : '']">{{ item.message }}</span>
      </div>

      <!-- 停滞 / 换线路：都在正常跑，但"看得见的解释"比一个不动的进度条有用 -->
      <div v-if="stall.verdict === 'stalled'" class="dl-cond-row">
        <span class="dl-stall-hint">
          <template v-if="stall.seconds > 0">
            ⚠ {{ t("已停滞") }} {{ stall.seconds }} {{ t("秒（线路不动，可点右侧换线重试）") }}
          </template>
          <template v-else>⚠ {{ t("已停滞（可点右侧换线重试）") }}</template>
        </span>
        <Btn size="sm" @click="emit('retry-stalled')">{{ t("换线重试") }}</Btn>
      </div>
      <div v-else-if="stall.verdict === 'unreachable'" class="dl-cond-row">
        <span class="dl-stall-hint">⚠ {{ t("线路不通，正在自动换线") }}</span>
      </div>
      <div v-else-if="stall.verdict === 'slow'" class="dl-cond-row">
        <span class="dl-stall-hint">{{ t("线路很慢，可稍等或换线。") }}</span>
      </div>

      <!-- 网络断线失败但**半成品还在**：明确告诉用户点「继续」能接着下（不用重来） -->
      <div v-if="failed() && item.resumable" class="dl-cond-row">
        <span class="dl-stall-hint">⚠ {{ t("已下的部分留着，点「继续」能接着下。") }}</span>
      </div>

      <div v-if="manual()" class="dl-cond-row">
        <span class="dl-stall-hint">
          {{ t("已保留原包：") }}{{ item.source_path }} → {{ t("手动解压到") }} {{ item.target_dir }}
        </span>
      </div>
      <div v-if="item.retired && item.retired.length" class="dl-cond-row">
        <span class="dl-removed-hint">{{ t("旧版已移出：") }}{{ item.retired.join(t("、")) }}</span>
      </div>
    </div>
  </div>
</template>
