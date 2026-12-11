<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 一级：所有 Mod 的卡片列表（用户 2026-11-29 删掉了角色横条，全部 Mod 一起呈现）。
     卡片直接挂在 .ov-body 里（设计稿没有列表容器类），所以这里是无根节点的片段。 -->
<template>
  <OverlayModCard
    v-for="card in cards"
    :key="card.key"
    :card="card"
    @open="$emit('open', card)"
  />
</template>

<script setup>
import OverlayModCard from "./OverlayModCard.vue";

defineProps({
  /** 视图模型算好的卡片（名字 / 元信息 / 预览都已成形）。 */
  cards: { type: Array, default: () => [] },
});
defineEmits(["open"]);
</script>
