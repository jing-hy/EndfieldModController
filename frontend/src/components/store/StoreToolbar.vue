<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城的工具栏：搜索 / 排序 / R18 三档 / 索引更新 / 一键更新。
// 只吃属性、只发事件 —— 判断与调用都在视图模型（viewmodels/useStore）。
import { t } from "../../lib/i18n.js";
import Btn from "../ui/Btn.vue";
import TextField from "../ui/TextField.vue";

defineProps({
  query: { type: String, default: "" },
  sort: { type: String, default: "updated" },
  nsfw: { type: String, default: "blur" },
  sorts: { type: Array, default: () => [] },
  nsfwModes: { type: Array, default: () => [] },
  scanning: { type: Boolean, default: false },
  indexLabel: { type: String, default: "" },
  updateCount: { type: Number, default: 0 },
});

const emit = defineEmits([
  "update:query", "search", "sort", "nsfw", "refresh-index", "update-all",
]);
</script>

<template>
  <!-- 一行装完：搜索 + 排序 + R18 + 弹性空白 + 两个索引动作。
       窄窗口（980px）下自动换行，别把按钮压扁。 -->
  <div class="store-toolbar">
    <TextField class="store-search" :model-value="query" :placeholder="t('搜名字或作者')"
               @update:model-value="(v) => emit('update:query', v)" @keyup.enter="emit('search')" />
    <Btn size="sm" @click="emit('search')">{{ t("搜索") }}</Btn>

    <select class="field store-sort" :value="sort" :aria-label="t('排序')"
            @change="emit('sort', $event.target.value)">
      <option v-for="option in sorts" :key="option.key" :value="option.key">{{ t(option.label) }}</option>
    </select>

    <span class="store-toolbar-label">R18</span>
    <!-- ⚠️ 这个容器与它的三个按钮是自动化契约（用例按 .flex.gap-1 > button 定位三档） -->
    <div class="flex gap-1">
      <Btn v-for="mode in nsfwModes" :key="mode.key" size="sm"
           :variant="nsfw === mode.key ? 'primary' : 'secondary'"
           :aria-pressed="nsfw === mode.key ? 'true' : 'false'"
           @click="emit('nsfw', mode.key)">{{ t(mode.label) }}</Btn>
    </div>

    <span class="store-toolbar-gap"></span>

    <Btn size="sm" :disabled="scanning" @click="emit('refresh-index')">{{ indexLabel }}</Btn>
    <Btn size="sm" variant="primary" :disabled="scanning" @click="emit('update-all')">
      {{ t("一键更新") }}{{ updateCount ? t("（") + updateCount + t("）") : "" }}
    </Btn>
  </div>
</template>

<style scoped>
.store-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--sp-2);
}
.store-search {
  width: 190px;
  flex: none;
}
.store-sort {
  width: 118px;
  flex: none;
}
.store-toolbar-label {
  font-size: var(--fs-xs);
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--text-muted);
  padding-left: var(--sp-1);
}
.store-toolbar-gap {
  flex: 1;
  min-width: var(--sp-2);
}
</style>
