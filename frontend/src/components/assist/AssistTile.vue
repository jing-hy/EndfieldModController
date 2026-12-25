<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 壁纸类辅助 Mod 的大封面卡（120×140 竖版封面 → 设计稿改为通栏 140px 高封面）。
//
// 为什么这一类用大卡：壁纸类"看着像一件作品"，用户挑的是图；功能性 Mod 没有观赏性，
// 用紧凑行更好扫（见 AssistRow.vue）。
//
// 模板照设计稿 `design-ref/pages/deps/preview.html` 的 `.assist-wallpaper-card` 区块：
// 封面区 / 信息区（名字 + 状态）/ 底部行（开关 + ⋯），类名与层级与设计稿一致。
import { ImageOff } from "lucide-vue-next";
import { t } from "../../lib/i18n.js";

defineProps({
  mod: { type: Object, default: () => ({}) },
  cover: { type: String, default: "" },
  selected: { type: Boolean, default: false },
  // 「⋯」菜单是不是开在这张卡上（设计稿的 .assist-meatball--open 打开态）
  open: { type: Boolean, default: false },
});
const emit = defineEmits(["toggle", "menu", "menu-away"]);
</script>

<template>
  <div
    :class="['assist-wallpaper-card', selected ? 'selected' : '']"
    role="button"
    tabindex="0"
    :aria-pressed="selected ? 'true' : 'false'"
    @click="emit('toggle')"
    @keydown.enter="emit('toggle')"
    @keydown.space.prevent="emit('toggle')"
  >
    <div class="assist-wallpaper-cover">
      <img v-if="cover" :src="cover" alt="" loading="lazy" decoding="async" />
      <ImageOff v-else :size="20" />
    </div>
    <div class="assist-wallpaper-info">
      <div class="assist-wallpaper-name" :title="mod.name">{{ mod.name }}</div>
      <div :class="['assist-wallpaper-status', { 'assist-wallpaper-status--on': selected }]">
        {{ selected ? t("已启用") : t("未启用") }}
      </div>
    </div>
    <div class="assist-wallpaper-footer">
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
