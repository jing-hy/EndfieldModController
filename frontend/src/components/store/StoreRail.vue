<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城的左侧分类栏（设计稿 §6 .catbar）：分类 / 根分类 / 分隔线 / 角色。
// 只吃属性、只发事件；"点同一条＝取消筛选"这类规则在视图模型里。
// 类名照 design-ref/pages/store/preview.html（.catbar / .cat-item / .cat-count / .catbar-sep）。
import { t } from "../../lib/i18n.js";

defineProps({
  total: { type: Number, default: 0 },
  roots: { type: Array, default: () => [] },
  characters: { type: Array, default: () => [] },
  category: { type: Number, default: 0 },
  character: { type: String, default: "" },
});

const emit = defineEmits(["pick-all", "pick-category", "pick-character"]);
</script>

<template>
  <div class="catbar">
    <div class="catbar-head">{{ t("分类") }}</div>

    <button class="cat-item" :class="{ 'active': !category && !character }"
            :aria-current="!category && !character ? 'true' : undefined"
            @click="emit('pick-all')">
      {{ t("全部") }}<span v-if="total" class="cat-count">{{ total }}</span>
    </button>
    <button v-for="root in roots" :key="root.id" class="cat-item"
            :class="{ 'active': category === Number(root.id) }"
            :aria-current="category === Number(root.id) ? 'true' : undefined"
            @click="emit('pick-category', root.id)">
      {{ t(root.name_zh || root.name) }}<span class="cat-count">{{ root.count }}</span>
    </button>

    <template v-if="characters.length">
      <div class="catbar-sep"></div>
      <div class="catbar-section">{{ t("角色") }}</div>
      <button v-for="row in characters" :key="row.id" class="cat-item"
              :class="{ 'active': character === row.name }"
              :aria-current="character === row.name ? 'true' : undefined"
              @click="emit('pick-character', row.name)">
        {{ t(row.name_zh || row.name) }}<span class="cat-count">{{ row.count }}</span>
      </button>
    </template>
  </div>
</template>
