<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Web 服务：本机 UI 自动化 API（开关 + 端口 + 运行状态）。
// 结构照设计稿 preview.html 的 §5：开关行 + 端口行 + 内嵌状态卡（.maint-status-row 三行）+ 一句说明。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Badge from "../ui/Badge.vue";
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
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <SettingsRowSwitch
          :label="t('启用本机 Web 服务')"
          :hint="t('默认关闭。开启后只绑 127.0.0.1，脚本 / AI 可以通过它切换页面、点开关、滚列表（接口说明见 docs/ui-automation.md）。')"
          :model-value="!!values.ui_api_enabled"
          @update="emit('toggle')"
        />

        <!-- 端口 -->
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <span class="text-muted text-xs" style="min-width: 40px">{{ t("端口") }}</span>
          <input
            class="field"
            style="width: 100px"
            type="number"
            min="0"
            max="65535"
            :value="values.ui_api_port ?? 0"
            @change="emit('port', $event.target.value)"
          />
          <span class="text-muted text-xs">{{ t("0 = 每次启动随机") }}</span>
        </div>

        <!-- 状态区（内嵌一张淡底色卡，与设计稿一致） -->
        <div class="card" style="background: var(--surface-2)">
          <div class="card-body">
            <div class="maint-status-row">
              <span class="maint-status-name">{{ t("状态") }}</span>
              <span class="maint-status-val">
                <Badge :tone="running ? 'success' : 'muted'">{{ running ? t("运行中") : t("未运行") }}</Badge>
              </span>
            </div>
            <div v-if="url" class="maint-status-row">
              <span class="maint-status-name">{{ t("地址") }}</span>
              <span class="maint-status-val">{{ url }}</span>
            </div>
            <div v-if="tokenFile" class="maint-status-row">
              <span class="maint-status-name">{{ t("token 文件：") }}</span>
              <span class="maint-status-val">{{ tokenFile }}</span>
            </div>
          </div>
        </div>

        <div class="text-muted text-xs" style="line-height: 1.75">
          {{ t("开关 / 端口改完") }}<b>{{ t("立即生效") }}</b>{{ t("，不需要重启程序；启动失败只会留一行日志，不影响界面。") }}
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
