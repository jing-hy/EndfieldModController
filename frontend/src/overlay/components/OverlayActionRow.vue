<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 一行 = 一个动作 = 一个档位循环。整行可点；不能切的灰行写明原因、点不动。
     灰行原因用 .ov-value.ov-muted（设计稿的"中性徽章"写法）。 -->
<template>
  <button
    class="ov-row"
    type="button"
    :class="{ disabled: row.disabled }"
    :disabled="row.disabled"
    :aria-busy="row.busy ? 'true' : 'false'"
    @click="$emit('activate', row)"
  >
    <span class="ov-row-main">
      <span class="ov-label">{{ row.label }}</span>
      <span class="ov-sub">
        <span v-if="row.keyLabel" class="ov-key">{{ row.keyLabel }}</span>
        <span v-if="row.originalName" class="ov-sub-name">{{ row.originalName }}</span>
        <span v-if="row.condition" class="ov-cond">{{ row.condition }}</span>
      </span>
    </span>
    <span v-if="row.disabled" class="ov-value ov-muted" :title="row.reason">
      <span>{{ row.reason }}</span>
    </span>
    <span v-else class="ov-value" :title="row.value">
      <span>{{ row.value }}</span>
    </span>
  </button>
</template>

<script setup>
defineProps({
  /** 视图模型算好的一行（label/sub/value/disabled/reason/busy）。 */
  row: { type: Object, required: true },
});
defineEmits(["activate"]);
</script>
