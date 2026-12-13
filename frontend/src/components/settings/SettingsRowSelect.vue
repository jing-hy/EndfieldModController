<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一行路径：标签 + 下拉（设计稿的 .select-field）。空值也给一条明确选项（否则空白会让人以为是坏了）。
import { t } from "../../lib/i18n.js";

const props = defineProps({
  label: { type: String, default: "" },
  hint: { type: String, default: "" },
  /** [{ value, label }] */
  options: { type: Array, default: () => [] },
  modelValue: { type: [String, Number], default: "" },
  autoOption: { type: Boolean, default: true },
  /** 置灰（路径锁：这一项由程序钉死，不给改）。 */
  disabled: { type: Boolean, default: false },
  /** 置灰时那一句原因。 */
  disabledReason: { type: String, default: "" },
});
const emit = defineEmits(["update"]);

function hasEmpty() {
  return (props.options || []).some((option) => option.value === "");
}

/**
 * 下拉要显示的值。
 *
 * 配置里没存过这个键（首次运行 / 配置缺失）时，值必然匹配不上任何 option ——
 * 浏览器会把它渲染成**空白下拉**，用户分不清"没设置"和"坏了"（这条是老实现
 * 里明写过的坑）。这里做纯展示兜底：认不出来就显示第一项（这些键的第一项就是
 * 后端默认值「自动」），不回写、不落盘，用户不动它就一直等于默认。
 */
function displayValue() {
  const list = props.options || [];
  const current = String(props.modelValue ?? "");
  if (!list.length) return current;
  const known = list.some((option) => String(option.value) === current);
  return known ? current : String(list[0].value);
}
</script>

<template>
  <div class="path-row" :class="disabled ? 'disabled' : ''" :title="disabled ? t(disabledReason) : hint">
    <span class="path-label">{{ label }}</span>
    <div class="path-value-wrap">
      <select class="select-field" style="width: 220px" :value="displayValue()" :disabled="disabled"
              @change="emit('update', $event.target.value)">
        <option v-if="autoOption && !hasEmpty()" value="">{{ t("自动（按当前网络决定）") }}</option>
        <option v-for="option in options" :key="String(option.value)" :value="String(option.value)">{{ option.label }}</option>
      </select>
    </div>
  </div>
</template>
