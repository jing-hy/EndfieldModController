<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 设置正文的一个分组：分组头（.settings-section-head）+ 卡片的直接子节点。
// 结构照设计稿 design-ref/pages/settings/preview.html 的 <section id="settings-section-*">。
// 锚点 id 只在这里生成（settings-section-<id>）；卡片间距由 settings.css 的落地补充规则给。
defineProps({
  id: { type: String, default: "general" },
  title: { type: String, default: "" },
  /** 分组副标题（设计稿的 .settings-section-desc；当前各分组没有副标题，留给后续）*/
  desc: { type: String, default: "" },
});
</script>

<template>
  <section :id="'settings-section-' + id">
    <div class="settings-section-head">
      <span class="settings-section-title">{{ title }}</span>
      <span v-if="desc" class="settings-section-desc">{{ desc }}</span>
    </div>
    <slot />
  </section>
</template>
