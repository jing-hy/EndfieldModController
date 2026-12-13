<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 开关：结构与视觉层的 `.switch` / `.switch-track` / `.switch-knob` 对齐（2026-12-11 换视觉后）。
// 为什么仍是 button 而不是 input+label：无障碍（role=switch）与既有用例都按 button 找它；
// 开合状态由 aria-checked 驱动 CSS，不再用内联样式（内联样式会盖掉主题令牌）。
const props = defineProps({ modelValue: Boolean, disabled: { type: Boolean, default: false } });
const emit = defineEmits(["update:modelValue"]);
</script>
<template>
  <button role="switch" :aria-checked="String(!!modelValue)" :disabled="disabled"
          :class="['switch', { 'is-on': !!modelValue }]"
          @click.stop="!disabled && emit('update:modelValue', !modelValue)">
    <span class="switch-track"></span>
    <span class="switch-knob"></span>
  </button>
</template>
