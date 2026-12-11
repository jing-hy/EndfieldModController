<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一行"标签 + 一排单选按钮"（语言 / 底色 / 强调色共用）。
//
// 色块全部走令牌：预览块自己带上 data-theme / data-theme-accent，
// 由 tokens.css 里的主题选择器把 --surface / --accent 解析成"那一套配色"的值 ——
// 代码里一个 #hex 都不用写（旧实现是把五套强调色硬编码成 hex 的）。
const props = defineProps({
  label: { type: String, default: "" },
  hint: { type: String, default: "" },
  /** [{ value, label }] */
  options: { type: Array, default: () => [] },
  modelValue: { type: String, default: "" },
  /** plain = 纯文字按钮；base = 带底色预览块；accent = 带强调色圆点 */
  variant: { type: String, default: "plain" },
  /** 自动化锚点前缀，例如 language: / theme-base: / theme-accent: */
  mcPrefix: { type: String, default: "" },
  /** base 预览块里那根强调色条用哪套强调色 */
  accent: { type: String, default: "blue" },
  /** accent 圆点用哪套底色 */
  theme: { type: String, default: "dark" },
});
const emit = defineEmits(["update"]);

function mcId(value) {
  return props.mcPrefix ? props.mcPrefix + value : null;
}
</script>

<template>
  <div class="row">
    <span class="row-label">{{ label }}</span>
    <div class="chips" role="radiogroup" :aria-label="label">
      <button
        v-for="option in options"
        :key="String(option.value)"
        type="button"
        role="radio"
        :aria-checked="String(modelValue === String(option.value))"
        :aria-pressed="String(modelValue === String(option.value))"
        :data-mc-id="mcId(String(option.value))"
        class="chip"
        :class="{ on: modelValue === String(option.value) }"
        @click="emit('update', String(option.value))"
      >
        <span v-if="variant === 'base'" class="preview" :data-theme="option.value" :data-theme-accent="accent">
          <span class="preview-bar"></span>
        </span>
        <span v-else-if="variant === 'accent'" class="dot" :data-theme="theme" :data-theme-accent="option.value"></span>
        <span>{{ option.label }}</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
.row {
  display: flex;
  align-items: flex-start;
  gap: var(--sp-3);
  padding: var(--sp-1) 0;
}
.row-label {
  width: 176px;
  flex: none;
  font-size: var(--fs-base);
  color: var(--text);
  padding-top: 5px;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  min-width: 0;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: var(--sp-2);
  padding: 4px 10px;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text);
  font-size: var(--fs-base);
  line-height: 20px;
  cursor: pointer;
  transition: background 0.12s, border-color 0.12s, color 0.12s, box-shadow 0.12s;
  white-space: nowrap;
}
.chip:hover {
  background: var(--surface-2);
  border-color: var(--border-strong);
}
.chip.on {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
  font-weight: 600;
}
.chip:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}
/* 底色预览块：自带 data-theme ⇒ 里面的 --surface / --accent 是那一套配色的值 */
.preview {
  display: flex;
  align-items: flex-end;
  width: 22px;
  height: 22px;
  flex: none;
  border-radius: var(--r-sm);
  overflow: hidden;
  background: var(--surface);
  border: 1px solid var(--border);
}
.preview-bar {
  display: block;
  width: 100%;
  height: 7px;
  background: var(--accent);
}
/* 强调色圆点：自带 data-theme-accent ⇒ --accent 是那一套的值 */
.dot {
  width: 14px;
  height: 14px;
  flex: none;
  border-radius: 999px;
  background: var(--accent);
  border: 1px solid var(--border-strong);
}
</style>
