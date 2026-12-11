<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 诊断与工具：4 个次操作 + 「上次启动的渲染 API」。入口与顺序与改造前完全一致，只是收进一张卡。
//
// DOM 与类名照 design-ref/pages/launch/preview.html ③「诊断与工具」区块；
// 样式在 src/styles/pages/launch.css。
import { t } from "../../lib/i18n.js";

defineProps({
  notice: { type: Object, default: null },   // { tone: 'warn' | 'muted', text } | null
});
const emit = defineEmits(["run", "integrity"]);
</script>

<template>
  <section class="card">
    <div class="card-head">
      <span>{{ t("诊断与工具") }}</span>
    </div>
    <div class="tools-row">
      <button class="btn btn-secondary" @click="emit('run', 'launch_secondary_motion')">{{ t("启动插件界面（乳摇管理器）") }}</button>
      <button class="btn btn-secondary" @click="emit('run', 'open_poser_web_ui')">{{ t("打开摆姿页（Poser）") }}</button>
      <button class="btn btn-secondary" @click="emit('integrity')">{{ t("检查/修复完整性") }}</button>
      <button class="btn btn-secondary" @click="emit('run', 'audit_game_injections')">{{ t("检查游戏目录注入") }}</button>
      <div class="tools-row-spacer"></div>
      <!-- 上次启动的渲染 API：Vulkan / D3D12 用警告色（那正是「服装 Mod 不生效」的主因）；
           其余（DirectX 11 / 读不到）只是中性说明，不给警告底 -->
      <template v-if="notice">
        <span v-if="notice.tone === 'warn'" class="render-api-badge">
          <svg width="12" height="12" fill="none" stroke="currentColor" stroke-width="2"
               viewBox="0 0 24 24"><path d="M12 9v4m0 4h.01M10.3 3.9L1.8 18a2 2 0 001.7 3h17a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z" /></svg>
          <span>{{ t(notice.text) }}</span>
        </span>
        <span v-else class="text-xs" style="color: var(--text-muted)">{{ t(notice.text) }}</span>
      </template>
    </div>
  </section>
</template>
