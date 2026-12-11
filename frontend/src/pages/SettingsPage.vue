<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置正文：一页连续滚动，8 个分区（顺序即信息架构，冻结）。
//
// 这个文件只做**装配**：把视图模型的数据交给 8 个分区子组件，把它们的 emit 转成动作。
// 判断在 domain/settings，编排在 viewmodels/useSettings，保存顺序也只有那一份。
import { computed } from "vue";
import { t } from "../lib/i18n.js";
import { settings } from "../lib/settings.js";
import { useSettings } from "../viewmodels/useSettings";
import {
  downloadBoostOptions,
  downloadLineOptions,
  injectionOptions,
  languageOptions,
  retentionOptions,
  updateChannelOptions,
} from "../domain/settings";
import SettingsGeneralSection from "../components/settings/SettingsGeneralSection.vue";
import SettingsAppearanceSection from "../components/settings/SettingsAppearanceSection.vue";
import SettingsPathsSection from "../components/settings/SettingsPathsSection.vue";
import SettingsDownloadsSection from "../components/settings/SettingsDownloadsSection.vue";
import SettingsWebServerSection from "../components/settings/SettingsWebServerSection.vue";
import SettingsMaintenanceSection from "../components/settings/SettingsMaintenanceSection.vue";
import SettingsDebugSection from "../components/settings/SettingsDebugSection.vue";
import SettingsAboutSection from "../components/settings/SettingsAboutSection.vue";

const vm = useSettings();

// 解构出来的都是顶层绑定 ⇒ 模板里自动拆 ref（嵌套在对象里不会拆）。
const {
  isLite, builtinRuntime, paths, runDirs, backgroundUrl, themeBases, themeAccents,
  probes, probeIdle, language, themeBase, themeAccent,
  download, mirrorsRead, debugInfo, uiApi, probeText, probeBusy, backupDirNote,
  gameOriginalLine, legacyBackup, status, versionLine, uiApiRunning, uiApiUrl, uiApiTokenFile,
  save, act, changeLang, changeThemeBase, changeThemeAccent, setUiPort, toggleUiApi,
  browsePath, pickMirror, clearDownloadLines, probe, openDebugPath,
  chooseBackground, clearBackgroundImage,
} = vm;

const langOptions = languageOptions();
const retention = computed(() => retentionOptions(t));
const injections = computed(() => injectionOptions(t));
const boosts = computed(() => downloadBoostOptions(t));
const lines = computed(() => downloadLineOptions(t));
const channels = computed(() => updateChannelOptions(t));
</script>

<template>
  <div class="settings-page">
    <SettingsGeneralSection
      :values="settings"
      :lite="isLite"
      :language="language"
      :lang-options="langOptions"
      :retention-options="retention"
      @save="save"
      @language="changeLang"
      @clear-logs="act('clear-logs')"
    />

    <SettingsAppearanceSection
      :values="settings"
      :theme="themeBase"
      :accent="themeAccent"
      :theme-bases="themeBases"
      :theme-accents="themeAccents"
      :background-url="backgroundUrl"
      @save="save"
      @theme-base="changeThemeBase"
      @theme-accent="changeThemeAccent"
      @choose-background="chooseBackground"
      @clear-background="clearBackgroundImage"
    />

    <SettingsPathsSection
      :values="settings"
      :paths="paths"
      :run-dirs="runDirs"
      :lite="isLite"
      :builtin-runtime="builtinRuntime"
      :data-root="paths.controller"
      :config-data-root="String(settings.data_root || '')"
      :backup-dir-note="backupDirNote"
      :injection-options="injections"
      @save="save"
      @browse="browsePath"
      @act="act"
    />

    <SettingsDownloadsSection
      :values="settings"
      :download="download"
      :mirrors-read="mirrorsRead"
      :boost-options="boosts"
      :line-options="lines"
      @save="save"
      @pick-mirror="pickMirror"
      @clear-lines="clearDownloadLines"
    />

    <SettingsWebServerSection
      :values="settings"
      :running="uiApiRunning"
      :url="uiApiUrl"
      :token-file="uiApiTokenFile"
      @toggle="toggleUiApi"
      @port="setUiPort"
    />

    <SettingsMaintenanceSection
      :values="settings"
      :status="status"
      :lite="isLite"
      :game-original-line="gameOriginalLine"
      :legacy-backup="legacyBackup"
      :channel-options="channels"
      @save="save"
      @act="act"
    />

    <SettingsDebugSection
      :info="debugInfo"
      :probe-text="probeText"
      :probe-busy="probeBusy"
      :probes="probes"
      :idle-text="probeIdle"
      @probe="probe"
      @open="openDebugPath"
      @clear-logs="act('clear-logs')"
    />

    <SettingsAboutSection :version-line="versionLine" @act="act" />
  </div>
</template>

<style scoped>
.settings-page {
  display: flex;
  flex-direction: column;
  gap: calc(var(--sp-6) + var(--sp-2));
  padding-bottom: var(--sp-6);
}
</style>