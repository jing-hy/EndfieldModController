<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城详情：页内视图（不是弹窗），只吃属性、只发事件。
//
// 结构契约（用例与自动化按它定位，别改）：
//   · 第一排第一个 button = 「返回商城」；
//   · 每张预览图的外层带 data-thumb；占位块是它的**直接子 div**；
//   · 图认输后的重试入口是 [data-thumb] a 且带 cursor-pointer。
import { t } from "../../lib/i18n.js";
import Btn from "../ui/Btn.vue";
import Badge from "../ui/Badge.vue";
import Card from "../ui/Card.vue";

defineProps({
  detail: { type: Object, default: () => ({}) },
  images: { type: Array, default: () => [] },
  /** 由视图模型注入：一张详情图该画哪一档（preview 优先，thumb 兜底）。 */
  imageSrc: { type: Function, default: () => () => "" },
  /** 由视图模型注入：data-thumb 上挂哪个 URL。 */
  thumbUrl: { type: Function, default: () => () => "" },
  stalled: { type: Boolean, default: false },
  queued: { type: Boolean, default: false },
  downloadable: { type: Boolean, default: true },
  /** 由视图模型注入的格式化（纯函数，放领域层）。 */
  formatDay: { type: Function, default: () => () => "" },
  formatSize: { type: Function, default: () => () => "" },
});

const emit = defineEmits(["back", "download", "open-page", "lightbox", "retry-images"]);
</script>

<template>
  <div class="store-detail">
    <!-- 详情头：回头路 + 名字 + 状态 + 两个动作（下载是唯一主操作） -->
    <div class="back-bar">
      <button class="back-bar-btn" @click="emit('back')">← {{ t("返回商城") }}</button>
      <span class="store-detail-title" :title="detail.name">{{ detail.name || "#" + detail.id }}</span>
      <span v-if="detail.nsfw" class="store-r18-tag">R18</span>
      <Badge v-if="detail.installed && detail.update_available" tone="warn">{{ t("有更新") }}</Badge>
      <Badge v-else-if="detail.installed" tone="success">{{ t("已安装") }}</Badge>
      <span class="store-detail-gap"></span>
      <Btn size="sm" variant="primary" :disabled="!downloadable"
           @click="emit('download')">{{ queued ? t("已加入下载") : t("下载") }}</Btn>
      <a class="store-link" @click="emit('open-page', detail.url)">{{ t("网页") }}</a>
    </div>

    <div v-if="detail.loading" class="store-detail-note">{{ t("正在读取详情…") }}</div>
    <div v-else-if="detail.error" class="store-detail-note is-danger">{{ detail.error }}</div>

    <template v-else>
      <!-- 预览图：多张横滚，点开灯箱看大图 -->
      <div v-if="images.length" class="store-shots">
        <div v-for="(img, index) in images" :key="index" class="store-shot"
             :data-thumb="thumbUrl(img)" @click="emit('lightbox', img)">
          <img v-if="imageSrc(img)" :src="imageSrc(img)" class="store-shot-img" alt="" />
          <div v-else class="store-shot-empty">
            <a v-if="stalled" class="store-img-retry cursor-pointer" @click.stop="emit('retry-images')">
              {{ t("图没取回来 · 重试") }}
            </a>
            <template v-else>{{ t("加载中…") }}</template>
          </div>
        </div>
      </div>

      <Card :title="t('信息')">
        <div class="store-info-grid">
          <div><span class="store-info-key">{{ t("作者：") }}</span>{{ detail.author || "—" }}</div>
          <div><span class="store-info-key">{{ t("角色：") }}</span>{{ t(detail.character_zh || detail.character || "—") }}</div>
          <div><span class="store-info-key">{{ t("分类：") }}</span>{{ detail.category_path_zh || detail.category_path || "—" }}</div>
          <div><span class="store-info-key">{{ t("版本：") }}</span>{{ detail.version || "—" }}</div>
          <div><span class="store-info-key">{{ t("发布：") }}</span>{{ formatDay(detail.added) || "—" }}</div>
          <div><span class="store-info-key">{{ t("最近更新：") }}</span>{{ formatDay(detail.updated) || "—" }}</div>
          <div><span class="store-info-key">{{ t("点赞 / 浏览：") }}</span>{{ detail.likes }} / {{ detail.views }}</div>
          <div><span class="store-info-key">{{ t("总下载：") }}</span>{{ detail.downloads || "—" }}</div>
        </div>
        <div v-if="detail.license" class="store-info-license">{{ t("许可：") }}{{ detail.license }}</div>
      </Card>

      <Card v-if="detail.description || detail.summary" :title="t('简介')">
        <div v-if="detail.summary" class="store-summary">{{ detail.summary }}</div>
        <div v-if="detail.description" class="store-description">{{ detail.description }}</div>
      </Card>

      <Card v-if="(detail.updates || []).length" :title="t('更新记录')">
        <div class="store-updates">
          <!-- 两栏：左边版本 + 日期（定宽，扫得快），右边变更正文 -->
          <div v-for="row in detail.updates" :key="row.id" class="store-update-item">
            <div class="store-update-meta">
              <span class="store-update-ver">{{ row.version || t("更新") }}</span>
              <span class="store-update-day">{{ formatDay(row.added) }}</span>
            </div>
            <div v-if="row.text" class="store-update-text">{{ row.text }}</div>
          </div>
        </div>
      </Card>

      <Card v-if="(detail.files || []).length" :title="t('文件')">
        <div class="store-files">
          <div v-for="file in detail.files.slice(0, 8)" :key="file.id" class="store-file-row">
            <span class="store-file-name">{{ file.name }}</span>
            <span>{{ formatSize(file.size) }}</span>
            <span v-if="file.version">v{{ file.version }}</span>
            <span v-if="file.archived">{{ t("已归档") }}</span>
            <span v-if="file.av === 'clean'">{{ t("✓ 已扫描") }}</span>
          </div>
        </div>
        <div class="store-files-note">
          {{ t("下载时会按作者最新的更新记录自动挑该下的那几个文件（主包 + 配套小文件）。") }}
        </div>
      </Card>
    </template>
  </div>
