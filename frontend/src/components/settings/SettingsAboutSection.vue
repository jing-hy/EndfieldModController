<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 关于（设置正文的最后一个分区）：运行环境 / 版本 / 反馈入口 / 许可与致谢。
//
// 2026-12-12（#64）：原来的「调试」分区整个并到这里 —— 运行环境与三个「打开…」是真需求
// （支持时要路径），六个探针按钮与重复的「立即清理运行日志」下线。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";

defineProps({
  versionLine: { type: String, default: "—" },
  info: { type: Object, default: null },
});
const emit = defineEmits(["act", "open"]);
</script>

<template>
  <SettingsSection id="about" :title="t('关于')">
    <Card :title="t('关于 终末地 Mod 管理器')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <div>
          <div style="font-size: 18px; font-weight: 700; line-height: 1.3">{{ t("终末地 Mod 管理器") }}</div>
          <div class="text-muted text-xs" style="margin-top: 4px">{{ t("版本") }} {{ versionLine }}</div>
        </div>
        <div class="text-muted text-xs" style="line-height: 1.6">
          {{ t("装 Mod、一键启动、出问题能还原。完整版另含 ReShade 与 DLSS5，轻量版没有。") }}
        </div>
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="emit('act', 'check-app-update')">{{ t("检查更新") }}</Btn>
          <Btn size="sm" @click="emit('act', 'open-repo')">{{ t("项目主页") }}</Btn>
          <Btn size="sm" @click="emit('act', 'open-issues')">{{ t("问题反馈") }}</Btn>
        </div>
      </div>
    </Card>

    <!-- 运行环境：支持时要路径，所以三个「打开」放在卡头 -->
    <Card :title="t('运行环境')">
      <template #badge>
        <div style="display: flex; align-items: center; gap: var(--sp-2)">
          <Btn size="sm" @click="emit('open', 'logs')">{{ t("打开日志目录") }}</Btn>
          <Btn size="sm" @click="emit('open', 'config')">{{ t("打开数据根") }}</Btn>
          <Btn size="sm" @click="emit('open', 'exe')">{{ t("打开程序目录") }}</Btn>
        </div>
      </template>
      <div v-if="!info" class="text-muted text-xs">{{ t("读取中…") }}</div>
      <div v-else class="env-grid">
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

    <Card :title="t('许可与致谢')">
      <ul style="padding-left: var(--sp-4); font-size: var(--fs-sm); line-height: 1.9">
        <li>{{ t("本程序：") }}<b>AGPL-3.0-only</b>{{ t("。第三方组件版权归各自作者，见 README 第九节。") }}</li>
        <li>{{ t("QQ 群：") }}<code>1045239747</code>{{ t("（验证答案 ") }}<code>jing_hy</code>{{ t("）。") }}</li>
      </ul>
    </Card>
  </SettingsSection>
</template>
