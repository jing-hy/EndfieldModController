<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 通用：语言 / 启动行为 / 运行日志 / ReShade 与 DLSS5（仅完整版）。
// 只吃属性、只发事件：写值统一走视图模型的保存管线（emit save）。
// 结构照设计稿 preview.html 的 §1：一张卡一件事，卡内块间距按设计稿的 stack-2 / stack-3
// （这两个工具类不在本页设计类表里，用行内令牌值等价表达）。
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

    <!-- 启动行为 -->
    <Card :title="t('启动行为')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <SettingsRowSwitch
          :label="t('使用内置 XXMI/EFMI')"
          :model-value="values.use_builtin_runtime !== false"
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
          :label="t('一键启动用无界面方式直接拉游戏（--nogui）')"
          :hint="t('默认关。关着时点「一键启动」只打开 XXMI 窗口，由你在里面点 Start —— 看得见界面，也看得见 XXMI 自己弹的确认框。开着时直接以 --nogui 方式把游戏拉起来，少点一次。⚠️ 实测：开着时如果 Mods 里有「无限资源槽触发器」类 Mod，XXMI 仍会弹一个「性能提示」框，而那时没有主窗口、看不见，启动会卡在那里（表现为点了没反应）；遇到就关掉这个开关。')"
          :model-value="!!values.launch_nogui"
          @update="(value) => set('launch_nogui', value)"
        />
        <SettingsRowSwitch
          :label="t('启动前清除游戏目录里的所有第三方注入（先备份）')"
          :hint="t('默认开。每次点「一键启动」时，先把游戏目录里原版不会有的注入痕迹全部移走 —— 不管是不是本程序装的（各种 proxy DLL、plugin 下的插件、3DMigoto 的 d3dx.ini / ShaderFixes、OptiScaler、ReShade 残留、被替换的 nvngx…），再把系统原版补回去；随后自检按你现在的开关把本程序要用的那一份重新铺好，所以功能不会因此失效。移走的东西整体备份在 runtime\\game_backup\\，随时可用「撤销清除」原样放回。游戏正在运行时自动跳过。')"
          :model-value="!!values.clear_game_injections_on_launch"
          @update="(value) => set('clear_game_injections_on_launch', value)"
        />
        <SettingsRowSwitch
          :label="t('自动把游戏目录 / 程序目录加进 Windows Defender 白名单')"
          :hint="t('默认开。安全软件把文件当威胁隔离掉是本项目已知的问题类（表现是「明明修好了，第二天又缺文件」「游戏突然起不来」）—— 开启后，检测到这两个目录不在 Defender 的排除项里就自动加上，而不是弹窗让你自己去点系统设置。⚠️ 只对 Windows Defender 有效：360 / 火绒这类没有通用的命令行排除接口，只能手动加。⚠️ 代价是这两个目录里的文件不再被 Defender 实时扫描。')"
          :model-value="!!values.defender_exclusions_enabled"
          @update="(value) => set('defender_exclusions_enabled', value)"
        />
        <SettingsRowSwitch
          :label="t('自动清理 XXMI 里的外来 Mod（收编进库后删掉）')"
          :hint="t('默认开。XXMI 的 Mods 目录只该放本程序的产物；里面出现别的目录时（你手动丢进去的、别的整合包留下的）：先反向同步进 Mod 库（库里已有就只标记、不重复拷），再从 Mods 删掉，并自动勾选显示为开启。⚠️ 为什么必须删：它会和本程序随后生成的同角色 Mod 构成「同角色成对」，游戏会直接崩。关掉则原样保留。')"
          :model-value="!!values.auto_adopt_manual_mods"
          @update="(value) => set('auto_adopt_manual_mods', value)"
        />
        <SettingsRowSwitch
          :label="t('依赖包优先用控制器维护的那份')"
          :hint="t('RabbitFX 这类依赖：同一时间只允许一份生效。开启时优先用控制器自己维护的 _deps 那份，屏蔽你手动放进库的。')"
          :model-value="!!values.prefer_internal_dependencies"
          @update="(value) => set('prefer_internal_dependencies', value)"
        />
      </div>
    </Card>

    <!-- 运行日志 -->
    <Card :title="t('运行日志')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-2)">
        <SettingsRowSwitch
          :label="t('启动时自动清理运行日志')"
          :hint="t('只清理 runtime\\logs 下超过「保留天数」的文件；最近日志与诊断包不受影响。')"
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
          <span class="text-muted text-xs">{{ t("按上面的保留天数清理；清理动作本身也会写进运行日志。") }}</span>
        </div>
      </div>
    </Card>

    <!-- ReShade 与 DLSS5（完整版） -->
    <Card v-if="!lite" :title="t('ReShade 与 DLSS5（仅完整版）')">
      <SettingsRowSwitch
        :label="t('游戏自带 DLSS 时自动停用喂帧组件')"
        :hint="t('终末地自带 DLSS 时，喂帧组件会与游戏自己的 DLSS 抢同一条 NGX 链路。开启时自检会把它停用（移进 runtime\\dlss5\\_disabled，可逆）—— 但只有游戏确实跑在 D3D12 时才停：被 XXMI/EFMI 强制 -force_d3d11 时游戏建不出自己的 DLSS，喂帧组件是 DLSS5 的必需环节，此时会保持启用。')"
        :model-value="!!values.auto_disable_feed_on_native_dlss"
        @update="(value) => set('auto_disable_feed_on_native_dlss', value)"
      />
    </Card>

    <!-- 轻量版：整张卡换成一段说明 -->
    <Card v-else :title="t('功能范围')">
      <div class="text-muted text-xs" style="line-height: 1.75">
        {{ t("当前是") }}<b>{{ t("轻量版") }}</b>{{ t("：不含 ReShade / DLSS5 / 第一人称，相关开关与路径都不显示；统一面板仍然可用（外部覆盖层，不依赖 ReShade）。") }}
        {{ t("游戏目录里已有的 ReShade 残留会在每次启动时被移走（有备份，可还原）。") }}
      </div>
    </Card>
  </SettingsSection>
</template>
