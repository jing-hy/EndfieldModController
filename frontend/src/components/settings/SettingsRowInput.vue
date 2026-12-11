<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一行路径：标签 + 值（只读时是 .path-value.path-readonly，可编辑时是 .field）+ 可选「浏览」。
// 结构照设计稿 preview.html 的 .path-row；change 才发事件：输入过程中不打扰用户。
import { computed } from "vue";
import Btn from "../ui/Btn.vue";
import { t } from "../../lib/i18n.js";

const props = defineProps({
  label: { type: String, default: "" },
  hint: { type: String, default: "" },
  placeholder: { type: String, default: "" },
  modelValue: { type: String, default: "" },
  readonly: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  browse: { type: Boolean, default: false },
});
const emit = defineEmits(["update", "browse"]);

/** 行提示：禁用时说清"为什么改不了"，否则用调用方给的说明 */
const rowTitle = computed(() => (props.disabled ? t("使用内置 XXMI/EFMI 时由程序自动管理") : props.hint));
</script>

<template>
  <div class="path-row" :class="disabled ? 'disabled' : ''" :title="rowTitle">
    <span class="path-label">{{ label }}</span>
    <div class="path-value-wrap">
      <span v-if="readonly" class="path-value path-readonly">{{ modelValue || placeholder }}</span>
      <template v-else>
        <input
          class="field"
          style="flex: 1; min-width: 0"
          :value="modelValue"
          :placeholder="placeholder"
          :disabled="disabled"
          @change="emit('update', $event.target.value)"
        />
        <Btn v-if="browse" size="sm" :disabled="disabled" @click="emit('browse')">{{ t("浏览") }}</Btn>
      </template>
    </div>
  </div>
</template>
