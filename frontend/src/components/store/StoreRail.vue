<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城的左侧分类栏：全部 / 根分类 / 角色。
// 只吃属性、只发事件；"点同一条＝取消筛选"这类规则在视图模型里。
import { t } from "../../lib/i18n.js";

defineProps({
  total: { type: Number, default: 0 },
  roots: { type: Array, default: () => [] },
  characters: { type: Array, default: () => [] },
  category: { type: Number, default: 0 },
  character: { type: String, default: "" },
});

const emit = defineEmits(["pick-all", "pick-category", "pick-character"]);
</script>

<template>
  <div class="store-rail">
    <div class="store-rail-group">
      <button class="store-rail-item" :class="{ active: !category && !character }"
              :aria-current="!category && !character ? 'true' : undefined"
              @click="emit('pick-all')">
        <span class="store-rail-name">{{ t("全部") }}</span>
        <span v-if="total" class="store-rail-count">{{ total }}</span>
      </button>
      <button v-for="root in roots" :key="root.id" class="store-rail-item"
              :class="{ active: category === Number(root.id) }"
              :aria-current="category === Number(root.id) ? 'true' : undefined"
              @click="emit('pick-category', root.id)">
        <span class="store-rail-name">{{ t(root.name_zh || root.name) }}</span>
        <span class="store-rail-count">{{ root.count }}</span>
      </button>
    </div>

    <div v-if="characters.length" class="store-rail-section">
      <div class="store-rail-heading">{{ t("角色") }}</div>
      <!-- 角色表要"做长一点"：一屏尽量看全（用户 2026-10-07），所以与窗口高度联动。 -->
      <div class="store-rail-scroll">
        <div class="store-rail-group">
          <button v-for="row in characters" :key="row.id" class="store-rail-item"
                  :class="{ active: character === row.name }"
                  :aria-current="character === row.name ? 'true' : undefined"
                  @click="emit('pick-character', row.name)">
            <span class="store-rail-name">{{ t(row.name_zh || row.name) }}</span>
            <span class="store-rail-count">{{ row.count }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.store-rail {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.store-rail-group {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.store-rail-item {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  width: 100%;
  height: 32px;
  padding: 0 var(--sp-2);
  /* 左侧 2px 永远预留：选中时只变颜色，布局不跳 */
  border: 1px solid transparent;
  border-left: 2px solid transparent;
  border-radius: var(--r-md);
  background: transparent;
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: var(--fs-base);
  text-align: left;
  cursor: pointer;
  transition: background 0.12s, color 0.12s, border-color 0.12s;
}
.store-rail-item:hover {
  background: var(--surface-2);
  color: var(--text);
}
.store-rail-item:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}
/* 选中态：淡底 + 强调色文字 + 一圈极淡描边 + 左侧实心指示条。
   浅色 amber 下 accent-soft 几乎与卡片底同色，光靠淡底会"看不见选中"，
   所以再加一条**不依赖对比度**的实心指示条。 */
.store-rail-item.active {
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 600;
  border-color: color-mix(in srgb, var(--accent) 30%, transparent);
  border-left-color: var(--accent);
}
.store-rail-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.store-rail-count {
  flex: none;
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
  opacity: 0.85;
}
.store-rail-section {
  border-top: 1px solid var(--border);
  padding-top: var(--sp-2);
}
.store-rail-heading {
  font-size: var(--fs-xs);
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-muted);
  padding: 0 var(--sp-2) var(--sp-1);
}
/* 角色多时给滚轮（与窗口高度联动）；角色少时卡片就随内容收紧，别留一大片空面板。 */
.store-rail-scroll {
  max-height: max(320px, calc(100vh - 380px));
  overflow-y: auto;
}
</style>
