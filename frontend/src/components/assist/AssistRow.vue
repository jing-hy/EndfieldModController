<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 功能性辅助 Mod 的紧凑行：44px 缩略图 + 名字 + 状态 + 开关 + ⋯。
// 与壁纸类的大卡共用同一份数据契约（mod / cover / selected），只是形态更省地方。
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
  <div class="assist-row" @click="emit('toggle')">
    <span class="assist-thumb">
      <img v-if="cover" :src="cover" alt="" />
      <ImageOff v-else :size="16" />
    </span>
    <span class="assist-name" :title="mod.name">{{ mod.name }}</span>
    <span class="assist-actions">
      <span :class="['switch-state', { 'is-on': selected }]">
        {{ selected ? t("已启用") : t("未启用") }}
      </span>
      <Switch :model-value="selected" @update:model-value="emit('toggle')" />
      <button
        class="btn btn-ghost btn-mini"
        :title="t('更多：分类 / 移到服装 Mod / 重命名 / 换预览图 / 移出库 / 彻底删除')"
        @mouseenter="emit('menu', $event)"
        @click="emit('menu', $event)"
        @mouseleave="emit('menu-away')"
      >⋯</button>
    </span>
  </div>
</template>

<style scoped>
.assist-row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-2) var(--sp-2);
  min-height: 52px;
  border-radius: var(--r-md);
  cursor: pointer;
  transition: background 0.12s;
}

.assist-row:hover {
  background: var(--surface-2);
}

.assist-row:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}

.assist-thumb {
  width: 44px;
  height: 44px;
  flex: none;
  border-radius: var(--r-sm);
  background: var(--surface-2);
  border: 1px solid var(--border);
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.assist-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.assist-name {
  flex: 1;
  min-width: 0;
  font-size: var(--fs-md);
  font-weight: 500;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.assist-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex: none;
}

/* 已启用时状态文字用强调色（与壁纸大卡一致）。 */
.switch-state.is-on {
  color: var(--accent);
}
</style>
