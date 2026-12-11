<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 顶栏：只显示当前页标题。版本号与更新入口在侧栏底部，这里不重复。
defineProps({ title: { type: String, default: "" } });
</script>
<template>
  <div class="topbar">
    <span class="page-title">{{ title }}</span>
  </div>
</template>
