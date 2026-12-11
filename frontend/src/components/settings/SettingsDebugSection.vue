<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 调试：运行环境（版本 / 系统 / 路径）+ 详细状态探针（一次只查一个）。
// 结构照设计稿 preview.html 的 §7：环境用 .env-grid（键弱化 + 值等宽），
// 探针是 .probe-group 按钮组 + .log-box.probe-log 日志框（空态是 .probe-hint 斜体引导语）。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";

const props = defineProps({
  info: { type: Object, default: null },
  probeText: { type: String, default: "" },
  probeBusy: { type: Boolean, default: false },
  probes: { type: Array, default: () => [] },
  idleText: { type: String, default: "" },
});
const emit = defineEmits(["probe", "open", "clear-logs"]);

/** 探针是不是正在跑（决定日志框要不要挂「进行中」的那条强调色进度条）*/
function probeRunning() {
  return !!props.probeBusy;
}
</script>

<template>
  <SettingsSection id="debug" :title="t('调试')">
    <!-- 运行环境 -->
    <Card :title="t('运行环境')">
      <template #badge>
        <div style="display: flex; align-items: center; gap: var(--sp-2)">
          <Btn size="sm" @click="emit('open', 'logs')">{{ t("打开日志目录") }}</Btn>
          <Btn size="sm" @click="emit('open', 'config')">{{ t("打开数据根") }}</Btn>
          <Btn size="sm" @click="emit('open', 'exe')">{{ t("打开程序目录") }}</Btn>
          <Btn size="sm" @click="emit('clear-logs')">{{ t("立即清理运行日志") }}</Btn>
        </div>
      </template>
      <div v-if="!info" class="text-muted text-xs">{{ t("读取中…（没有桥时拿不到）") }}</div>
      <div v-else class="env-grid">
        <div class="env-row">
          <span class="env-key">{{ t("版本") }}</span>
          <span class="env-val">{{ info.version }}（{{ info.edition_label }}）</span>
        </div>
        <div class="env-row">
          <span class="env-key">{{ t("运行方式") }}</span>
          <span class="env-val">{{ info.frozen ? t("打包 exe") : t("源码运行") }}</span>
        </div>
        <div class="env-row">
          <span class="env-key">{{ t("系统") }}</span>
          <span class="env-val">{{ info.os }} · {{ info.arch }}</span>
        </div>
        <div class="env-row">
          <span class="env-key">Python / WebView</span>
          <span class="env-val">{{ info.python }} / {{ info.webview || "—" }}</span>
        </div>
        <div class="env-row">
          <span class="env-key">{{ t("程序目录") }}</span>
          <span class="env-val">{{ info.exe || t("（源码运行）") }}</span>
        </div>
        <div class="env-row">
          <span class="env-key">{{ t("数据根") }}</span>
          <span class="env-val">{{ info.data_root }}</span>
        </div>
        <div class="env-row">
          <span class="env-key">{{ t("日志目录") }}</span>
          <span class="env-val">{{ info.logs }}</span>
        </div>
      </div>
    </Card>

    <!-- 详细状态 -->
    <Card :title="t('详细状态')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <div class="probe-group">
          <Btn v-for="probe in probes" :key="probe.method" size="sm"
               :disabled="probeBusy" @click="emit('probe', probe.method)">
            {{ t(probe.label) }}
          </Btn>
        </div>
        <!-- 进行中：设计稿的「进行中」视觉是 .toast-progress（左侧强调色进度条），
             落在正在查询的这块日志框上（同一语义、同一视觉，不额外造类）。 -->
        <div class="probe-log" :class="probeRunning() ? 'toast-progress' : ''">
          <span v-if="!probeText" class="probe-hint">{{ idleText }}</span>
          <template v-else>{{ probeText }}</template>
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
