<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 重载提示条：一次重载就出现一条，2.5 秒后自己消失。
     Alt 被按住时游戏/注入器会吃掉这次重载 —— 等于没生效，而面板不能弹系统框。 -->
<template>
  <div class="ov-reload-hint">{{ text }}</div>
</template>

<script setup>
defineProps({
  /** 提示文案（视图模型已翻译）。 */
  text: { type: String, default: "" },
});
</script>
