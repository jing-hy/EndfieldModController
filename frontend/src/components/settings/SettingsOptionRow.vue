<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一排单选按钮（语言 / 界面底色 / 强调色共用）——设计稿的 .theme-btn-group + .theme-btn。
//
// 三种变体（都在设计稿里）：
//   plain  = 纯文字按钮（语言）
//   base   = 带底色预览块 .theme-preview-swatch（浅色 / 深色）
//   accent = 带强调色圆点 .accent-dot + .dot-<color>（5 套强调色）
// 色块值全部走设计稿的 --swatch-* 令牌，代码里不写任何 hex。
const props = defineProps({
  label: { type: String, default: "" },
  /** [{ value, label }] */
  options: { type: Array, default: () => [] },
  modelValue: { type: String, default: "" },
  /** plain = 纯文字按钮；base = 带底色预览块；accent = 带强调色圆点 */
  variant: { type: String, default: "plain" },
  /** 自动化锚点前缀，例如 language: / theme-base: / theme-accent: */
  mcPrefix: { type: String, default: "" },
});
const emit = defineEmits(["update"]);

/** 选中态（设计稿 .theme-btn.active）；用函数算，避免模板里出现裸标识符。*/
function chipClass(value) {
  return props.modelValue === String(value) ? "active" : "";
}

function mcId(value) {
  return props.mcPrefix ? props.mcPrefix + value : null;
}
</script>

<template>
  <div>
    <div v-if="label" class="text-muted text-xs" style="margin-bottom: var(--sp-2)">{{ label }}</div>
    <div class="theme-btn-group" role="radiogroup" :aria-label="label || mcPrefix">
      <button
        v-for="option in options"
        :key="String(option.value)"
        type="button"
        role="radio"
        :aria-checked="String(modelValue === String(option.value))"
        :aria-pressed="String(modelValue === String(option.value))"
        :data-mc-id="mcId(String(option.value))"
        class="theme-btn"
        :class="chipClass(option.value)"
        @click="emit('update', String(option.value))"
      >
        <template v-if="variant === 'base'">
          <span class="theme-preview-swatch">
            <span v-if="option.value === 'light'" class="swatch-bg-light"></span>
            <span v-else class="swatch-bg-dark"></span>
            <span class="swatch-accent-bar"></span>
          </span>
        </template>
        <template v-else-if="variant === 'accent'">
          <span v-if="option.value === 'blue'" class="accent-dot dot-blue"></span>
          <span v-else-if="option.value === 'amber'" class="accent-dot dot-amber"></span>
          <span v-else-if="option.value === 'cyan'" class="accent-dot dot-cyan"></span>
          <span v-else-if="option.value === 'violet'" class="accent-dot dot-violet"></span>
          <span v-else class="accent-dot dot-emerald"></span>
        </template>
        <span>{{ option.label }}</span>
      </button>
    </div>
  </div>
</template>
