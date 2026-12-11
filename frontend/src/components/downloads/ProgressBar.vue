<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 进度条（下载页专用）：结构照设计稿 .dl-progress-bar →
//   左「已收 / 总量」、右「百分比」，下面一根轨道
//
// 为什么放在 downloads/ 而不是 ui/：只有本页在用，且结构是设计稿为本页定的
// （导轨高度 6px、填充色随状态走）；放这里它跟着页面样式一起演进。
// 判断都在领域层（domain/downloads），这里只把数字摆上去。
const props = defineProps({
  /** 0..100（调用方已经夹好）。 */
  value: { type: Number, default: 0 },
  /** 左侧文案（已收 / 总量）。 */
  label: { type: String, default: "" },
  /** 填充色变体："" 正常强调色 / warn 警告 / danger 失败。 */
  tone: { type: String, default: "" },
});

function width() {
  const n = Number(props.value);
  return Math.min(100, Math.max(0, Number.isFinite(n) ? n : 0)) + "%";
}

/** 填充色变体（写成函数调用：模板表达式里不留裸标识符）。 */
function toneClass() {
  return props.tone;
}

function percentText() {
  const n = Number(props.value);
  return Math.round(Math.min(100, Math.max(0, Number.isFinite(n) ? n : 0))) + "%";
}
</script>

<template>
  <div class="dl-progress-bar">
    <div class="dl-progress-label">
      <span>{{ label }}</span>
      <span>{{ percentText() }}</span>
    </div>
    <div class="dl-progress-track">
      <div class="dl-progress-fill" :class="toneClass()" :style="{ width: width() }"></div>
    </div>
  </div>
</template>
