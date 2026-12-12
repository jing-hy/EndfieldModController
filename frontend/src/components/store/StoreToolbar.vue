<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城的工具栏（设计稿 §4）：搜索 / 排序 / R18 三档 / 弹性空白 / 索引更新 / 一键更新。
// 只吃属性、只发事件 —— 判断与调用都在视图模型（viewmodels/useStore）。
// 类名与顺序照 design-ref/pages/store/preview.html 的 .toolbar，别自己发明。
import { t } from "../../lib/i18n.js";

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
  <!-- 一行装完：搜索 + 排序 + R18 + 弹性空白 + 两个索引动作（窄窗口下自动换行） -->
  <div class="toolbar">
    <div class="search-box">
      <input class="search-input" type="text" :placeholder="t('搜名字或作者')" :value="query"
             @input="emit('update:query', $event.target.value)" @keyup.enter="emit('search')" />
      <button class="search-btn" @click="emit('search')">{{ t("搜索") }}</button>
    </div>

    <select class="sort-select" :value="sort" :aria-label="t('排序')"
            @change="emit('sort', $event.target.value)">
      <option v-for="option in sorts" :key="option.key" :value="option.key">{{ t(option.label) }}</option>
    </select>

    <!-- ⚠️ 这个容器与它的三个按钮是自动化契约（用例按 .flex.gap-1 > button 定位三档），
         选中档带 btn-primary（SPEC 契约）。 -->
    <div class="seg-group flex gap-1">
      <button v-for="mode in nsfwModes" :key="mode.key" class="btn btn-sm"
              :class="nsfw === mode.key ? 'btn-primary' : 'btn-secondary'"
              :aria-pressed="nsfw === mode.key ? 'true' : 'false'"
              @click="emit('nsfw', mode.key)">{{ t(mode.label) }}</button>
    </div>

    <div class="toolbar-flex"></div>

    <button class="btn btn-secondary btn-sm" data-mc-id="store:refresh-index" :disabled="scanning" @click="emit('refresh-index')">
      {{ indexLabel }}
    </button>
    <button class="btn btn-primary btn-sm" data-mc-id="store:update-all" :disabled="scanning" @click="emit('update-all')">
      {{ t("一键更新") }}{{ updateCount ? t("（") + updateCount + t("）") : "" }}
    </button>
  </div>
</template>
