<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 已下载卡（区块 6）：本次运行里下完并入库的项。
//
// ⚠️ 没有 .ini 的包不会成为 Mod 条目（后端 scan_library 直接跳过），这时挂绿色「已入库」
// 会让人以为装好了、却在服装页怎么都找不到（2026-11-29 现场：香蕉网「基石配色-管理员」
// 只带一个 .bem 模型文件）。所以那种情况用警告色「已解压 · 无 .ini」。
import { t } from "../../lib/i18n.js";
import { humanSize } from "../../domain/format";
import Card from "../ui/Card.vue";
import Badge from "../ui/Badge.vue";
import Btn from "../ui/Btn.vue";

defineProps({
  items: { type: Array, default: () => [] },
});
const emit = defineEmits(["open-path"]);

const title = (item) => item.title || item.name || item.url || "";
</script>

<template>
  <Card :title="t('已下载')" data-dl-card="done">
    <template #badge>
      <span class="d-badge">
        {{ items.length }} {{ t("个") }} · {{ t("本次运行内保留（重启后清空）") }}
      </span>
    </template>

    <div class="d-list">
      <div v-for="(item, index) in items" :key="'done-' + (item.id || index)" class="d-item">
        <div class="d-cover">
          <img v-if="item.cover_data" :src="item.cover_data" alt="" />
          <span v-else class="d-cover-none">{{ t("无图") }}</span>
        </div>
        <div class="d-main">
          <div class="d-title-row">
            <span class="d-title" :title="title(item)">{{ title(item) }}</span>
            <Badge :tone="item.warning ? 'warn' : 'success'">
              {{ item.warning ? t("已解压 · 无 .ini") : t("已入库") }}
            </Badge>
            <span v-if="item.site_category" class="d-cat">{{ item.site_category }}</span>
          </div>
          <div class="d-meta">
            <span v-if="item.size">{{ t("大小") }} {{ humanSize(item.size) }}</span>
            <span v-if="item.target_dir" class="d-path" :title="item.target_dir">→ {{ item.target_dir }}</span>
            <span v-else-if="item.message">{{ item.message }}</span>
          </div>
        </div>
        <Btn v-if="item.target_dir" size="sm" data-dl="open" @click="emit('open-path', item.target_dir)">{{ t("打开") }}</Btn>
      </div>
    </div>
  </Card>
</template>

<style scoped>
.d-badge {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.d-list {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
}
.d-item {
  display: flex;
  align-items: center;
  gap: var(--sp-3);
  padding: var(--sp-2) var(--sp-3);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--surface-2);
}
.d-cover {
  width: 96px;
  height: 56px;
  flex: none;
  border-radius: var(--r-sm);
  overflow: hidden;
  border: 1px solid var(--border);
  background: var(--surface);
  display: flex;
  align-items: center;
  justify-content: center;
}
.d-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.d-cover-none {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
.d-main {
  flex: 1;
  min-width: 0;
}
.d-title-row {
  display: flex;
  align-items: center;
  gap: var(--sp-2);
  min-width: 0;
}
.d-title {
  font-size: var(--fs-base);
  font-weight: 600;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}
.d-cat {
  font-size: var(--fs-xs);
  color: var(--text-muted);
  white-space: nowrap;
}
.d-meta {
  margin-top: 4px;
  display: flex;
  flex-wrap: wrap;
  gap: 0 var(--sp-3);
  font-size: var(--fs-xs);
  color: var(--text-muted);
  min-width: 0;
}
.d-path {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}
</style>