</template>

<style scoped>
.store-detail {
  display: flex;
  flex-direction: column;
  gap: var(--sp-4);
}
.store-detail-title {
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--text);
  max-width: 42vw;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.store-detail-gap {
  flex: 1;
}
.store-detail-note {
  font-size: var(--fs-base);
  color: var(--text-muted);
}
.store-detail-note.is-danger {
  color: var(--danger);
}
.store-r18-tag {
  padding: 1px 7px;
  border-radius: var(--r-sm);
  background: var(--danger);
  color: var(--surface);
  font-size: var(--fs-xs);
  font-weight: 700;
  line-height: 18px;
  letter-spacing: 0.04em;
}
.store-shots {
  display: flex;
  gap: var(--sp-2);
  overflow-x: auto;
  padding-bottom: var(--sp-1);
}
.store-shot {
  flex: none;
  width: 200px;
  aspect-ratio: 16 / 9;
  background: var(--surface-2);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  box-shadow: inset 0 0 0 1px var(--border);
  overflow: hidden;
  cursor: pointer;
}
.store-shot:hover {
  border-color: var(--accent);
}
.store-shot-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.store-shot-empty {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.store-img-retry {
  color: var(--accent);
  font-size: var(--fs-sm);
}
.store-img-retry:hover {
  color: var(--accent-hover);
  text-decoration: underline;
  text-underline-offset: 2px;
}
.store-info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--sp-1) var(--sp-5);
  font-size: var(--fs-sm);
  color: var(--text);
}
.store-info-key {
  color: var(--text-muted);
}
.store-info-license {
  margin-top: var(--sp-2);
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.store-summary {
  font-size: var(--fs-base);
  color: var(--text);
  line-height: 1.65;
  margin-bottom: var(--sp-2);
}
.store-description {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.7;
  white-space: pre-wrap;
  max-height: 260px;
  overflow: auto;
}
.store-updates {
  display: flex;
  flex-direction: column;
}
.store-update-item {
  display: flex;
  gap: var(--sp-3);
  align-items: flex-start;
  padding: var(--sp-2) 0;
  border-bottom: 1px solid var(--border);
}
.store-update-item:last-child {
  border-bottom: none;
}
.store-update-meta {
  flex: none;
  width: 90px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.store-update-ver {
  font-size: var(--fs-xs);
  font-weight: 700;
  color: var(--accent);
}
.store-update-day {
  font-size: var(--fs-xs);
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.store-update-text {
  flex: 1;
  min-width: 0;
  font-size: var(--fs-sm);
  color: var(--text);
  white-space: pre-wrap;
  line-height: 1.65;
}
.store-files {
  display: flex;
  flex-direction: column;
  gap: var(--sp-1);
}
.store-file-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--sp-1) var(--sp-3);
  font-size: var(--fs-sm);
  color: var(--text-muted);
}
.store-file-name {
  max-width: 44vw;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text);
}
.store-files-note {
  margin-top: var(--sp-2);
  font-size: var(--fs-xs);
  color: var(--text-muted);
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
