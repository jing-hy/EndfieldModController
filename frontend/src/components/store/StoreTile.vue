<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城网格里的一张卡：只吃属性、只发事件。
//
// ⚠️ 封面节点带 data-thumb / data-thumb-tiny：懒加载通道（IntersectionObserver）
//    与自动化都按这两个属性找图 —— 改名就等于把懒加载和用例一起打断。
import { computed } from "vue";
import { Eye, Heart } from "lucide-vue-next";
import { t } from "../../lib/i18n.js";
import { characterLabelOf, statOf } from "../../domain/store";
import Badge from "../ui/Badge.vue";
import Btn from "../ui/Btn.vue";

const props = defineProps({
  item: { type: Object, default: () => ({}) },
  cover: { type: String, default: "" },
  /** R18 = 模糊档：打码 + 覆盖层说明（不藏起来，也不直接给画面）。 */
  blur: { type: Boolean, default: false },
  /** R18 = 显示档：右上角实心标签。 */
  r18Tag: { type: Boolean, default: false },
  queued: { type: Boolean, default: false },
  downloadable: { type: Boolean, default: true },
});
const emit = defineEmits(["open", "download"]);

const likes = computed(() => statOf(props.item.likes));
const views = computed(() => statOf(props.item.views));
const character = computed(() => characterLabelOf(props.item));
</script>

<template>
  <div class="card store-tile">
    <div class="store-tile-cover" :data-thumb="item.thumb" :data-thumb-tiny="item.thumb_tiny"
         @click="emit('open')">
      <img v-if="cover" class="store-tile-img" :class="{ 'is-blurred': blur }" :src="cover" alt="" />
      <div v-else class="store-tile-cover-empty">{{ t("加载中…") }}</div>
      <div v-if="blur" class="store-tile-veil">
        <span class="store-tile-veil-pill">{{ t("R18 · 点开查看") }}</span>
      </div>
      <span v-if="r18Tag" class="store-r18-tag">R18</span>
    </div>

    <div class="store-tile-body">
      <!-- 标题限 2 行（照 JASM 的 Title max 2 lines）：真截断，而不是只留出两行高度 -->
      <div class="store-tile-name" :title="item.name" @click="emit('open')">
        {{ item.name || "#" + item.id }}
      </div>
      <div class="store-tile-meta">
        <span v-if="item.author" class="store-tile-meta-text">{{ t("作者") }} {{ item.author }}</span>
        <span v-if="character" class="store-tile-meta-text">· {{ t(character) }}</span>
      </div>
      <div class="store-tile-badges">
        <Badge v-if="item.installed && item.update_available" tone="warn">{{ t("有更新") }}</Badge>
        <Badge v-else-if="item.installed" tone="success">{{ t("已安装") }}</Badge>
        <Badge v-if="item.version" tone="muted">v{{ item.version }}</Badge>
        <!-- 远端没有可下载文件时下载键是禁用的 —— 不说一句为什么，用户只会以为坏了 -->
        <Badge v-if="item.has_files === false" tone="danger">{{ t("暂无文件") }}</Badge>
      </div>
      <div class="store-tile-stats">
        <span class="store-stat" :title="t('点赞') + ' ' + likes"><Heart :size="12" />{{ likes }}</span>
        <span class="store-stat" :title="t('浏览') + ' ' + views"><Eye :size="12" />{{ views }}</span>
      </div>
      <div class="store-tile-actions">
        <Btn size="sm" :variant="queued ? 'secondary' : 'primary'" :disabled="!downloadable"
             @click="emit('download')">{{ queued ? t("已加入下载") : t("下载") }}</Btn>
        <a class="store-link" @click="emit('open')">{{ t("详情") }}</a>
      </div>
    </div>
  </div>
</template>

<style scoped>
.store-tile {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: border-color 0.12s, box-shadow 0.12s;
}
.store-tile:hover {
  border-color: var(--border-strong);
  box-shadow: var(--sh-md);
}
.store-tile-cover {
  position: relative;
  aspect-ratio: 16 / 9;
  background: var(--surface-2);
  border-bottom: 1px solid var(--border);
  /* 白底截图在浅色卡片上会"糊成一片"：内描边给封面一个固定边界 */
  box-shadow: inset 0 0 0 1px var(--border);
  cursor: pointer;
  overflow: hidden;
}
.store-tile-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.store-tile-img.is-blurred {
  filter: blur(16px);
  transform: scale(1.08);
}
.store-tile-cover-empty {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.store-tile-veil {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--overlay-mask);
}
/* 覆盖层上是灰色遮罩（两套底色都偏黑），文字不能直接用 --text（浅色底下会变成黑压黑）。
   用一块"面色 + 字色"配好的一对小牌，两种底色下都读得出来。 */
.store-tile-veil-pill {
  padding: 2px 8px;
  border: 1px solid var(--border-strong);
  border-radius: var(--r-sm);
  background: var(--surface);
  color: var(--text);
  font-size: var(--fs-xs);
  font-weight: 600;
  letter-spacing: 0.04em;
  box-shadow: var(--sh-sm);
}
/* R18 用**实心**标签（用户 2026-10-07：「r18 那个标签不要透明」）：压在封面上要看得清 */
.store-r18-tag {
  position: absolute;
  top: var(--sp-2);
  right: var(--sp-2);
  padding: 1px 7px;
  border-radius: var(--r-sm);
  background: var(--danger);
  color: var(--surface);
  font-size: var(--fs-xs);
  font-weight: 700;
  line-height: 18px;
  letter-spacing: 0.04em;
}
.store-tile-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-3);
}
.store-tile-name {
  font-size: var(--fs-base);
  font-weight: 600;
  line-height: 1.4;
  color: var(--text);
  cursor: pointer;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 2.8em;
}
.store-tile-name:hover {
  color: var(--accent);
}
.store-tile-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.store-tile-meta-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}
.store-tile-badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1);
  min-height: 20px;
}
.store-tile-stats {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  font-size: var(--fs-sm);
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.store-stat {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}
/* 动作行是卡片的"底部按钮条"：用一条细线与内容分开（设计稿 .tile-actions） */
.store-tile-actions {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  margin-top: auto;
  padding-top: var(--sp-2);
  border-top: 1px solid var(--border);
}
.store-link {
  font-size: var(--fs-sm);
  color: var(--accent);
  cursor: pointer;
}
.store-link:hover {
  color: var(--accent-hover);
  text-decoration: underline;
  text-underline-offset: 2px;
}
</style>
