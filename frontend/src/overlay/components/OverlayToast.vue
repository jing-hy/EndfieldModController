<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 就地提示：面板唯一的反馈通道（不弹框、不抢焦点、不挡点击）。
     色调类名照设计稿：.success / .danger / .neutral。 -->
<template>
  <div class="ov-toast" :class="tone" role="status">{{ text }}</div>
</template>

<script setup>
defineProps({
  /** 一行文案（视图模型已翻译）。 */
  text: { type: String, default: "" },
  /** success / danger / neutral —— 只决定用哪一档令牌色。 */
  tone: { type: String, default: "neutral" },
});
</script>
