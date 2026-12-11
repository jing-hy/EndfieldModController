<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 主体三态里的「加载 / 出错 / 空」共用一块 .ov-empty：
     一句结论（出错时 .ov-fatal）+ 一句下一步（.ov-muted）。 -->
<template>
  <div class="ov-empty">
    <span v-if="tone === 'danger'" class="ov-fatal">{{ title }}</span>
    <span v-else>{{ title }}</span>
    <span v-if="next" class="ov-muted">{{ next }}</span>
  </div>
</template>

<script setup>
defineProps({
  /** 一句话说清现在是什么状态。 */
  title: { type: String, default: "" },
  /** 一句话说下一步做什么（可空）。 */
  next: { type: String, default: "" },
  /** 默认中性；danger = 出错（.ov-fatal）。 */
  tone: { type: String, default: "neutral" },
});
</script>
