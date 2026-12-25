<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 已下载卡（区块 6）：本次运行里下完并入库的项。
// 结构照设计稿 .dl-downloaded-item：封面 + .dl-downloaded-info（标题行 / 元信息行）
// + 行尾 .dl-downloaded-actions（打开）。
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
      <span class="card-badge">
        {{ items.length }} {{ t("个") }} · {{ t("重启后清空") }}
      </span>
    </template>

    <div v-for="(item, index) in items" :key="'done-' + (item.id || index)" class="dl-downloaded-item">
      <div class="dl-cover">
        <img v-if="item.cover_data" :src="item.cover_data" alt="" loading="lazy" decoding="async" />
        <span v-else>{{ t("无图") }}</span>
      </div>
      <div class="dl-downloaded-info">
        <div class="dl-downloaded-title-row">
          <span class="dl-downloaded-name" :title="title(item)">{{ title(item) }}</span>
          <Badge :tone="item.warning ? 'warn' : 'success'">
            {{ item.warning ? t("已解压 · 未入库") : t("已入库") }}
          </Badge>
        </div>
        <div class="dl-downloaded-meta">
          <span v-if="item.site_category">{{ item.site_category }}</span>
          <span v-if="item.size">{{ t("大小") }} {{ humanSize(item.size) }}</span>
          <span v-if="item.target_dir" class="dl-downloaded-dir" :title="item.target_dir">→ {{ item.target_dir }}</span>
          <span v-else-if="item.message">{{ item.message }}</span>
        </div>
      </div>
      <div class="dl-downloaded-actions">
        <Btn v-if="item.target_dir" size="sm" data-dl="open" @click="emit('open-path', item.target_dir)">{{ t("打开目录") }}</Btn>
      </div>
    </div>
  </Card>
</template>
