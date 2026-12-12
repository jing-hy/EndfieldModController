<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 维护：运行状态 / 维护操作（会改文件）/ 组件与诊断。
// 危险动作的确认框与进度提示都在视图模型里（这里只发动作名），
// 保证「先确认 → 再跑 → 结束后如实说话」这套顺序只写一份。
// 结构照设计稿 preview.html 的 §6：状态用 .maint-status-row，动作行用按钮组，
// 后果说明用侧边框块（.block-warning / .block-danger），复选框用 .checkbox-row。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import Badge from "../ui/Badge.vue";
import SettingsSection from "./SettingsSection.vue";

defineProps({
  values: { type: Object, default: () => ({}) },
  status: { type: Object, default: () => ({}) },
  lite: { type: Boolean, default: false },
  gameOriginalLine: { type: String, default: "" },
  legacyBackup: { type: Boolean, default: false },
  channelOptions: { type: Array, default: () => [] },
});
const emit = defineEmits(["save", "act"]);

function act(name) {
  emit("act", name);
}
</script>

<template>
  <SettingsSection id="maintenance" :title="t('维护')">
    <!-- 运行状态 -->
    <Card :title="t('运行状态')">
      <div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("控制器") }}</span>
          <span class="maint-status-val">
            <Badge :tone="status.controllerReady ? 'success' : 'warn'">
              {{ status.controllerReady ? t("已生成 controller.ini") : t("还没生成（点一次「一键启动」会自动生成）") }}
            </Badge>
          </span>
        </div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("渲染 API") }}</span>
          <span class="maint-status-val">
            <Badge :tone="status.renderApi && status.renderApi.warn ? 'warn' : 'muted'">{{ status.renderApi ? status.renderApi.text : "" }}</Badge>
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
        <div v-if="!lite" class="maint-status-row">
          <span class="maint-status-name">{{ t("统一快捷键面板") }}</span>
          <span class="maint-status-val">{{ status.hotkeyMessage || "—" }}</span>
        </div>
        <div class="maint-status-row">
          <span class="maint-status-name">{{ t("Mod 备份仓") }}</span>
          <span class="maint-status-val">{{ status.modBackupText }}</span>
        </div>
        <div v-if="status.warming" class="maint-status-row">
          <span class="maint-status-name">{{ t("后台预热") }}</span>
          <span class="maint-status-val">{{ t("后台预热中…（预热完会自动刷新）") }}</span>
        </div>
      </div>
    </Card>

    <!-- 维护操作 -->
    <Card :title="t('维护操作（会改动文件，请确认后再点）')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn id="game-restore-btn" variant="primary" @click="act('restore-game')">{{ t("还原游戏本体") }}</Btn>
          <Btn variant="danger" @click="act('reset-deps')">{{ t("依赖清空并重新下载") }}</Btn>
          <Btn variant="secondary" @click="act('rollback')">{{ t("回滚控制器产物") }}</Btn>
        </div>
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="act('fetch-baseline')">{{ t("获取官方基线") }}</Btn>
          <Btn size="sm" @click="act('check-baseline')">{{ t("核对原版基线") }}</Btn>
          <Btn size="sm" @click="act('open-baseline')">{{ t("打开基线目录") }}</Btn>
          <Btn v-if="legacyBackup" size="sm" @click="act('purge-legacy')">{{ t("清理旧本地备份") }}</Btn>
        </div>

        <!-- 官方基线状态（未读取 / 缺失 / 就绪，文案由视图模型给） -->
        <div class="text-muted text-xs">{{ gameOriginalLine }}</div>

        <label class="checkbox-row">
          <input
            type="checkbox"
            :checked="!!values.poser_loader_vulkan"
            @change="emit('save', 'poser_loader_vulkan', $event.target.checked)"
          />
          <div>
            <div class="checkbox-row-label">{{ t("控制器补齐 loader 时也铺 vulkan-1.dll") }}</div>
            <div class="checkbox-row-sub">
              {{ t("默认关：新装游戏目录本来没有 vulkan-1.dll，铺它等于凭空添加系统模块。它只影响控制器自己补 loader 的那一步 —— Poser 自己的安装向导每次安装都会铺 d3dcompiler_47.dll 与 vulkan-1.dll（上游 tools/deploy.ps1 写死），这个开关拦不住；要彻底不铺只能在向导跑完后把 vulkan-1.dll 还原或移走。") }}
            </div>
          </div>
        </label>

        <!-- 后果说明：安全的一件（还原）走警告块，会清东西的那件走危险块 -->
        <div class="block-warning">
          {{ t("「还原游戏本体」先移走非原版文件，再与官方比大小，不一致的去下载页补回；不动你的 Mod 库；") }}
        </div>
        <div class="block-danger">
          {{ t("「依赖清空并重新下载」会清掉 runtime 与 assets（") }}<b>{{ t("保留 Mod 库与 exe") }}</b>{{ t("）后重新拉取。") }}
        </div>
      </div>
    </Card>

    <!-- 组件与诊断 -->
    <Card :title="t('组件与诊断')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <!-- 导出诊断包放在最上面、做成整宽大按钮：反馈问题时几乎每次都要先导包 -->
        <Btn variant="primary" style="width: 100%; justify-content: center; height: 38px; font-size: var(--fs-md); font-weight: 600"
             @click="act('export-diagnostics')">{{ t("导出诊断包") }}</Btn>

        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn variant="primary" size="sm" @click="act('full-check')">{{ t("一键检测全部") }}</Btn>
          <Btn size="sm" @click="act('launch-log')">{{ t("查看启动日志") }}</Btn>
          <Btn size="sm" @click="act('poser-log')">{{ t("打开 Poser 日志") }}</Btn>
          <Btn size="sm" @click="act('official-gui')">{{ t("启动官方 XXMI / EFMI 界面") }}</Btn>
          <!-- 触摸形变 Mod 不再由本程序下载：这个按钮只把用户送到上游仓库，下载后拖进库即可识别 -->
          <Btn size="sm" @click="act('jiggle-upstream')">{{ t("EndfieldJiggle（触摸形变）：去上游下载") }}</Btn>
          <Btn size="sm" @click="act('force-close')">{{ t("强制结束残留游戏") }}</Btn>
        </div>
        <div class="text-muted text-xs" style="line-height: 1.75">
          {{ t("触摸形变 Mod 由你从上游下载后直接拖进 Mod 库，管理器会自动识别（「辅助 Mod」页勾选即可生效）；本程序不再代为下载。") }}
        </div>

        <hr />

        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="act('clear-injections')">{{ t("清除所有第三方注入（先备份）") }}</Btn>
          <Btn size="sm" @click="act('restore-injections')">{{ t("撤销清除（还原备份）") }}</Btn>
          <Btn size="sm" @click="act('check-components')">{{ t("检查组件更新") }}</Btn>
          <Btn variant="primary" size="sm" @click="act('full-update')">{{ t("一键安装/更新全部组件") }}</Btn>
          <Btn size="sm" @click="act('check-app-update')">{{ t("检查程序更新") }}</Btn>
          <Btn v-if="!lite" size="sm" @click="act('update-reshade')">{{ t("更新 ReShade 底座") }}</Btn>
        </div>

        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <span class="text-muted text-xs" style="min-width: 70px">{{ t("更新通道") }}</span>
          <select class="select-field" style="width: 200px"
                  :value="values.update_channel || 'stable'"
                  @change="emit('save', 'update_channel', $event.target.value)">
            <option v-for="option in channelOptions" :key="String(option.value)" :value="String(option.value)">{{ option.label }}</option>
          </select>
        </div>
        <div class="text-muted text-xs" style="line-height: 1.75">
          {{ t("正式版只认 GitHub 的 latest（普通用户永远拿不到测试包）；预览版指向最新的预发布（prelatest），没有预发布时自动回退正式版。") }}
        </div>

        <hr />

        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="act('game-audit')">{{ t("游戏目录体检") }}</Btn>
          <Btn variant="primary" size="sm" @click="act('clean-game')">{{ t("备份并净化游戏目录") }}</Btn>
          <Btn size="sm" @click="act('restore-game-dir')">{{ t("从备份还原游戏目录") }}</Btn>
          <span class="text-muted text-xs">{{ t("只移动不删除：先把非原版文件整体备份，再让本体回到原版状态。") }}</span>
        </div>

        <template v-if="!lite">
          <hr />
          <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
            <Btn size="sm" @click="act('vc-status')">{{ t("检查 VC++ 运行库") }}</Btn>
            <Btn variant="primary" size="sm" @click="act('vc-install')">{{ t("安装 / 更新 VC++ 运行库") }}</Btn>
            <span class="text-muted text-xs">{{ t("ReShade 的插件依赖它；走微软官方下载（国内可直连），装完会回报版本。") }}</span>
          </div>
        </template>
      </div>
    </Card>
  </SettingsSection>
</template>
