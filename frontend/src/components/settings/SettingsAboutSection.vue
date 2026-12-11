<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 关于（设置正文的最后一个分区）：产品身份 / 版本 / 反馈入口 / 许可与致谢。
// 结构照设计稿 preview.html 的 §8：一张产品卡（大号产品名 + 版本行 + 描述 + 三个按钮）
// + 一张「许可与致谢」卡（三条列表）。
import { t } from "../../lib/i18n.js";
import Card from "../ui/Card.vue";
import Btn from "../ui/Btn.vue";
import SettingsSection from "./SettingsSection.vue";

defineProps({
  versionLine: { type: String, default: "—" },
});
const emit = defineEmits(["act"]);
</script>

<template>
  <SettingsSection id="about" :title="t('关于')">
    <Card :title="t('关于 终末地 Mod 管理器')">
      <div style="display: flex; flex-direction: column; gap: var(--sp-3)">
        <div>
          <div style="font-size: 18px; font-weight: 700; line-height: 1.3">{{ t("终末地 Mod 管理器") }}</div>
          <div class="text-muted text-xs" style="margin-top: 4px">{{ t("版本") }} {{ versionLine }}</div>
        </div>
        <div class="text-muted text-xs" style="line-height: 1.75">
          {{ t("《明日方舟：终末地》Mod 管理器：编排 XXMI / EFMI / ReShade 等组件，负责 Mod 导入、同角色互斥、启动自检与故障排查。完整版含 DLSS5 / 第一人称；轻量版不含 ReShade 链路，其余功能一致（统一面板两版都有）。") }}
        </div>
        <div style="display: flex; align-items: center; gap: var(--sp-2); flex-wrap: wrap">
          <Btn size="sm" @click="emit('act', 'check-app-update')">{{ t("检查程序更新") }}</Btn>
          <Btn size="sm" @click="emit('act', 'open-repo')">{{ t("项目主页") }}</Btn>
          <Btn size="sm" @click="emit('act', 'open-issues')">{{ t("问题反馈") }}</Btn>
        </div>
      </div>
    </Card>

    <Card :title="t('许可与致谢')">
      <ul style="padding-left: var(--sp-4); font-size: var(--fs-sm); line-height: 1.9">
        <li>{{ t("本程序：") }}<b>AGPL-3.0-only</b>{{ t("。第三方组件（XXMI / EFMI / ReShade / RenoDX / DLSS5-Feeder / iMMERSE 等）均为各自作者所有，许可与版权见 README 第九节。") }}</li>
        <li>{{ t("QQ 群：") }}<code>1045239747</code>{{ t("（加群验证答案 ") }}<code>jing_hy</code>{{ t("）；问题反馈请附诊断包与现象（维护 → 导出诊断包）。") }}</li>
        <li>{{ t("「说明」里还有路线、进游戏后的操作与「也可以让 AI 帮你修」，点窗口左下角「说明」查看。") }}</li>
      </ul>
    </Card>
  </SettingsSection>
</template>
