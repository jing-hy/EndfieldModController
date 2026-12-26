<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 首屏加载页：状态没到之前盖住界面（免得把"还没读到"看成"库是空的"）。
// 跟随当前主题底色与强调色；超过 12 秒出现「先进界面」；后台启动失败时直接展示原因与重试入口。
import { t } from "../../lib/i18n.js";

defineProps({
  stuck: { type: Boolean, default: false },
  phase: { type: String, default: "" },
  elapsed: { type: Number, default: 0 },
  error: { type: String, default: "" },
});
const emit = defineEmits(["enter", "retry", "openLogs"]);
</script>
<template>
  <div class="boot-overlay" role="status" aria-live="polite">
    <div class="boot-glow" aria-hidden="true"></div>
    <div class="boot-card">
      <div class="boot-emblem" :class="{ 'is-error': !!error }" aria-hidden="true">
        <div class="boot-ring"></div>
        <svg viewBox="0 0 24 24" class="boot-icon" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 2L4 6.5v11L12 22l8-4.5v-11L12 2z" />
          <path d="M12 22V12" />
          <path d="M20 6.5L12 12 4 6.5" />
        </svg>
      </div>

      <div class="boot-title">{{ t("终末地 Mod 管理器") }}</div>
      <div class="boot-sub">
        {{ error
          ? t("后台服务启动失败")
          : (stuck ? t("读取时间比平时长（可能正在扫描较大的 Mod 库）…") : (phase || t("正在启动界面")) + "…") }}
      </div>

      <div v-if="!error" class="boot-progress" aria-hidden="true">
        <div class="boot-progress-bar"></div>
      </div>

      <div v-if="error" class="boot-error-box">{{ error }}</div>

      <div class="boot-hint">
        <template v-if="error">
          {{ t("请尝试重新启动或查看运行日志定位原因。") }}
        </template>
        <template v-else-if="stuck">
          {{ t("列表读完会自动出现，也可以先进入界面。") }}
        </template>
        <template v-else>
          {{ t("已等待") }} {{ elapsed.toFixed(1) }} {{ t("秒") }}
        </template>
      </div>

      <div v-if="error || stuck" class="boot-actions">
        <button v-if="error" class="btn btn-primary btn-sm" @click="emit('retry')">{{ t("重试") }}</button>
        <button v-if="error" class="btn btn-sm" @click="emit('openLogs')">{{ t("打开日志目录") }}</button>
        <button v-if="!error && stuck" class="btn btn-primary btn-sm" @click="emit('enter')">{{ t("先进界面") }}</button>
      </div>
    </div>
  </div>
</template>
