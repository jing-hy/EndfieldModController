<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 底部状态栏：唯一的主动作是「重载」，右边一行说明游戏在不在跑与热键。 -->
<template>
  <footer class="ov-foot">
    <button
      class="ov-reload"
      type="button"
      :disabled="reloadBusy || !gameRunning"
      @click="$emit('reload')"
    >
      {{ reloadBusy ? t("重载中…") : t("重载") }}
    </button>
    <span class="ov-hint">
      {{ gameRunning ? t("游戏运行中") : t("游戏未运行 · 改动下次启动生效") }}
      <template v-if="hotkey"> · {{ hotkey }}</template>
    </span>
  </footer>
</template>

<script setup>
import { t } from "../i18n.js";

defineProps({
  /** 后端正在排/发重载（按钮禁用并改文案）。 */
  reloadBusy: { type: Boolean, default: false },
  /** 游戏在不在跑（没跑时重载无意义）。 */
  gameRunning: { type: Boolean, default: false },
  /** 呼出热键（可能是空）。 */
  hotkey: { type: String, default: "" },
});
defineEmits(["reload"]);
</script>
