<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 通用：语言 / 启动行为 / 运行日志 / ReShade 与 DLSS5（仅完整版）。
// 只吃属性、只发事件：写值统一走视图模型的保存管线（emit save）。
//
// 文案口径（#64）：开关说明**一句话、≤24 字**，只说"开了会怎样"，不写原因、不写踩坑、
// 不写 runtime 路径与参数 —— 那些进日志与文档，不进设置页。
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
  /** 「锁定所有路径」开着没有 —— 开着时「锁定内置 XXMI」跟着置灰（路径由程序定，它不再可拨）。 */
  pathsLocked: { type: Boolean, default: false },
  language: { type: String, default: "zh" },
  langOptions: { type: Array, default: () => [] },
  retentionOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "language", "clear-logs"]);

function set(key, value) {
  emit("save", key, value);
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

    <!-- 路径（用户 2026-12-13：锁死所有路径 = 路径栏全部置灰、改成默认） -->
    <Card :title="t('路径')">
      <SettingsRowSwitch
        :label="t('锁定所有路径')"
        :hint="t('开：路径全部按自带位置算，不再可改，**能大幅提高稳定性**。')"
        :model-value="!!values.auto_manage_paths"
        @update="(value) => set('auto_manage_paths', value)"
      />
    </Card>

    <!-- 启动行为 -->
    <Card :title="t('启动行为')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <SettingsRowSwitch
          :label="t('锁定内置 XXMI')"
          :hint="t('开：XXMI / EFMI 用程序自带那份，不使用你装在外面的。')"
          :model-value="values.use_builtin_runtime !== false"
          :disabled="pathsLocked"
          @update="(value) => set('use_builtin_runtime', value)"
        />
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
