<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城网格里的一张卡（设计稿 §8）：只吃属性、只发事件。
// 类名照 design-ref/pages/store/preview.html（.card.tile 根 + .tile-cover / .tile-body / …）。
//
// ⚠️ 封面节点带 data-thumb / data-thumb-tiny：懒加载通道（IntersectionObserver）
//    与自动化都按这两个属性找图 —— 改名就等于把懒加载和用例一起打断。
import { computed } from "vue";
import { Eye, Heart } from "lucide-vue-next";
import { t } from "../../lib/i18n.js";
import { characterLabelOf, downloadActionOf, statOf } from "../../domain/store";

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
/** 没装、也没更新时徽章位留给根分类（设计稿 tile 6 / 7 的 badge-accent）。 */
const rootCategory = computed(() => String(props.item.root_category_zh || props.item.root_category || ""));
const action = computed(() => downloadActionOf(props.item, props.queued));
const isDisabled = computed(() => !props.downloadable || action.value.disabled);
</script>

<template>
  <div class="card tile">
    <div class="tile-cover" :data-thumb="item.thumb" :data-thumb-tiny="item.thumb_tiny"
         @click="emit('open')">
      <img v-if="cover" :src="cover" alt="" loading="lazy" decoding="async" />
      <div v-else class="tile-cover-loading">{{ t("加载中…") }}</div>
      <!-- R18 = 模糊档：背光模糊 + 一句说明（设计稿 .r18-blur-cover） -->
      <div v-if="blur" class="r18-blur-cover">
        <span>🔞</span><span>{{ t("R18 · 点开查看") }}</span>
      </div>
      <!-- R18 = 显示档：右上角**实心**标签（用户 2026-10-07：「r18 那个标签不要透明」） -->
      <span v-if="r18Tag" class="badge-r18">R18</span>
    </div>

    <div class="tile-body">
      <!-- 标题限 2 行（真截断，而不是只留出两行高度） -->
      <div class="tile-name" :title="item.name" @click="emit('open')">
        {{ item.name || "#" + item.id }}
      </div>
      <div class="tile-meta">
        <span v-if="item.author">{{ t("作者") }} {{ item.author }}</span>
        <template v-if="character">
          <span class="sep">·</span><span>{{ t(character) }}</span>
        </template>
      </div>
      <div class="tile-badges">
        <!-- 设计稿：有更新 + 已安装 可同时出现；两者都没有时才用根分类补位。 -->
        <span v-if="item.installed && item.update_available" class="badge badge-warn">{{ t("有更新") }}</span>
        <span v-if="item.installed" class="badge badge-success">{{ t("已安装") }}</span>
        <span v-if="!item.installed && rootCategory" class="badge badge-accent">{{ t(rootCategory) }}</span>
        <span v-if="item.version" class="badge badge-muted">v{{ item.version }}</span>
        <!-- 远端没有可下载文件时下载键是禁用的 —— 不说一句为什么，用户只会以为坏了 -->
        <span v-if="item.has_files === false" class="badge badge-danger">{{ t("暂无文件") }}</span>
        <span v-if="item.maybe_unsupported" class="badge badge-warn"
              :title="item.unsupported_reason || t('可能不被当前加载方式支持')">
          {{ t("可能不支持") }}
        </span>
      </div>
      <div class="tile-stats items-center">
        <span class="flex items-center gap-1" :title="t('点赞') + ' ' + likes">
          <Heart :size="12" />{{ likes }}
        </span>
        <span class="flex items-center gap-1" :title="t('浏览') + ' ' + views">
          <Eye :size="12" />{{ views }}
        </span>
      </div>
      <div class="tile-actions">
        <!-- 下载是这张卡唯一的主操作；动作行结构照设计稿（主按钮吃满剩余宽度 + 详情文字链） -->
        <button class="btn btn-sm flex-1"
                :class="[action.kind === 'secondary' ? 'btn-secondary' : 'btn-primary', isDisabled ? 'disabled' : '']"
                :disabled="isDisabled" @click="emit('download')">
          {{ t(action.label) }}
        </button>
        <button class="btn btn-ghost btn-mini link-text" @click="emit('open')">{{ t("详情") }}</button>
      </div>
    </div>
  </div>
</template>
