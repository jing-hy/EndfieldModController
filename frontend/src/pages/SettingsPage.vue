<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置正文：7 个独立分区，按使用频率从高到低排，每次只展示当前选中的分区（不再整页长滑动）。
//
// 这个文件只做装配：把视图模型的数据交给分区子组件，把它们的 emit 转成动作。
// 判断在 domain/settings，编排在 viewmodels/useSettings，保存顺序也只有那一份。
import { computed } from "vue";
import { t } from "../lib/i18n.js";
import { settings } from "../lib/settings.js";
import { store } from "../store.js";
import { useSettings } from "../viewmodels/useSettings";
import {
  DEFAULT_SETTINGS_SECTION,
  downloadBoostOptions,
  downloadLineOptions,
  injectionOptions,
  languageOptions,
  normalizeSettingsSection,
  retentionOptions,
  updateChannelOptions,
} from "../domain/settings";
import SettingsMaintenanceSection from "../components/settings/SettingsMaintenanceSection.vue";
import SettingsGeneralSection from "../components/settings/SettingsGeneralSection.vue";
import SettingsAppearanceSection from "../components/settings/SettingsAppearanceSection.vue";
import SettingsDownloadsSection from "../components/settings/SettingsDownloadsSection.vue";
import SettingsPathsSection from "../components/settings/SettingsPathsSection.vue";
import SettingsWebServerSection from "../components/settings/SettingsWebServerSection.vue";
import SettingsAboutSection from "../components/settings/SettingsAboutSection.vue";

const props = defineProps({
  /** 由 SettingsDialog 传入当前独立分区 id；直接挂载 SettingsPage 时回退到 store.settingsSection。 */
  activeSection: { type: String, default: "" },
});

const vm = useSettings();

const {
  isLite, builtinRuntime, paths, pathLockedKeys, runDirs, backgroundUrl, themeBases, themeAccents,
  language, themeBase, themeAccent,
  download, mirrorsRead, debugInfo, uiApi, backupDirNote,
  status, versionLine, uiApiRunning, uiApiUrl, uiApiTokenFile,
  save, act, changeLang, changeThemeBase, changeThemeAccent, setUiPort, toggleUiApi, savePanelHotkey, saveEffHotkey,
  browsePath, pickMirror, clearDownloadLines, openDebugPath,
  chooseBackground, clearBackgroundImage,
} = vm;

const currentSection = computed(() =>
  normalizeSettingsSection(props.activeSection || store.settingsSection) || DEFAULT_SETTINGS_SECTION,
);

const langOptions = languageOptions();
const retention = computed(() => retentionOptions(t));
const injections = computed(() => injectionOptions(t));
const boosts = computed(() => downloadBoostOptions(t));
const lines = computed(() => downloadLineOptions(t));
const channels = computed(() => updateChannelOptions(t));
</script>

<template>
  <SettingsMaintenanceSection
    v-show="currentSection === 'maintenance'"
    :values="settings"
    :status="status"
    :lite="isLite"
    :channel-options="channels"
    @save="save"
    @act="act"
  />

  <SettingsGeneralSection
    v-show="currentSection === 'general'"
    :values="settings"
    :lite="isLite"
    :language="language"
    :lang-options="langOptions"
    :retention-options="retention"
    @save="save"
    @language="changeLang"
    @clear-logs="act('clear-logs')"
    @panel-hotkey="savePanelHotkey"
    @eff-hotkey="saveEffHotkey"
  />

  <SettingsAppearanceSection
    v-show="currentSection === 'appearance'"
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

  <SettingsDownloadsSection
    v-show="currentSection === 'downloads'"
    :values="settings"
    :download="download"
    :mirrors-read="mirrorsRead"
    :boost-options="boosts"
    :line-options="lines"
    @save="save"
    @pick-mirror="pickMirror"
    @clear-lines="clearDownloadLines"
  />

  <SettingsPathsSection
    v-show="currentSection === 'paths'"
    :values="settings"
    :state="store.state"
    :paths="paths"
    :run-dirs="runDirs"
    :lite="isLite"
    :builtin-runtime="builtinRuntime"
    :data-root="paths.controller"
    :config-data-root="String(settings.data_root || '')"
    :backup-dir-note="backupDirNote"
    :injection-options="injections"
    :locked-keys="pathLockedKeys"
    @save="save"
    @browse="browsePath"
    @act="act"
  />

  <SettingsWebServerSection
    v-show="currentSection === 'webserver'"
    :values="settings"
    :running="uiApiRunning"
    :url="uiApiUrl"
    :token-file="uiApiTokenFile"
    @toggle="toggleUiApi"
    @port="setUiPort"
  />

  <SettingsAboutSection
    v-show="currentSection === 'about'"
    :version-line="versionLine"
    :info="debugInfo"
    @act="act"
    @open="openDebugPath"
  />
</template>
