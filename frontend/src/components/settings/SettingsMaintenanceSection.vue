<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 维护与诊断（设置首屏）：把最高频的急救与排查动作放最上面
// （还原游戏本体 / 导出诊断包 / 结束残留进程 / 清理日志），下方放运行状态与更新通道。
// 危险动作的确认框与进度提示都在视图模型里（这里只发动作名）。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import Badge from "../ui/Badge.vue";
import SettingsSection from "./SettingsSection.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  status: { type: Object, default: () => ({}) },
  lite: { type: Boolean, default: false },
  channelOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "act"]);

function act(name) {
  emit("act", name);
}
</script>

<template>
  <SettingsSection id="maintenance" :title="t('维护与诊断')">
    <!-- 最常用操作置顶：还原游戏本体 + 导出诊断包 -->
    <Card :title="t('常用操作')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <div class="maint-quick-actions">
          <div class="maint-quick-item">
            <Btn
              id="game-restore-btn"
              variant="primary"
              style="width: 100%; justify-content: center; height: 38px; font-size: var(--fs-md); font-weight: 600"
              @click="act('restore-game')"
            >{{ t("还原游戏本体") }}</Btn>
            <div class="text-muted text-xs" style="line-height: 1.55">
              {{ t("先整份备份再移走非原版文件，随时能搬回。") }}
            </div>
          </div>

          <div class="maint-quick-item">
            <Btn
              id="export-log-btn"
              variant="primary"
              style="width: 100%; justify-content: center; height: 38px; font-size: var(--fs-md); font-weight: 600"
              @click="act('export-diagnostics')"
            >{{ t("导出诊断包") }}</Btn>
            <div class="text-muted text-xs" style="line-height: 1.55">
              {{ t("打包运行日志、配置与现场快照；反馈问题时附上它。") }}
            </div>
          </div>
        </div>

        <hr />

        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="act('force-close')">{{ t("结束残留进程") }}</Btn>
          <Btn size="sm" @click="act('clear-logs')">{{ t("立即清理运行日志") }}</Btn>
        </div>
      </div>
    </Card>

    <!-- 运行状态 -->
    <Card :title="t('运行状态')">
      <div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("控制器") }}</span>
          <span class="maint-status-val">
            <Badge :tone="status.controllerReady ? 'success' : 'warn'">
              {{ status.controllerReady ? t("已生成") : t("未生成") }}
            </Badge>
          </span>
        </div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("渲染 API") }}</span>
          <span class="maint-status-val">
            <Badge :tone="status.renderApi && status.renderApi.warn ? 'warn' : 'muted'">
              {{ status.renderApi ? status.renderApi.text : "" }}
            </Badge>
          </span>
        </div>
        <div v-if="!lite" class="maint-status-row">
          <span class="maint-status-name">{{ t("ReShade 面板") }}</span>
          <span class="maint-status-val">
            <Badge :tone="status.reshadeAddonReady ? 'success' : 'warn'">
              {{ status.reshadeAddonReady ? t("已就位") : t("未就位") }}
            </Badge>
          </span>
        </div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("统一面板") }}</span>
          <span class="maint-status-val">{{ status.hotkeyMessage || "—" }}</span>
        </div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("Mod 备份") }}</span>
          <span class="maint-status-val">{{ status.modBackupText }}</span>
        </div>
        <div v-if="status.warming" class="maint-status-row">
          <span class="maint-status-name">{{ t("后台预热") }}</span>
          <span class="maint-status-val">{{ t("预热中，完成后自动刷新") }}</span>
        </div>
      </div>
    </Card>

    <!-- 更新通道 -->
    <Card :title="t('更新通道')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <span class="text-muted text-xs" style="min-width: 70px">{{ t("更新通道") }}</span>
          <select
            class="select-field"
            style="width: 200px"
            :value="values.update_channel || 'stable'"
            @change="emit('save', 'update_channel', $event.target.value)"
          >
            <option v-for="option in channelOptions" :key="String(option.value)" :value="String(option.value)">
              {{ option.label }}
            </option>
          </select>
        </div>
        <div class="text-muted text-xs" style="line-height: 1.6">
          {{ t("正式版只跟最新正式发布；预览版同时比较最新预发布与正式版，取版本更高的一个。") }}
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
