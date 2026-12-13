<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 开关行：**整行可点**（只有右侧 40×22 能点到，用户容易点空）+ 右侧「已开启 / 已关闭」。
// 只吃属性、只发事件：不读配置、不写配置（写值走视图模型的唯一保存管线）。
// 结构与类名照设计稿 preview.html 的 .switch-row（双行版加 .has-sub）；样式在 settings.css。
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
  <div class="switch-row"
       :class="{ 'has-sub': !!hint, disabled }"
       :title="disabled ? t('这一项现在不能改。') : hint"
       :aria-disabled="disabled ? 'true' : undefined"
       :tabindex="disabled ? -1 : 0"
       @click="toggle">
    <div class="switch-row-left">
      <div class="switch-row-label">{{ label }}</div>
      <div v-if="hint" class="switch-row-sub">{{ hint }}</div>
    </div>
    <div class="switch-row-right">
      <span class="switch-state">{{ modelValue ? t("已开启") : t("已关闭") }}</span>
      <Switch :model-value="modelValue" :disabled="disabled" @update:model-value="(value) => emit('update', value)" />
    </div>
  </div>
</template>
