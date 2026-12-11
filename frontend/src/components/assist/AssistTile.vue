<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 壁纸类辅助 Mod 的大封面卡（120×140 竖版封面）。
//
// 为什么这一类用大卡：壁纸类"看着像一件作品"，用户挑的是图；功能性 Mod 没有观赏性，
// 用紧凑行更好扫（见 AssistRow.vue）。形态与「服装 Mod」页的卡片保持同一套组件类
// （`.mod-card` / `.mod-cover` / `.mod-info` …），不另造一套视觉。
import { ImageOff } from "lucide-vue-next";
import Switch from "../ui/Switch.vue";
import { t } from "../../lib/i18n.js";

defineProps({
  mod: { type: Object, default: () => ({}) },
  cover: { type: String, default: "" },
  selected: { type: Boolean, default: false },
});
const emit = defineEmits(["toggle", "menu", "menu-away"]);
</script>

<template>
  <div
    :class="['mod-card', { selected }]"
    :aria-pressed="selected ? 'true' : 'false'"
    @click="emit('toggle')"
  >
    <div class="mod-cover">
      <img v-if="cover" :src="cover" alt="" />
      <ImageOff v-else :size="20" />
    </div>
    <div class="mod-info">
      <div class="mod-name" :title="mod.name">{{ mod.name }}</div>
      <div class="mod-status-row">
        <span :class="['tile-state', { 'is-on': selected }]">
          {{ selected ? t("已启用") : t("未启用") }}
        </span>
      </div>
      <div class="mod-footer">
        <Switch :model-value="selected" @update:model-value="emit('toggle')" />
        <button
          class="btn btn-ghost btn-mini"
          :title="t('更多：分类 / 移到服装 Mod / 重命名 / 换预览图 / 移出库 / 彻底删除')"
          @mouseenter="emit('menu', $event)"
          @click="emit('menu', $event)"
          @mouseleave="emit('menu-away')"
        >⋯</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* 封面：竖版，裁切铺满；占位时色块 + 图标（与 ModCard 同一视觉语言）。 */
.mod-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.tile-state {
  font-size: var(--fs-sm);
  color: var(--text-muted);
}

.tile-state.is-on {
  color: var(--accent);
}
</style>
