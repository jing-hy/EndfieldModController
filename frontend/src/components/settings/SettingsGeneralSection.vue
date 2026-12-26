<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 通用：语言 / 启动行为 / 运行日志 / ReShade 与 DLSS5（仅完整版）。
// 只吃属性、只发事件：写值统一走视图模型的保存管线（emit save）。
//
// 文案口径（#64）：开关说明**一句话、≤24 字**，只说"开了会怎样"，不写原因、不写踩坑、
// 不写 runtime 路径与参数 —— 那些进日志与文档，不进设置页。
import { computed, ref } from "vue";
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";
import SettingsRowSwitch from "./SettingsRowSwitch.vue";
import SettingsRowSelect from "./SettingsRowSelect.vue";
import SettingsOptionRow from "./SettingsOptionRow.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  lite: { type: Boolean, default: false },
  language: { type: String, default: "zh" },
  langOptions: { type: Array, default: () => [] },
  retentionOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "language", "clear-logs", "panel-hotkey", "eff-hotkey"]);

function set(key, value) {
  emit("save", key, value);
}

const DEFAULT_PANEL_HOTKEY = "Ctrl+Alt+F9";
const DEFAULT_EFF_HOTKEY = "INSERT";
const recordingTarget = ref("");
const pendingMods = ref("");
const panelHotkeyBtnRef = ref(null);
const effHotkeyBtnRef = ref(null);

const SPECIAL_KEY_MAP = {
  Insert: "INSERT",
  Delete: "DELETE",
  Home: "HOME",
  End: "END",
  PageUp: "PAGEUP",
  PageDown: "PAGEDOWN",
};

const hotkeyPrompt = computed(() => (
  pendingMods.value
    ? `${pendingMods.value}+…`
    : t("请按下新的组合键…（Esc 取消）")
));

function modifierParts(event) {
  const parts = [];
  if (event.ctrlKey) parts.push("Ctrl");
  if (event.altKey) parts.push("Alt");
  if (event.shiftKey) parts.push("Shift");
  if (event.metaKey) parts.push("Win");
  return parts;
}

function formatKeyCombo(event) {
  const key = event.key;
  if (["Control", "Alt", "Shift", "Meta"].includes(key)) return "";
  const parts = modifierParts(event);
  if (SPECIAL_KEY_MAP[key]) {
    parts.push(SPECIAL_KEY_MAP[key]);
    return parts.join("+");
  }
  const upper = key.toUpperCase();
  const isFnKey = upper.startsWith("F") && Number.isInteger(Number(upper.slice(1)))
    && Number(upper.slice(1)) >= 1 && Number(upper.slice(1)) <= 24;
  if (isFnKey || /^[A-Z0-9]$/.test(upper)) {
    parts.push(upper);
  } else {
    return "";
  }
  return parts.join("+");
}

function startRecordingHotkey(target) {
  recordingTarget.value = target;
  pendingMods.value = "";
}

function stopRecordingHotkey() {
  recordingTarget.value = "";
  pendingMods.value = "";
}

function blurTarget(target) {
  if (target === "eff") effHotkeyBtnRef.value?.blur?.();
  else panelHotkeyBtnRef.value?.blur?.();
}

function onHotkeyKeydown(target, event) {
  if (recordingTarget.value !== target) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      startRecordingHotkey(target);
    }
    return;
  }
  if (event.key === "Escape") {
    event.preventDefault();
    stopRecordingHotkey();
    blurTarget(target);
    return;
  }
  if (event.key === "Tab") {
    stopRecordingHotkey();
    return;
  }
  event.preventDefault();
  if (["Control", "Alt", "Shift", "Meta"].includes(event.key)) {
    pendingMods.value = modifierParts(event).join("+");
    return;
  }
  const combo = formatKeyCombo(event);
  if (!combo) return;
  stopRecordingHotkey();
  blurTarget(target);
  emit(target === "eff" ? "eff-hotkey" : "panel-hotkey", combo);
}

function onHotkeyKeyup(target, event) {
  if (recordingTarget.value !== target) return;
  pendingMods.value = modifierParts(event).join("+");
}
</script>

