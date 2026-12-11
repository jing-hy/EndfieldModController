<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 首屏加载页：状态没到之前盖住界面（免得把"还没读到"看成"库是空的"）。
// 超过 12 秒出现「先进界面」——干等没有反馈最像卡死，给个在走的秒数 + 出口。
import { t } from "../../lib/i18n.js";

defineProps({
  stuck: { type: Boolean, default: false },
  phase: { type: String, default: "" },
  elapsed: { type: Number, default: 0 },
});
const emit = defineEmits(["enter"]);
</script>
<template>
  <div class="boot-overlay">
    <div class="boot-title">{{ t("终末地 Mod 管理器") }}</div>
    <div class="boot-sub">{{ stuck ? t("读取时间比平时长（可能正在扫描较大的 Mod 库）…") : phase + "…" }}</div>
    <div class="boot-hint">
      {{ stuck
        ? t("列表读完会自动出现，也可以先进入界面。")
        : t("已等待") + " " + elapsed.toFixed(1) + " " + t("秒（首次启动会久一点）") }}
    </div>
    <button v-if="stuck" class="btn btn-primary btn-sm" @click="emit('enter')">{{ t("先进界面") }}</button>
  </div>
</template>
