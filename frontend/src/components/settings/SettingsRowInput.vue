<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一行"标签 + 输入框（+ 可选浏览按钮）"。change 才发事件：输入过程中不打扰用户。
import Btn from "../ui/Btn.vue";
import { t } from "../../lib/i18n.js";

defineProps({
  label: { type: String, default: "" },
  hint: { type: String, default: "" },
  placeholder: { type: String, default: "" },
  modelValue: { type: String, default: "" },
  readonly: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  browse: { type: Boolean, default: false },
});
const emit = defineEmits(["update", "browse"]);
</script>

<template>
  <div class="row" :class="{ 'is-disabled': disabled }" :title="disabled ? t('使用内置 XXMI/EFMI 时由程序自动管理') : hint">
    <span class="row-label">{{ label }}</span>
    <input
      class="field row-input"
      :value="modelValue"
      :placeholder="placeholder"
      :readonly="readonly"
      :disabled="disabled"
      @change="emit('update', $event.target.value)"
    />
    <Btn v-if="browse" size="sm" :disabled="disabled || readonly" @click="emit('browse')">{{ t("浏览") }}</Btn>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-1) 0;
}
.row.is-disabled {
  opacity: 0.5;
}
.row-label {
  width: 176px;
  flex: none;
  font-size: var(--fs-base);
  color: var(--text);
}
.row-input {
  flex: 1;
  min-width: 0;
}
</style>