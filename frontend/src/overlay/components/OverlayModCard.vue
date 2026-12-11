<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 一张 Mod 卡：点整张进二级。卡上不给开关 —— 面板只做"点一档"，避免两点误触。 -->
<template>
  <button class="ov-card" type="button" @click="$emit('open')">
    <span class="ov-card-name">{{ card.name }}</span>
    <span class="ov-card-meta">{{ card.meta }}</span>
    <span class="ov-card-preview">{{ card.previewText }}</span>
  </button>
</template>

<script setup>
defineProps({
  /** { name, meta, previewText }（字符串都在视图模型里拼好）。 */
  card: { type: Object, required: true },
});
defineEmits(["open"]);
</script>
