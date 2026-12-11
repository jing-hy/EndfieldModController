<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 调试：运行环境（版本 / 系统 / 路径）+ 详细状态探针（一次只查一个）。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";

defineProps({
  info: { type: Object, default: null },
  probeText: { type: String, default: "" },
  probeBusy: { type: Boolean, default: false },
  probes: { type: Array, default: () => [] },
  idleText: { type: String, default: "" },
});
const emit = defineEmits(["probe", "open", "clear-logs"]);
</script>

<template>
  <SettingsSection id="debug" :title="t('调试')">
    <Card :title="t('运行环境')">
      <div v-if="!info" class="hint">{{ t("读取中…（没有桥时拿不到）") }}</div>
      <div v-else class="kv">
        <div class="kv-row"><span class="kv-key">{{ t("版本") }}</span><code>{{ info.version }}（{{ info.edition_label }}）</code></div>
        <div class="kv-row"><span class="kv-key">{{ t("运行方式") }}</span><span>{{ info.frozen ? t("打包 exe") : t("源码运行") }}</span></div>
        <div class="kv-row"><span class="kv-key">{{ t("系统") }}</span><span>{{ info.os }} · {{ info.arch }}</span></div>
        <div class="kv-row"><span class="kv-key">Python / WebView</span><span>{{ info.python }} / {{ info.webview || "—" }}</span></div>
        <div class="kv-row"><span class="kv-key">{{ t("程序目录") }}</span><code>{{ info.exe || t("（源码运行）") }}</code></div>
        <div class="kv-row"><span class="kv-key">{{ t("数据根") }}</span><code>{{ info.data_root }}</code></div>
        <div class="kv-row"><span class="kv-key">{{ t("日志目录") }}</span><code>{{ info.logs }}</code></div>
      </div>
      <div class="actions">
        <Btn size="sm" @click="emit('open', 'logs')">{{ t("打开日志目录") }}</Btn>
        <Btn size="sm" @click="emit('open', 'config')">{{ t("打开数据根") }}</Btn>
        <Btn size="sm" @click="emit('open', 'exe')">{{ t("打开程序目录") }}</Btn>
        <Btn size="sm" @click="emit('clear-logs')">{{ t("立即清理运行日志") }}</Btn>
      </div>
    </Card>

    <Card :title="t('详细状态')">
      <div class="actions">
        <Btn v-for="probe in probes" :key="probe.method" size="sm" :disabled="probeBusy" @click="emit('probe', probe.method)">
          {{ t(probe.label) }}
        </Btn>
      </div>
      <div class="log-box probe-box">{{ probeText || idleText }}</div>
    </Card>
  </SettingsSection>
</template>

<style scoped>
.hint {
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.kv {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  font-size: var(--fs-base);
}
.kv-row {
  display: flex;
  gap: var(--sp-2);
  align-items: baseline;
}
.kv-key {
  width: 128px;
  flex: none;
  color: var(--text-muted);
  font-size: var(--fs-sm);
}
.kv-row code {
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
  color: var(--text);
  word-break: break-all;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  padding-top: var(--sp-2);
}
.probe-box {
  height: 224px;
  margin-top: var(--sp-3);
}
</style>
