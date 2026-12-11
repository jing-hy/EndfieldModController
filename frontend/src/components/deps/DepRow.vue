<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 一行组件状态：左边名称/版本/备注，右边行内动作 + 状态徽章。
// 判断（缺没缺、要不要标红、要不要给行内按钮）全在 `domain/deps`，这里只算显示。
//
// ⚠️ 本仓库的 `.vue` 走的是**纯 JS 的 `<script setup>`**（tsconfig 只收 `src/**/*.ts`），
// 所以这里不写任何 TS 语法（类型断言/import type 都会让 SFC 编译直接报错）。
import { computed } from "vue";
import Badge from "../ui/Badge.vue";
import Btn from "../ui/Btn.vue";
import { t } from "../../lib/i18n.js";
import { componentTone, rowAction } from "../../domain/deps";

const props = defineProps({
  // 默认给空对象：界面要能容忍"数据还没到"（挂载用例也按空 props 渲染一遍）。
  component: { type: Object, default: () => ({}) },
  busy: { type: Boolean, default: false },
});
const emit = defineEmits(["update", "variant"]);

const tone = computed(() => componentTone(props.component));
const action = computed(() => rowAction(props.component));
// 状态文字走后端给的中文（t() 会翻成英文）；空串兜底成"未知"，别显示成空白徽章。
const statusText = computed(() => t(String(props.component.status || "未知")));
</script>

<template>
  <div :class="['dep-row', `tone-${tone}`]">
    <div class="dep-row-main">
      <div class="dep-name">{{ component.display || component.key }}</div>
      <div v-if="component.version" class="dep-version">{{ component.version }}</div>
      <!-- 你指定了外部 XXMI 时，更新会打到正在用的那份 —— 目标写在行上，省得"更新完了还是旧版"。 -->
      <div v-if="component.note" class="dep-note" :title="component.note">{{ component.note }}</div>
    </div>
    <div class="dep-row-actions">
      <Btn
        v-if="action === 'variant'"
        size="sm"
        variant="primary"
        :disabled="busy"
        @click="emit('variant', component)"
      >
        {{ component.present ? t("重新安装") : t("下载并启用") }}
      </Btn>
      <Btn
        v-else-if="action === 'update'"
        size="sm"
        variant="primary"
        :disabled="busy"
        @click="emit('update', component)"
      >
        {{ t("更新到") }} {{ component.latest || t("最新") }}
      </Btn>
      <Badge :tone="tone">{{ statusText }}</Badge>
    </div>
  </div>
</template>

<style scoped>
/* 左侧 3px 竖条是"一眼扫状态"的第二通道：不只靠徽章颜色说话（10 套配色都要分得清）。
   用内缩的伪元素而不是 border-left：竖条不顶到行首尾，行与行的竖条之间有呼吸，扫起来更快。 */
.dep-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--sp-4);
  padding: var(--sp-2) var(--sp-3) var(--sp-2) 10px;
  min-height: 44px;
  border-radius: var(--r-md);
  position: relative;
  transition: background 0.12s;
}

.dep-row::before {
  content: "";
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 2px;
  background: var(--border-strong);
}

.dep-row:hover {
  background: var(--surface-2);
}

.dep-row.tone-success::before {
  background: var(--success);
}

.dep-row.tone-danger::before {
  background: var(--danger);
}

.dep-row-main {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.dep-name {
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text);
  line-height: 20px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dep-version,
.dep-note {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 16px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dep-row-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  flex: none;
}
</style>
