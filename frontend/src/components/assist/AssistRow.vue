<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 功能性辅助 Mod 的紧凑行：44px 缩略图 + 名字/状态 + 开关 + ⋯。
// 与壁纸类的大卡共用同一份数据契约（mod / cover / selected），只是形态更省地方。
//
// 模板照设计稿 `design-ref/pages/deps/preview.html` 的 `.assist-row` 区块。
import { ImageOff } from "lucide-vue-next";
import { t } from "../../lib/i18n.js";

defineProps({
  mod: { type: Object, default: () => ({}) },
  cover: { type: String, default: "" },
  selected: { type: Boolean, default: false },
  // 「⋯」菜单是不是开在这一行上（设计稿的 .assist-meatball--open 打开态）
  open: { type: Boolean, default: false },
});
const emit = defineEmits(["toggle", "menu", "menu-away"]);
</script>

<template>
  <div class="assist-row" @click="emit('toggle')">
    <div class="assist-row-thumb">
      <img v-if="cover" :src="cover" alt="" loading="lazy" decoding="async" />
      <ImageOff v-else :size="16" />
    </div>
    <div class="assist-row-info">
      <div class="assist-row-name" :title="mod.name">{{ mod.name }}</div>
      <div :class="['assist-row-status', { 'assist-row-status--on': selected }]">
        {{ selected ? t("已启用") : t("未启用") }}
      </div>
    </div>
    <div class="assist-row-right">
      <button
        type="button"
        :class="['switch', { 'is-on': selected }]"
        role="switch"
        :aria-checked="selected ? 'true' : 'false'"
        @click.stop="emit('toggle')"
      >
        <span class="switch-track"></span>
        <span class="switch-knob"></span>
      </button>
      <button
        type="button"
        :class="['assist-meatball', { 'assist-meatball--open': open }]"
        :title="t('更多（分类 / 重命名 / 预览图 / 移出库）')"
        :aria-label="t('更多操作')"
        @mouseenter="emit('menu', $event)"
        @click.stop="emit('menu', $event)"
        @mouseleave="emit('menu-away')"
      >⋯</button>
    </div>
  </div>
</template>
