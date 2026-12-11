<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 关于（设置正文的最后一个分区）：产品身份 / 版本 / 反馈入口 / 许可与致谢。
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
      <div class="ident">
        <div class="ident-name">{{ t("终末地 Mod 管理器") }}</div>
        <div class="ident-version">{{ t("版本") }} {{ versionLine }}</div>
        <div class="ident-desc">
          {{ t("《明日方舟：终末地》Mod 管理器：编排 XXMI / EFMI / ReShade 等组件，负责 Mod 导入、同角色互斥、启动自检与故障排查。完整版含 DLSS5 / 第一人称；轻量版不含 ReShade 链路，其余功能一致（统一面板两版都有）。") }}
        </div>
      </div>
      <div class="buttons">
        <Btn size="sm" @click="emit('act', 'check-app-update')">{{ t("检查程序更新") }}</Btn>
        <Btn size="sm" @click="emit('act', 'open-repo')">{{ t("项目主页") }}</Btn>
        <Btn size="sm" @click="emit('act', 'open-issues')">{{ t("问题反馈") }}</Btn>
      </div>
    </Card>

    <Card :title="t('许可与致谢')">
      <ul class="list">
        <li>{{ t("本程序：") }}<b>AGPL-3.0-only</b>{{ t("。第三方组件（XXMI / EFMI / ReShade / RenoDX / DLSS5-Feeder / iMMERSE 等）均为各自作者所有，许可与版权见 README 第九节。") }}</li>
        <li>{{ t("QQ 群：") }}<code>1045239747</code>{{ t("（加群验证答案 ") }}<code>jing_hy</code>{{ t("）；问题反馈请附诊断包与现象（维护 → 导出诊断包）。") }}</li>
        <li>{{ t("「说明」里还有路线、进游戏后的操作与「也可以让 AI 帮你修」，点窗口左下角「说明」查看。") }}</li>
      </ul>
    </Card>
  </SettingsSection>
</template>

<style scoped>
.ident {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
}
.ident-name {
  font-size: var(--fs-lg);
  font-weight: 700;
  color: var(--text);
}
.ident-version {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.ident-desc {
  font-size: var(--fs-base);
  color: var(--text-muted);
  line-height: 1.7;
  padding-top: var(--sp-1);
}
.buttons {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-2);
  margin-top: var(--sp-3);
}
.list {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  list-style: disc;
  padding-left: var(--sp-5);
  font-size: var(--fs-base);
  line-height: 1.7;
  color: var(--text);
}
.list code {
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 0 5px;
}
.list b {
  font-weight: 600;
}
</style>
