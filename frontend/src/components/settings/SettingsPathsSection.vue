<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 路径：工作区与 Mod 库 / 游戏与启动器 / 组件目录 / 运行目录（只看，不做判断）。
// 结构照设计稿 preview.html 的 §3：一行一个 .path-row（标签列 160px + 值列），
// 只读值用 .path-value.path-readonly，行内校验用 .path-error-hint / .path-warn-hint。
import { t } from "../../lib/i18n.js";
import { normalizeInjection, stagingDisplayValue } from "../../domain/settings";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";
import SettingsRowSwitch from "./SettingsRowSwitch.vue";
import SettingsRowInput from "./SettingsRowInput.vue";
import SettingsRowSelect from "./SettingsRowSelect.vue";

const props = defineProps({
  values: { type: Object, default: () => ({}) },
  /** 后端状态（路径锁的判据 `paths_locked` 与「中转目录该显示哪个」都在里面）。 */
  state: { type: Object, default: () => ({}) },
  paths: { type: Object, default: () => ({ controller: "", reshade: "", staging: "", mod_backup: "" }) },
  runDirs: { type: Array, default: () => [] },
  lite: { type: Boolean, default: false },
  builtinRuntime: { type: Boolean, default: false },
  dataRoot: { type: String, default: "" },
  configDataRoot: { type: String, default: "" },
  backupDirNote: { type: String, default: "" },
  injectionOptions: { type: Array, default: () => [] },
  /** 「锁定所有路径」：每行**都要**跟着它置灰（后端已拒收这些键，界面不许显示成可改）。 */
  lockedKeys: { type: Array, default: () => [] },
});

/** 这一行是不是被路径锁接管了（判据只有一份：后端给的 `locked_path_keys`）。 */
function locked(key) {
  // 开关自己永远是例外：否则用户锁上之后就关不掉了。
  if (key === "auto_manage_paths") return false;
  return (props.lockedKeys || []).includes(key);
}

const LOCKED_REASON = "路径已锁定：先关掉「锁定所有路径」。";

/**
 * 一行该显示什么：锁着时是**程序算的默认值**（`values` 那份已由后端按锁覆盖过），
 * 空值退回占位文案 —— 灰着也要让人看清"它现在用的是哪个位置"。
 */
function valueOf(key, placeholder) {
  const shown = props.values && props.values[key];
  return String(shown == null || shown === "" ? (placeholder ?? "") : shown);
}

/** 每行的公共属性（置灰 + 原因 + 藏掉「选择…」）：模板里少写三遍。 */
function rowState(key) {
  return { disabled: locked(key), disabledReason: LOCKED_REASON, hideBrowseOnDisabled: true };
}
const emit = defineEmits(["save", "browse", "act"]);

function set(key, value) {
  emit("save", key, value);
}
</script>

