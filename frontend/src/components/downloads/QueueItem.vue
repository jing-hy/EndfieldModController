<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 队列里的一项（区块 3 的最小单元）：只吃属性，不发事件 —— 队列级的操作在卡片头上。
//
// 「算不算停滞」是领域层的判断（domain/downloads.evaluateStall），这里只把结论翻成一句话：
// 停滞与不可达必须说出来，否则用户看到的就是"进度条一动不动"。
import { t } from "../../lib/i18n.js";
import Badge from "../ui/Badge.vue";
import ProgressBar from "../ui/ProgressBar.vue";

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
</script>

<template>
  <div class="q-item">
    <div class="q-cover">
      <img v-if="item.cover_data" :src="item.cover_data" alt="" />
      <span v-else class="q-cover-none">{{ t("无图") }}</span>
    </div>

    <div class="q-main">
      <div class="q-title-row">
        <span class="q-title" :title="title()">{{ title() }}</span>
        <Badge :tone="tone">{{ item.status || "等待中" }}</Badge>
        <span v-if="item.author" class="q-author">{{ item.author }}</span>
      </div>

      <div class="q-progress">
        <ProgressBar :value="percent" :text="progressText" />
      </div>

      <div class="q-meta">
        <span v-if="Number(item.speed_bps || 0) > 0">{{ t("速度") }} {{ speedText }}</span>
        <span v-if="item.site_category">{{ item.site_category }}</span>
        <span v-if="item.message" :class="failed() ? 'q-danger' : ''">{{ item.message }}</span>
      </div>

      <!-- 停滞 / 换线路：都在正常跑，但"看得见的解释"比一个不动的进度条有用 -->
      <div v-if="stall.verdict === 'stalled'" class="q-warn">
        <template v-if="stall.seconds > 0">
          ⚠ {{ t("已停滞") }} {{ stall.seconds }} {{ t("秒（线路没在动，可以「暂停」再「继续」换个线路）") }}
        </template>
        <template v-else>⚠ {{ t("已停滞（线路没在动，可以「暂停」再「继续」换个线路）") }}</template>
      </div>
      <div v-else-if="stall.verdict === 'unreachable'" class="q-warn">
        ⚠ {{ t("这条线路打不开，正在自动换线路") }}
      </div>
      <div v-else-if="stall.verdict === 'slow'" class="q-warn">
        {{ t("线路很慢（还在动，耐心等一下或换个线路）") }}
      </div>

      <div v-if="manual()" class="q-warn">
        {{ t("已保留原包：") }}{{ item.source_path }} → {{ t("手动解压到") }} {{ item.target_dir }}
      </div>
      <div v-if="item.retired && item.retired.length" class="q-note">
        {{ t("同来源旧版已移出：") }}{{ item.retired.join(t("、")) }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.q-item {
  display: flex;
  gap: var(--sp-3);
  padding: var(--sp-2) var(--sp-3);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}
.q-cover {
  width: 96px;
  height: 56px;
  flex: none;
  border-radius: var(--r-sm);
  overflow: hidden;
  border: 1px solid var(--border);
  background: var(--surface);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--border) 60%, transparent);
}
.q-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.q-cover-none {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.q-main {
  flex: 1;
  min-width: 0;
}
.q-title-row {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-width: 0;
}
.q-title {
  font-size: var(--fs-base);
  font-weight: 600;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}
.q-author {
  font-size: var(--fs-xs);
  color: var(--text-muted);
  white-space: nowrap;
  flex: none;
}
.q-progress {
  margin-top: 6px;
}
.q-meta {
  margin-top: 4px;
  display: flex;
  flex-wrap: wrap;
  gap: 0 var(--sp-3);
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.q-warn {
  margin-top: 4px;
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--warn);
  word-break: break-all;
}
.q-note {
  margin-top: 4px;
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--text-muted);
  word-break: break-all;
}
.q-danger {
  color: var(--danger);
}
</style>