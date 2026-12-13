<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 一行路径：标签 + 值（只读时是 .path-value.path-readonly，可编辑时是 .field）+ 可选「选择…」。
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
  /** 置灰时把「选择…」也藏起来（路径锁：整栏收起，不再给挑目录的入口）。 */
  hideBrowseOnDisabled: { type: Boolean, default: false },
  /** 置灰时那一句原因（缺省是"由内置 XXMI 决定"，与旧调用方一致）。 */
  disabledReason: { type: String, default: "内置 XXMI/EFMI 由程序管理。" },
});
const emit = defineEmits(["update", "browse"]);

/** 行提示：禁用时说清"为什么改不了"，否则用调用方给的说明 */
const rowTitle = computed(() => (props.disabled ? t(props.disabledReason) : props.hint));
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
        <Btn v-if="browse && !(disabled && hideBrowseOnDisabled)" size="sm" :disabled="disabled" @click="emit('browse')">{{ t("选择…") }}</Btn>
      </template>
    </div>
  </div>
</template>
