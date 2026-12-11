<script setup>
// SPDX-License-Identifier: AGPL-3.0-only
// 辅助页「⋯」的就地菜单（浮层，不是居中弹窗）：只吃位置与条目可见性，动作名发给页面。
// 定位由视图模型算（按钮矩形 + 实测菜单尺寸，见 lib/floatingMenu.js 的 placeMenu），
// 所以左上角坐标走 inline style（设计稿也是这么写：坐标是算出来的，不该由样式类决定）。
//
// 菜单项与分组照设计稿 `design-ref/pages/deps/preview.html` 的 `.menu-popup` 区块：
// 三条分隔线把「移动 / 打开 / 改名 / 危险项」分开，两条危险项用 menu-item--danger。
import { ref } from "vue";
import { t } from "../../lib/i18n.js";

defineProps({
  // 默认给一个空位置：界面要能容忍"菜单还没摆好"（挂载用例也按空 props 渲染一遍）。
  menu: { type: Object, default: () => ({ x: 0, y: 0, isTouch: false }) },
});
const emit = defineEmits(["act", "close", "hover-in", "hover-out"]);

// 视图模型要实测菜单尺寸来做夹取，所以把根节点暴露出去。
const el = ref(null);
defineExpose({ el });
</script>

<template>
  <div
    ref="el"
    class="menu-popup"
    :style="{
      position: 'fixed',
      left: menu.x + 'px',
      top: menu.y + 'px',
      maxHeight: 'calc(100vh - 16px)',
      overflowY: 'auto',
    }"
    @mouseenter="emit('hover-in')"
    @mouseleave="emit('hover-out')"
  >
    <button type="button" class="menu-item" @click="emit('act', 'character')">{{ t("更改分类…") }}</button>
    <button type="button" class="menu-item" @click="emit('act', 'toSkin')">{{ t("移到「服装 Mod」") }}</button>
    <!-- 触摸 Mod（后端给 is_touch）才有这一项：把它重铺成最新版 -->
    <button v-if="menu.isTouch" type="button" class="menu-item" @click="emit('act', 'jiggle_update')">
      {{ t("更新到最新版") }}
    </button>
    <div class="menu-sep"></div>
    <button type="button" class="menu-item" @click="emit('act', 'open')">{{ t("打开所在目录") }}</button>
    <div class="menu-sep"></div>
    <button type="button" class="menu-item" @click="emit('act', 'rename')">{{ t("重命名…") }}</button>
    <button type="button" class="menu-item" @click="emit('act', 'cover')">{{ t("更换预览图…") }}</button>
    <div class="menu-sep"></div>
    <button type="button" class="menu-item menu-item--danger" @click="emit('act', 'delete')">
      {{ t("移出 辅助 Mod") }}
    </button>
    <!-- 彻底删除（真删、恢复不了）：红字 + 更重一点的字重，排在最后一个 -->
    <button
      type="button"
      class="menu-item menu-item--danger"
      style="font-weight: 600"
      @click="emit('act', 'purge')"
    >
      {{ t("彻底删除…") }}
    </button>
  </div>
</template>
