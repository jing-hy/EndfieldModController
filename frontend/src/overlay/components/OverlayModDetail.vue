<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<!-- 二级：这个 Mod 的细分控制。返回条 + Mod 头 + 动作行，全部直接挂在 .ov-body 里
     （设计稿没有额外的行容器类），所以这里是无根节点的片段。 -->
<template>
  <div class="ov-back-bar">
    <button class="ov-back" type="button" @click="$emit('back')">‹ {{ t("返回 Mod 列表") }}</button>
    <span class="ov-back-count">{{ rows.length }} {{ t("项") }}</span>
  </div>
  <div class="ov-mod-head">
    <span class="ov-mod-name">{{ title }}</span>
    <span class="ov-mod-char">{{ subtitle }}</span>
  </div>
  <OverlayActionRow
    v-for="row in rows"
    :key="row.wire_id"
    :row="row"
    @activate="$emit('activate', row)"
  />
</template>

<script setup>
import { t } from "../i18n.js";
import OverlayActionRow from "./OverlayActionRow.vue";

defineProps({
  /** Mod 名。 */
  title: { type: String, default: "" },
  /** 所属角色。 */
  subtitle: { type: String, default: "" },
  /** 视图模型算好的动作行。 */
  rows: { type: Array, default: () => [] },
});
defineEmits(["back", "activate"]);
</script>
