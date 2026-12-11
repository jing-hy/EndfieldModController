<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置正文的一个分组：工业刻字风格的组标题 + 一条细线 + 卡片的纵向堆叠。
// 8 个分区共用同一个外壳，锚点 id 只在这里生成（settings-section-<id>）。
defineProps({
  id: { type: String, default: "general" },
  title: { type: String, default: "" },
});
</script>

<template>
  <section :id="'settings-section-' + id" class="sec">
    <h2 class="sec-title">{{ title }}</h2>
    <div class="sec-body"><slot /></div>
  </section>
</template>

<style scoped>
.sec {
  scroll-margin-top: var(--sp-2);
}
.sec-title {
  font-size: var(--fs-sm);
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  padding-bottom: var(--sp-2);
  border-bottom: 1px solid var(--border);
}
.sec-body {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
  margin-top: var(--sp-4);
}
</style>
