<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 日志：一个动作 —— 导出诊断包（含运行日志 / 配置 / 注入快照）交给反馈方。
//
// 2026-12-12（#64）：从「维护」里提出来单列一区 —— 它是出问题时最常点的功能，
// 埋在维护区一堆按钮里反而找不到。大按钮与「还原游戏本体」同一层级（主操作）。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";

const emit = defineEmits(["act"]);
</script>

<template>
  <SettingsSection id="log" :title="t('日志')">
    <Card :title="t('导出诊断包')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <Btn id="export-log-btn" variant="primary"
             style="width: 100%; justify-content: center; height: 38px; font-size: var(--fs-md); font-weight: 600"
             @click="emit('act', 'export-diagnostics')">{{ t("导出诊断包") }}</Btn>
        <div class="text-muted text-xs" style="line-height: 1.6">
          {{ t("打包运行日志、配置与注入快照；反馈问题时附上它。") }}
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