<template>
  <SettingsSection id="paths" :title="t('路径')">
    <!-- 路径锁 + 用哪份 XXMI/EFMI（用户 2026-12-13：都放在路径区最上面） -->
    <Card :title="t('路径管理')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <SettingsRowSwitch
          :label="t('锁定所有路径')"
          :hint="t('开：路径全部按自带位置算，不再可改，能大幅提高稳定性。')"
          :model-value="!!values.auto_manage_paths"
          @update="(v) => set('auto_manage_paths', v)"
        />
        <SettingsRowSwitch
          :label="t('锁定内置 XXMI')"
          :hint="t('开：XXMI / EFMI 用程序自带那份，不使用你装在外面的。')"
          :model-value="values.use_builtin_runtime !== false"
          :disabled="locked('use_builtin_runtime')"
          @update="(v) => set('use_builtin_runtime', v)"
        />
      </div>
    </Card>

    <!-- 工作区与 Mod 库 -->
    <Card :title="t('工作区与 Mod 库')">
      <div>
        <div class="path-row">
          <span class="path-label">{{ t("程序所在目录") }}</span>
          <div>
            <div class="path-value-wrap">
              <span class="path-value path-readonly">{{ dataRoot || t("（未知）") }}</span>
            </div>
            <div v-if="configDataRoot && configDataRoot !== dataRoot" class="path-warn-hint">
              ⚠ {{ t("上次记录：") }}{{ configDataRoot }}{{ t(" — 与当前位置不同，保存一次即生效。") }}
            </div>
          </div>
        </div>

        <SettingsRowInput k="data_root" :label="t('主路径')" readonly :placeholder="t('程序所在目录')" :hint="t('下面这些路径都相对它。')" :model-value="String(values.data_root ?? '')" @update="(v) => set('data_root', v)" />
        <SettingsRowInput :label="t('运行数据目录')" placeholder="runtime" v-bind="rowState('runtime_dir')" :model-value="String(values.runtime_dir ?? '')" @update="(v) => set('runtime_dir', v)" />
        <SettingsRowInput :label="t('Mod 库目录')" placeholder="library" browse v-bind="rowState('library_dir')" :model-value="String(values.library_dir ?? '')" @update="(v) => set('library_dir', v)" @browse="emit('browse', 'library_dir', 'dir', t('Mod 库目录'))" />

        <SettingsRowSwitch
          :label="t('Mod 备份')"
          :hint="t('关掉后不再复制进备份仓。')"
          :model-value="values.mod_backup_enabled !== false"
          @update="(v) => set('mod_backup_enabled', v)"
        />

        <!-- Mod 备份目录：行内校验提示走 .path-error-hint -->
        <div class="path-row">
          <span class="path-label" :title="t('留空 = 主路径下的 mod-backup。')">{{ t("Mod 备份目录") }}</span>
          <div style="min-width: 0">
            <div class="path-value-wrap">
              <input class="field" style="flex: 1; min-width: 0" :value="valueOf('mod_backup_dir', 'mod-backup')" placeholder="mod-backup" :disabled="locked('mod_backup_dir')"
                     @change="emit('act', 'set-backup-dir', $event.target.value)" />
              <Btn v-if="!locked('mod_backup_dir')" size="sm" @click="emit('act', 'choose-backup-dir')">{{ t("选择…") }}</Btn>
            </div>
            <div v-if="backupDirNote" class="path-error-hint">✕ {{ backupDirNote }}</div>
          </div>
        </div>

        <SettingsRowInput
          :label="t('中转 Mod 目录')"
          :placeholder="t('留空 = 自动（内置目录）')"
          :hint="builtinRuntime ? t('由当前使用的 EFMI 决定。') : t('EFMI 从这里加载 Mod。')"
          :disabled="builtinRuntime || locked('staging_mods_dir')"
          :disabled-reason="LOCKED_REASON"
          browse
          hide-browse-on-disabled
          :model-value="stagingDisplayValue(state, values, values.staging_mods_dir)"
          @update="(v) => set('staging_mods_dir', v)"
          @browse="emit('browse', 'staging_mods_dir', 'dir', t('中转 Mod 目录'))"
        />
        <SettingsRowInput :label="t('依赖清单')" placeholder="dependencies.json" v-bind="rowState('dependency_manifest')" :model-value="String(values.dependency_manifest ?? '')" @update="(v) => set('dependency_manifest', v)" />
      </div>
    </Card>

    <!-- 游戏与启动器 -->
    <Card :title="t('游戏与启动器')">
      <template #badge>
        <Btn size="sm" :disabled="locked('official_launcher')" @click="emit('act', 'autodetect')">{{ t("自动检测") }}</Btn>
      </template>
      <div class="text-muted text-xs" style="margin-bottom: var(--sp-2); line-height: 1.55">
        {{ t("不确定就点「自动检测」。") }}
      </div>
      <div>
        <SettingsRowInput :label="t('官方启动器')" :placeholder="t('留空 = 自动搜索')" browse v-bind="rowState('official_launcher')" :model-value="valueOf('official_launcher', t('留空 = 自动搜索'))" @update="(v) => set('official_launcher', v)" @browse="emit('browse', 'official_launcher', 'file', t('官方启动器'))" />
        <SettingsRowInput label="Endfield.exe" :placeholder="t('留空 = 自动搜索')" browse v-bind="rowState('game_exe')" :model-value="valueOf('game_exe', t('留空 = 自动搜索'))" @update="(v) => set('game_exe', v)" @browse="emit('browse', 'game_exe', 'file', 'Endfield.exe')" />
        <SettingsRowInput label="XXMI Launcher" :placeholder="t('留空 = 自动搜索')" browse :disabled="builtinRuntime || locked('xxmi_launcher')" :disabled-reason="LOCKED_REASON" hide-browse-on-disabled :model-value="valueOf('xxmi_launcher', t('留空 = 自动搜索'))" @update="(v) => set('xxmi_launcher', v)" @browse="emit('browse', 'xxmi_launcher', 'file', 'XXMI Launcher')" />
        <SettingsRowInput :label="t('3DMigoto Loader（可选）')" :placeholder="t('留空 = 用内置版本')" browse v-bind="rowState('migoto_loader')" :model-value="valueOf('migoto_loader', t('留空 = 用内置版本'))" @update="(v) => set('migoto_loader', v)" @browse="emit('browse', 'migoto_loader', 'file', t('3DMigoto Loader'))" />
      </div>
    </Card>

    <!-- 组件目录 -->
    <Card :title="t('组件目录')">
      <div>
        <SettingsRowInput :label="t('乳摇工具目录')" :placeholder="t('留空 = 自动')" :hint="t('装在别处才填。')" browse v-bind="rowState('secondary_motion_dir')" :model-value="valueOf('secondary_motion_dir', t('留空 = 自动'))" @update="(v) => set('secondary_motion_dir', v)" @browse="emit('browse', 'secondary_motion_dir', 'dir', t('乳摇工具目录'))" />
        <SettingsRowInput :label="t('Endfield Poser 安装包')" :placeholder="t('留空 = 自动')" browse v-bind="rowState('poser_dir')" :model-value="valueOf('poser_dir', t('留空 = 自动'))" @update="(v) => set('poser_dir', v)" @browse="emit('browse', 'poser_dir', 'dir', t('Endfield Poser 安装包'))" />
        <SettingsRowInput :label="t('EFF 安装包')" :placeholder="t('留空 = 自动')" browse v-bind="rowState('eff_dir')" :model-value="valueOf('eff_dir', t('留空 = 自动'))" @update="(v) => set('eff_dir', v)" @browse="emit('browse', 'eff_dir', 'dir', t('EFF 安装包'))" />
        <template v-if="!lite">
          <SettingsRowInput :label="t('DLSS5 / 第一人称')" :placeholder="t('留空 = 自动')" browse v-bind="rowState('dlss5_dir')" :model-value="valueOf('dlss5_dir', t('留空 = 自动'))" @update="(v) => set('dlss5_dir', v)" @browse="emit('browse', 'dlss5_dir', 'dir', t('DLSS5 / 第一人称'))" />
          <SettingsRowInput :label="t('ReShade 底座')" :placeholder="t('留空 = 自动')" browse v-bind="rowState('reshade_dll')" :model-value="valueOf('reshade_dll', t('留空 = 自动'))" @update="(v) => set('reshade_dll', v)" @browse="emit('browse', 'reshade_dll', 'file', t('ReShade 底座'))" />
          <SettingsRowSelect :label="t('ReShade 注入方式')" :options="injectionOptions" :auto-option="false" :disabled="locked('reshade_injection')" :disabled-reason="LOCKED_REASON" :model-value="normalizeInjection(values.reshade_injection)" @update="(v) => set('reshade_injection', v)" />
        </template>
      </div>
    </Card>

    <!-- 运行目录 -->
    <Card :title="t('运行目录')">
      <div>
        <div v-for="row in runDirs" :key="row.kind" class="path-row">
          <span class="path-label">{{ row.label }}</span>
          <div class="path-value-wrap">
            <span class="path-value path-readonly">{{ row.value || "—" }}</span>
            <Btn size="sm" :disabled="!row.value" @click="emit('act', 'open-dir', row.kind)">{{ t("打开目录") }}</Btn>
          </div>
        </div>
        <div class="path-row">
          <span class="path-label">{{ t("Mod 备份仓：") }}</span>
          <div class="path-value-wrap">
            <span class="path-value path-readonly">{{ paths.mod_backup || "—" }}</span>
            <Btn size="sm" @click="emit('act', 'open-backup')">{{ t("打开目录") }}</Btn>
          </div>
        </div>
      </div>
    </Card>
  </SettingsSection>
</template>
