<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Web 服务：本机 UI 自动化 API（开关 + 端口 + 运行状态）。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import SettingsSection from "./SettingsSection.vue";
import SettingsRowSwitch from "./SettingsRowSwitch.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  running: { type: Boolean, default: false },
  url: { type: String, default: "" },
  tokenFile: { type: String, default: "" },
});
const emit = defineEmits(["toggle", "port"]);
</script>

<template>
  <SettingsSection id="webserver" :title="t('Web 服务')">
    <Card :title="t('本机 Web 服务（UI 自动化 API）')">
      <SettingsRowSwitch
        :label="t('启用本机 Web 服务')"
        :hint="t('默认关闭。开启后只绑 127.0.0.1，脚本 / AI 可以通过它切换页面、点开关、滚列表（接口说明见 docs/ui-automation.md）。')"
        :model-value="!!values.ui_api_enabled"
        @update="emit('toggle')"
      />
      <div class="row">
        <span class="row-label">{{ t("端口") }}</span>
        <input
          class="field row-input"
          type="number"
          min="0"
          max="65535"
          :value="values.ui_api_port ?? 0"
          @change="emit('port', $event.target.value)"
        />
        <span class="hint">{{ t("0 = 每次启动随机") }}</span>
      </div>
      <div class="status">
        <div>
          {{ t("状态：") }}<b :class="running ? 'ok' : 'idle'">{{ running ? t("运行中") : t("未运行") }}</b>
          <template v-if="url"> · {{ t("地址") }} <code>{{ url }}</code></template>
        </div>
        <div v-if="tokenFile">{{ t("token 文件：") }}<code>{{ tokenFile }}</code></div>
        <div>{{ t("开关 / 端口改完") }}<b>{{ t("立即生效") }}</b>{{ t("，不需要重启程序；启动失败只会留一行日志，不影响界面。") }}</div>
      </div>
    </Card>
  </SettingsSection>
</template>

<style scoped>
.row {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-1) 0;
}
.row-label {
  width: 176px;
  flex: none;
  font-size: var(--fs-base);
  color: var(--text);
}
.row-input {
  flex: 1;
  min-width: 0;
}
.hint {
  flex: none;
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.status {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
  font-size: var(--fs-sm);
  color: var(--text-muted);
  padding-top: var(--sp-2);
  line-height: 1.6;
}
.status code {
  font-family: var(--font-mono);
  color: var(--text);
}
.status b.ok {
  color: var(--success);
}
.status b.idle {
  color: var(--text-muted);
}
.status b {
  font-weight: 600;
  color: var(--text);
}
</style>
