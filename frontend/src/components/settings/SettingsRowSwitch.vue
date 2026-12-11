<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 开关行：**整行可点**（只有右侧 40×22 能点到，用户容易点空）+ 右侧「已开启 / 已关闭」。
// 只吃属性、只发事件：不读配置、不写配置（写值走视图模型的唯一保存管线）。
import { t } from "../../lib/i18n.js";
import Switch from "../ui/Switch.vue";

const props = defineProps({
  label: { type: String, default: "" },
  hint: { type: String, default: "" },
  modelValue: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
});
const emit = defineEmits(["update"]);

function toggle() {
  if (props.disabled) return;
  emit("update", !props.modelValue);
}
</script>

<template>
  <div class="switch-row" :class="{ 'has-sub': !!hint }" :title="hint" @click="toggle">
    <span class="switch-row-left">
      <span class="switch-row-label">{{ label }}</span>
      <span v-if="hint" class="switch-row-sub">{{ hint }}</span>
    </span>
    <span class="switch-row-right">
      <span class="switch-state">{{ modelValue ? t("已开启") : t("已关闭") }}</span>
      <Switch :model-value="modelValue" @update:model-value="(value) => emit('update', value)" />
    </span>
  </div>
</template>

<style scoped>
.switch-row {
  align-items: flex-start;
  padding: var(--sp-3) var(--sp-2);
  gap: var(--sp-4);
}
.switch-row-right {
  padding-top: 2px;
}
</style>
