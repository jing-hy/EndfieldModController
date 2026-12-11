<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 注入开关卡的**表达层**：一行 = 名称 + 长说明 + 状态文字 + 开关。
// 行内没有任何判断（锁不锁、开没开、是不是总闸都由 domain/launch.ts 算好后传进来）。
//
// DOM 与类名照 design-ref/pages/launch/preview.html ②「注入开关」区块；
// 样式在 src/styles/pages/launch.css。
//
// ⚠️ 开关仍是 role="switch" 的 input（用例按 role=switch 找元素、读 aria-checked / disabled）。
//    点击一律 preventDefault：开合只认后端回传的 config，不让浏览器先把 DOM 翻过去
//    （否则后端回滚时视觉会停在用户点的那一下）。
import { t } from "../../lib/i18n.js";
import { AlertTriangle } from "lucide-vue-next";

defineProps({
  rows: { type: Array, default: () => [] },   // [{ key, label, desc, on, locked, emphasis, pending }]
});
const emit = defineEmits(["toggle"]);
</script>

<template>
  <section class="card">
    <div class="card-head">
      <span>{{ t("注入开关") }}</span>
    </div>
    <div class="card-body"
         style="padding: var(--sp-3) var(--sp-4); display: flex; flex-direction: column; gap: 2px;">
      <template v-for="(row, index) in rows" :key="row.key">
        <!-- 开关行之间的分隔线（设计稿的行间 1px 分隔） -->
        <div v-if="index > 0" class="switch-divider"></div>
        <div class="switch-row has-sub"
             :class="{
               'switch-row--gate': row.emphasis,
               'switch-row--locked': row.locked,
               'switch-row--pending': row.pending,
             }"
             :data-switch-key="row.key"
             @click="emit('toggle', row)">
          <span class="switch-row-left">
            <span class="switch-row-label">
              <AlertTriangle v-if="row.emphasis" :size="14" style="color: var(--warn)" />
              <span>{{ row.label }}</span>
              <span v-if="row.locked" class="switch-state">{{ t("（不可用）") }}</span>
            </span>
            <span class="switch-row-sub">{{ row.desc }}</span>
          </span>
          <span class="switch-row-right">
            <span class="switch-state">{{ row.on ? t("已开启") : t("已关闭") }}</span>
            <label class="toggle" @click.prevent.stop="emit('toggle', row)">
              <input type="checkbox"
                     role="switch"
                     :checked="!!row.on"
                     :aria-checked="row.on ? 'true' : 'false'"
                     :disabled="row.locked || row.pending"
                     :aria-busy="row.pending ? 'true' : 'false'"
                     @click.prevent />
              <span class="toggle-track"></span>
              <span class="toggle-knob"></span>
            </label>
          </span>
        </div>
      </template>
    </div>
  </section>
</template>
