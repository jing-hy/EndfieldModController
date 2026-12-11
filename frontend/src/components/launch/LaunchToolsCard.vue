<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 诊断与工具：4 个次操作 + 「上次启动的渲染 API」。入口与顺序与改造前完全一致，只是收进一张卡。
import { t } from "../../lib/i18n.js";
import { Wrench, PersonStanding, ShieldCheck, ScanSearch } from "lucide-vue-next";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";

defineProps({
  notice: { type: Object, default: null },   // { tone: 'warn' | 'muted', text } | null
});
const emit = defineEmits(["run", "integrity"]);
</script>

<template>
  <Card :title="t('诊断与工具')">
    <div class="launch-tools">
      <Btn @click="emit('run', 'launch_secondary_motion')">
        <Wrench :size="14" />{{ t("启动插件界面（乳摇管理器）") }}
      </Btn>
      <Btn @click="emit('run', 'open_poser_web_ui')">
        <PersonStanding :size="14" />{{ t("打开摆姿页（Poser）") }}
      </Btn>
      <Btn @click="emit('integrity')">
        <ShieldCheck :size="14" />{{ t("检查/修复完整性") }}
      </Btn>
      <Btn @click="emit('run', 'audit_game_injections')">
        <ScanSearch :size="14" />{{ t("检查游戏目录注入") }}
      </Btn>
      <!-- 上次启动的渲染 API：Vulkan / D3D12 时用警告色（那正是「服装 Mod 不生效」的主因） -->
      <span v-if="notice" class="launch-render-notice" :class="`is-${notice.tone}`">
        <span class="launch-render-dot"></span>{{ t(notice.text) }}
      </span>
    </div>
  </Card>
</template>

<style scoped>
.launch-tools {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--sp-2);
}

.launch-render-notice {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.5;
}

/* Vulkan / D3D12：给它一块警告底的标签，而不是一行灰字（那是最常见的"Mod 没效果"原因） */
.launch-render-notice.is-warn {
  color: var(--warn);
  font-weight: 600;
  padding: 2px 8px;
  border-radius: var(--r-sm);
  background: color-mix(in srgb, var(--warn) 12%, transparent);
  border: 1px solid color-mix(in srgb, var(--warn) 35%, transparent);
}

.launch-render-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: currentColor;
  flex: none;
}
</style>
