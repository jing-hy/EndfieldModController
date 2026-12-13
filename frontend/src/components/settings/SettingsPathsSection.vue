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

defineProps({
  values: { type: Object, default: () => ({}) },
  paths: { type: Object, default: () => ({ controller: "", reshade: "", staging: "", mod_backup: "" }) },
  runDirs: { type: Array, default: () => [] },
  lite: { type: Boolean, default: false },
  builtinRuntime: { type: Boolean, default: false },
  dataRoot: { type: String, default: "" },
  configDataRoot: { type: String, default: "" },
  backupDirNote: { type: String, default: "" },
  injectionOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "browse", "act"]);

function set(key, value) {
  emit("save", key, value);
}
</script>

<template>
  <SettingsSection id="paths" :title="t('路径')">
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
        <SettingsRowInput :label="t('运行数据目录')" placeholder="runtime" :model-value="String(values.runtime_dir ?? '')" @update="(v) => set('runtime_dir', v)" />
        <SettingsRowInput :label="t('Mod 库目录')" placeholder="library" browse :model-value="String(values.library_dir ?? '')" @update="(v) => set('library_dir', v)" @browse="emit('browse', 'library_dir', 'dir', t('Mod 库目录'))" />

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
              <input class="field" style="flex: 1; min-width: 0" :value="values.mod_backup_dir ?? ''" placeholder="mod-backup" @change="emit('act', 'set-backup-dir', $event.target.value)" />
              <Btn size="sm" @click="emit('act', 'choose-backup-dir')">{{ t("选择…") }}</Btn>
            </div>
            <div v-if="backupDirNote" class="path-error-hint">✕ {{ backupDirNote }}</div>
          </div>
        </div>

        <SettingsRowInput
          :label="t('中转 Mod 目录')"
          :placeholder="t('留空 = 自动（内置目录）')"
          :hint="builtinRuntime ? t('由当前使用的 EFMI 决定。') : t('EFMI 从这里加载 Mod。')"
          :disabled="builtinRuntime"
          browse
          :model-value="stagingDisplayValue(values, values.staging_mods_dir)"
          @update="(v) => set('staging_mods_dir', v)"
          @browse="emit('browse', 'staging_mods_dir', 'dir', t('中转 Mod 目录'))"
        />
        <SettingsRowInput :label="t('依赖清单')" placeholder="dependencies.json" :model-value="String(values.dependency_manifest ?? '')" @update="(v) => set('dependency_manifest', v)" />
      </div>
    </Card>

    <!-- 游戏与启动器 -->
    <Card :title="t('游戏与启动器')">
      <template #badge>
        <Btn size="sm" @click="emit('act', 'autodetect')">{{ t("自动检测") }}</Btn>
      </template>
      <div class="text-muted text-xs" style="margin-bottom: var(--sp-2); line-height: 1.55">
        {{ t("不确定就点「自动检测」。") }}
      </div>
      <div>
        <SettingsRowInput :label="t('官方启动器')" :placeholder="t('留空 = 自动搜索')" browse :model-value="String(values.official_launcher ?? '')" @update="(v) => set('official_launcher', v)" @browse="emit('browse', 'official_launcher', 'file', t('官方启动器'))" />
        <SettingsRowInput label="Endfield.exe" :placeholder="t('留空 = 自动搜索')" browse :model-value="String(values.game_exe ?? '')" @update="(v) => set('game_exe', v)" @browse="emit('browse', 'game_exe', 'file', 'Endfield.exe')" />
        <SettingsRowInput label="XXMI Launcher" :placeholder="t('留空 = 自动搜索')" browse :disabled="builtinRuntime" :model-value="String(values.xxmi_launcher ?? '')" @update="(v) => set('xxmi_launcher', v)" @browse="emit('browse', 'xxmi_launcher', 'file', 'XXMI Launcher')" />
        <SettingsRowInput :label="t('3DMigoto Loader（可选）')" :placeholder="t('留空 = 用内置版本')" browse :model-value="String(values.migoto_loader ?? '')" @update="(v) => set('migoto_loader', v)" @browse="emit('browse', 'migoto_loader', 'file', t('3DMigoto Loader'))" />
      </div>
    </Card>

    <!-- 组件目录 -->
    <Card :title="t('组件目录')">
      <div>
        <SettingsRowInput :label="t('乳摇工具目录')" :placeholder="t('留空 = 自动')" :hint="t('装在别处才填。')" browse :model-value="String(values.secondary_motion_dir ?? '')" @update="(v) => set('secondary_motion_dir', v)" @browse="emit('browse', 'secondary_motion_dir', 'dir', t('乳摇工具目录'))" />
        <SettingsRowInput :label="t('Endfield Poser 安装包')" :placeholder="t('留空 = 自动')" browse :model-value="String(values.poser_dir ?? '')" @update="(v) => set('poser_dir', v)" @browse="emit('browse', 'poser_dir', 'dir', t('Endfield Poser 安装包'))" />
        <template v-if="!lite">
          <SettingsRowInput :label="t('DLSS5 / 第一人称')" :placeholder="t('留空 = 自动')" browse :model-value="String(values.dlss5_dir ?? '')" @update="(v) => set('dlss5_dir', v)" @browse="emit('browse', 'dlss5_dir', 'dir', t('DLSS5 / 第一人称'))" />
          <SettingsRowInput :label="t('ReShade 底座')" :placeholder="t('留空 = 自动')" browse :model-value="String(values.reshade_dll ?? '')" @update="(v) => set('reshade_dll', v)" @browse="emit('browse', 'reshade_dll', 'file', t('ReShade 底座'))" />
          <SettingsRowSelect :label="t('ReShade 注入方式')" :options="injectionOptions" :auto-option="false" :model-value="normalizeInjection(values.reshade_injection)" @update="(v) => set('reshade_injection', v)" />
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
