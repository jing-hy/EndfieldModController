<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页顶部操作条：只吃属性、只发事件（判断与调用都在 useDeps）。
//
// 层级（不许改）：**「下载并补齐组件」是唯一主操作**，其余一律次按钮；
// 窄窗口换行，不许把任何一个入口藏进二级菜单。`id="dep-update-all-btn"` 是新手引导
// 第一步的高亮落点，改名即打回。
import Btn from "../ui/Btn.vue";
import { t } from "../../lib/i18n.js";

defineProps({
  busy: { type: Boolean, default: false },
  running: { type: Boolean, default: false },
});
const emit = defineEmits(["rescan", "check", "dryrun", "start", "import-bundle", "downloads"]);
</script>

<template>
  <div class="deps-toolbar">
    <Btn id="dep-update-all-btn" variant="primary" :disabled="busy" @click="emit('start')">
      {{ t("下载并补齐组件") }}
    </Btn>
    <Btn :disabled="busy || running" @click="emit('dryrun')">{{ t("检查状态（不下载）") }}</Btn>
    <Btn :disabled="busy" @click="emit('check')">{{ t("检查并补齐") }}</Btn>
    <Btn :disabled="busy" @click="emit('rescan')">{{ t("重新扫描") }}</Btn>
    <Btn
      :disabled="busy"
      :title="t('导入离线依赖包（deps-bundle.zip，连不上 GitHub 时的应急包）；导入前会逐条校验清单与哈希')"
      @click="emit('import-bundle')"
    >
      {{ t("导入依赖包…") }}
    </Btn>
    <Btn size="sm" @click="emit('downloads')">{{ t("去「下载」页") }}</Btn>
  </div>
</template>

<style scoped>
.deps-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--sp-2);
}
</style>
