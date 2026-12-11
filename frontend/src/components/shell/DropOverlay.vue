<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 拖放提示层：松手就消失，职责只是"告诉你松手就能导入"。
import { t } from "../../lib/i18n.js";
</script>
<template>
  <div class="drop-overlay">
    <div class="card" style="padding: var(--sp-4) var(--sp-6); text-align: center;">
      <div class="switch-row-label">{{ t("松手即可导入 Mod") }}</div>
      <div class="switch-row-sub" style="margin-top: var(--sp-1)">{{ t("支持 .zip / .7z / .rar（进度显示在顶部提示条）") }}</div>
    </div>
  </div>
</template>