<template>
  <SettingsSection id="general" :title="t('通用')">
    <!-- 语言 -->
    <Card :title="t('语言')">
      <SettingsOptionRow
        :options="langOptions"
        :model-value="language"
        mc-prefix="language:"
        @update="(value) => emit('language', value)"
      />
    </Card>

    <!-- 启动行为 -->
    <Card :title="t('启动行为')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <SettingsRowSwitch
          :label="t('启动前自动更新依赖')"
          :model-value="!!values.auto_update_dependencies"
          @update="(value) => set('auto_update_dependencies', value)"
        />
        <SettingsRowSwitch
          :label="t('启动时请求管理员权限')"
          :model-value="!!values.require_admin"
          @update="(value) => set('require_admin', value)"
        />
        <SettingsRowSwitch
          :label="t('无界面方式启动（--nogui）')"
          :hint="t('不停在 XXMI 窗口，直接进游戏；卡住就关掉它。')"
          :model-value="!!values.launch_nogui"
          @update="(value) => set('launch_nogui', value)"
        />
        <SettingsRowSwitch
          :label="t('启动前清理第三方注入')"
          :hint="t('移走非原版文件并备份，随后按开关重铺。')"
          :model-value="!!values.clear_game_injections_on_launch"
          @update="(value) => set('clear_game_injections_on_launch', value)"
        />
        <SettingsRowSwitch
          :label="t('加入 Defender 白名单')"
          :hint="t('避免文件被误删；只对 Windows Defender 有效。')"
          :model-value="!!values.defender_exclusions_enabled"
          @update="(value) => set('defender_exclusions_enabled', value)"
        />
        <SettingsRowSwitch
          :label="t('收编外来 Mod')"
          :hint="t('把 XXMI 里不是本程序放的 Mod 收进库并移走。')"
          :model-value="!!values.auto_adopt_manual_mods"
          @update="(value) => set('auto_adopt_manual_mods', value)"
        />
        <SettingsRowSwitch
          :label="t('优先用内置依赖')"
          :hint="t('同一依赖只允许一份生效。')"
          :model-value="!!values.prefer_internal_dependencies"
          @update="(value) => set('prefer_internal_dependencies', value)"
        />
      </div>
    </Card>

    <!-- 运行日志 -->
    <Card :title="t('运行日志')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <SettingsRowSwitch
          :label="t('启动时自动清理日志')"
          :hint="t('只清超过保留天数的文件。')"
          :model-value="!!values.auto_clear_logs"
          @update="(value) => set('auto_clear_logs', value)"
        />
        <SettingsRowSelect
          :label="t('保留天数')"
          :options="retentionOptions"
          :model-value="String(values.log_retention_days ?? 14)"
          :auto-option="false"
          @update="(value) => set('log_retention_days', value)"
        />
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="emit('clear-logs')">{{ t("立即清理一次") }}</Btn>
          <span class="text-muted text-xs">{{ t("按保留天数清理，清理本身也会写日志。") }}</span>
        </div>
      </div>
    </Card>

    <!-- 统一面板与 EFF 快捷键（两版都有） -->
    <Card :title="t('统一面板')">
      <SettingsRowSwitch
        style="margin-bottom: var(--sp-2)"
        :label="t('切换 Mod 不自动重载')"
        :hint="t('开：仅改配置与发控制键，不自动发 F10 重载（更快）；个别 Mod 不生效时可关掉或点面板「重载」。')"
        :model-value="values.panel_skip_auto_reload !== false"
        @update="(value) => set('panel_skip_auto_reload', value)"
      />
      <div class="path-row">
        <span class="path-label">{{ t("呼出 / 收起快捷键") }}</span>
        <div class="path-value-wrap">
          <button
            ref="panelHotkeyBtnRef"
            type="button"
            class="field"
            :aria-label="t('呼出 / 收起快捷键')"
            :style="{
              flex: 1,
              minWidth: 0,
              textAlign: 'left',
              cursor: 'pointer',
              color: recordingTarget === 'panel' ? 'var(--accent)' : 'var(--fg)',
              borderColor: recordingTarget === 'panel' ? 'var(--accent)' : undefined,
            }"
            @click="startRecordingHotkey('panel')"
            @keydown="onHotkeyKeydown('panel', $event)"
            @keyup="onHotkeyKeyup('panel', $event)"
            @blur="stopRecordingHotkey"
          >
            {{ recordingTarget === 'panel' ? hotkeyPrompt : (values.panel_hotkey || DEFAULT_PANEL_HOTKEY) }}
          </button>
          <Btn
            size="sm"
            :disabled="(values.panel_hotkey || DEFAULT_PANEL_HOTKEY) === DEFAULT_PANEL_HOTKEY"
            @click="emit('panel-hotkey', DEFAULT_PANEL_HOTKEY)"
          >{{ t("恢复默认") }}</Btn>
        </div>
      </div>
      <div class="path-row" style="margin-top: var(--sp-2)">
        <span class="path-label">{{ t("EFF 菜单快捷键") }}</span>
        <div class="path-value-wrap">
          <button
            ref="effHotkeyBtnRef"
            type="button"
            class="field"
            :aria-label="t('EFF 菜单快捷键')"
            :style="{
              flex: 1,
              minWidth: 0,
              textAlign: 'left',
              cursor: 'pointer',
              color: recordingTarget === 'eff' ? 'var(--accent)' : 'var(--fg)',
              borderColor: recordingTarget === 'eff' ? 'var(--accent)' : undefined,
            }"
            @click="startRecordingHotkey('eff')"
            @keydown="onHotkeyKeydown('eff', $event)"
            @keyup="onHotkeyKeyup('eff', $event)"
            @blur="stopRecordingHotkey"
          >
            {{ recordingTarget === 'eff' ? hotkeyPrompt : (values.eff_hotkey || DEFAULT_EFF_HOTKEY) }}
          </button>
          <Btn
            size="sm"
            :disabled="(values.eff_hotkey || DEFAULT_EFF_HOTKEY) === DEFAULT_EFF_HOTKEY"
            @click="emit('eff-hotkey', DEFAULT_EFF_HOTKEY)"
          >{{ t("恢复默认") }}</Btn>
        </div>
      </div>
      <div class="text-muted text-xs" style="margin-top: var(--sp-1)">
        {{ t("点击上方按键框后按下组合键录入，支持 Ctrl / Alt / Shift / Win 搭配字母、数字、F1–F24 或 INSERT 等键；两个快捷键不能相同。") }}
      </div>
    </Card>

    <!-- ReShade 与 DLSS5（完整版） -->
    <Card v-if="!lite" :title="t('ReShade 与 DLSS5')">
      <SettingsRowSwitch
        :label="t('自动停用喂帧组件')"
        :hint="t('游戏自带 DLSS 时停用它，避免抢链路。')"
        :model-value="!!values.auto_disable_feed_on_native_dlss"
        @update="(value) => set('auto_disable_feed_on_native_dlss', value)"
      />
    </Card>

    <!-- 轻量版：整张卡换成一段说明 -->
    <Card v-else :title="t('功能范围')">
      <div class="text-muted text-xs" style="line-height: 1.75">
        {{ t("轻量版没有 ReShade / DLSS5 / 第一人称，其余功能一致。") }}
      </div>
    </Card>
  </SettingsSection>
</template>
