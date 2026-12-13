<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 一行组件状态：左边名称/版本/备注，右边行内动作 + 状态徽章。
// 判断（缺没缺、要不要标红、要不要给行内按钮）全在 `domain/deps`，这里只算显示。
//
// 模板照设计稿 `design-ref/pages/deps/preview.html` 的 `.dep-row` 区块：
// 左侧 3px 色条由修饰类（dep-row--success / --missing / --optional…）决定，不写内联色。
//
// ⚠️ 本仓库的 `.vue` 走的是**纯 JS 的 `<script setup>`**（tsconfig 只收 `src/**/*.ts`），
// 所以这里不写任何 TS 语法（类型断言/import type 都会让 SFC 编译直接报错）。
import { computed } from "vue";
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
// 语气 → 修饰类（设计稿 SPEC 状态矩阵 1:1）：success / danger / muted 三档各对应色条与徽章。
const isReady = computed(() => tone.value === "success");
const isDanger = computed(() => tone.value === "danger");
const isOptional = computed(() => tone.value === "muted");
// 状态文字走后端给的中文（t() 会翻成英文）；空串兜底成"未知"，别显示成空白徽章。
const statusText = computed(() => t(String(props.component.status || "未知")));
</script>

<template>
  <div
    :class="[
      'dep-row',
      {
        'dep-row--success': isReady,
        'dep-row--missing': isDanger,
        'dep-row--danger': isDanger,
        'dep-row--optional': isOptional,
        'dep-row--muted': isOptional,
      },
    ]"
  >
    <div class="dep-row-info">
      <!-- ⚠️ 名称与备注都是**后端写的中文**（如「乳摇插件 (SecondaryMotion)」「XXMI Libs（库）」），
           不包 t() 的话英文界面下这一列永远是中文（2026-12-13 反馈）。 -->
      <span class="dep-row-name">{{ t(component.display || component.key) }}</span>
      <span v-if="component.version" class="dep-row-version">{{ component.version }}</span>
      <!-- 你指定了外部 XXMI 时，更新会打到正在用的那份 —— 目标写在行上，省得"更新完了还是旧版"。 -->
      <span v-if="component.note" class="dep-row-note" :title="t(component.note)">{{ t(component.note) }}</span>
    </div>
    <div class="dep-row-right">
      <!-- 有新版：在行内如实标一下（更新按钮会顺手带上版本号） -->
      <span v-if="component.updateAvailable" class="badge badge-accent">{{ t("有更新") }}</span>
      <button
        v-if="action === 'variant'"
        type="button"
        class="btn btn-primary btn-sm"
        :disabled="busy"
        @click="emit('variant', component)"
      >
        {{ component.present ? t("重新安装") : t("下载并启用") }}
      </button>
      <button
        v-else-if="action === 'update'"
        type="button"
        class="btn btn-primary btn-sm"
        :disabled="busy"
        @click="emit('update', component)"
      >
        {{ t("更新到") }} {{ component.latest || t("最新") }}
      </button>
      <span :class="['badge', isReady ? 'badge-success' : isDanger ? 'badge-danger' : 'badge-warn']">
        {{ statusText }}
      </span>
    </div>
  </div>
</template>
