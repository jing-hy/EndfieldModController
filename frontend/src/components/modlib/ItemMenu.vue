<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Mod 卡片的「⋯」就地菜单（浮层，不是居中弹窗）：只吃 menu 位置与名字，动作名发给页面。
// 定位由页面算（按钮矩形 + 实测菜单尺寸，见 domain/menu-placement）；这里只管长相与动作。
import { ref } from "vue";
import { t } from "../../lib/i18n.js";

// 默认给一个空位置：界面要能容忍"菜单还没摆好"（挂载用例也按空 props 渲染一遍）。
defineProps({
  menu: { type: Object, default: () => ({ x: 0, y: 0, kind: "" }) },
});
const emit = defineEmits(["act", "close", "hover-in", "hover-out"]);

// 页面要实测菜单尺寸来做夹取，所以把根节点暴露出去。
const el = ref(null);
defineExpose({ el });
</script>
<template>
  <div ref="el" class="menu-popup" :style="{ left: menu.x + 'px', top: menu.y + 'px' }"
       @mouseenter="emit('hover-in')" @mouseleave="emit('hover-out')">
    <button class="menu-item" @click="emit('act', 'character')">{{ t("更改所属角色…") }}</button>
    <!-- ⚠️ 模板作用域里没有 `m`：要用就用 menu（它带 id/name/kind） -->
    <button v-if="menu.kind !== 'assist'" class="menu-item" @click="emit('act', 'toAssist')">
      {{ t("移到「辅助 Mod」") }}
    </button>
    <button v-else class="menu-item" @click="emit('act', 'toSkin')">{{ t("移到「服装 Mod」") }}</button>
    <button class="menu-item" @click="emit('act', 'open')">{{ t("打开所在目录") }}</button>
    <div class="menu-sep"></div>
    <button class="menu-item" @click="emit('act', 'rename')">{{ t("重命名…") }}</button>
    <button class="menu-item" @click="emit('act', 'cover')">{{ t("更换预览图…") }}</button>
    <div class="menu-sep"></div>
    <button class="menu-item danger" @click="emit('act', 'delete')">{{ t("移出 服装 Mod") }}</button>
    <!-- 彻底删除（真删、恢复不了）：危险项排最后，不放在顺手能点到的主位 -->
    <button class="menu-item danger" style="font-weight: 600" @click="emit('act', 'purge')">
      {{ t("彻底删除…") }}
    </button>
  </div>
</template>
