<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 标题栏：整块面板的拖动热区之一（拖动由根节点接管，这里不绑 mousedown，
     否则一次按下会发两次 panel_drag）。类名照设计稿：.ov-state.ok/.idle/.busy。 -->
<template>
  <header class="ov-head">
    <div class="ov-title">
      {{ t("统一面板") }}
      <span v-if="count > 0" class="ov-count">{{ count }} {{ t("项可切换") }}</span>
    </div>
    <div class="ov-state" :class="tone">
      <span class="ov-dot"></span>{{ stateText }}
    </div>
    <button class="ov-icon" type="button" :title="t('收起')" @click="$emit('close')">
      {{ t("收起") }}
    </button>
  </header>
</template>

<script setup>
import { t } from "../i18n.js";

defineProps({
  /** 全面板可切换的动作条数（0 = 不显示角标）。 */
  count: { type: Number, default: 0 },
  /** 状态点色调：ok / busy / idle（判断在 domain/overlay.ts）。 */
  tone: { type: String, default: "idle" },
  /** 状态文字（已由视图模型翻译好）。 */
  stateText: { type: String, default: "" },
});
defineEmits(["close"]);
</script>
