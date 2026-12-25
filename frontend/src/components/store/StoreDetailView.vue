<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// 商城详情：页内视图（设计稿 §10–§12），只吃属性、只发事件。
// 类名照 design-ref/pages/store/preview.html（.back-bar / .thumb-cell / .info-grid / .changelog-item / .file-row）。
//
// 结构契约（用例与自动化按它定位，别改）：
//   · 第一排第一个 button = 「返回商城」；
//   · 每张预览图的外层带 data-thumb；占位块是它的**直接子 div**；
//   · 图认输后的重试入口是 [data-thumb] a 且带 cursor-pointer。
import { computed } from "vue";
import { t } from "../../lib/i18n.js";
import { downloadActionOf } from "../../domain/store";

const props = defineProps({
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

const action = computed(() => downloadActionOf(props.detail, props.queued));
const isDisabled = computed(() => !props.downloadable || action.value.disabled);
</script>

<template>
  <div>
    <!-- D. 返回条：回头路 + 名字 + 状态徽章 + 两个动作（下载是唯一主操作） -->
    <div class="back-bar">
      <button class="back-btn" @click="emit('back')">← {{ t("返回商城") }}</button>
      <div class="back-bar-title" :title="detail.name">{{ detail.name || "#" + detail.id }}</div>
      <div class="back-bar-badges">
        <!-- 设计稿 preview.html：R18 / 有更新 / 已安装 三个徽章**并列**出现（不是三选一）。
             「有更新」是提醒、 「已安装」是事实，两者同时成立时都要看得到。 -->
        <span v-if="detail.nsfw" class="badge badge-r18" style="position: static">R18</span>
        <span v-if="detail.installed && detail.update_available" class="badge badge-warn">{{ t("有更新") }}</span>
        <span v-if="detail.installed" class="badge badge-success">{{ t("已安装") }}</span>
        <span v-if="detail.maybe_unsupported" class="badge badge-warn"
              :title="detail.unsupported_reason || t('可能不被当前加载方式支持')">
          {{ t("可能不支持") }}
        </span>
      </div>
      <div class="back-bar-actions">
        <button class="btn btn-sm"
                :class="[action.kind === 'secondary' ? 'btn-secondary' : 'btn-primary', isDisabled ? 'disabled' : '']"
                :disabled="isDisabled" @click="emit('download')">
          {{ t(action.label) }}
        </button>
        <a class="btn btn-ghost btn-mini link-text" @click="emit('open-page', detail.url)">{{ t("网页") }}</a>
      </div>
    </div>

    <!-- §11 加载中 / §12 出错：返回条仍在，正文一行说明（都用设计稿的行内样式，无独立类） -->
    <div v-if="detail.loading" class="text-sm"
         style="padding: var(--sp-5); text-align: center; color: var(--text-muted)">
      {{ t("正在读取详情…") }}
    </div>
    <div v-else-if="detail.error" class="text-sm" style="padding: var(--sp-4); color: var(--danger)">
      {{ detail.error }}
    </div>

    <template v-else>
      <!-- E. 预览图横排：200×112 可横滚，点开灯箱看大图 -->
      <div v-if="images.length" class="flex flex-col gap-2" style="margin-bottom: var(--sp-4)">
        <div class="text-xs" style="font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--text-muted)">
          {{ t("预览图") }}
        </div>
        <div class="thumb-row">
          <div v-for="(img, index) in images" :key="index" class="thumb-cell"
               :data-thumb="thumbUrl(img)" @click="emit('lightbox', img)">
            <img v-if="imageSrc(img)" :src="imageSrc(img)" alt="" loading="lazy" decoding="async" />
            <!-- 连续 2 分钟没进展：说一句实话 + 给重试入口（占位块仍是它的直接子 div） -->
            <div v-else-if="stalled" class="flex flex-col items-center gap-1">
              <span style="font-size: var(--fs-xs); color: var(--text-muted)">{{ t("图没取回来") }}</span>
              <a :data-thumb="thumbUrl(img)" class="cursor-pointer" @click.stop="emit('retry-images')">{{ t("· 重试") }}</a>
            </div>
            <div v-else class="thumb-loading">{{ t("加载中…") }}</div>
          </div>
        </div>
      </div>

      <!-- F. 信息卡 -->
      <div class="card" style="margin-bottom: var(--sp-3)">
        <div class="card-head">{{ t("信息") }}</div>
        <div class="card-body">
          <div class="info-grid">
            <div class="info-key">{{ t("作者：") }}</div>
            <div class="info-val">{{ detail.author || "—" }}</div>
            <div class="info-key">{{ t("角色：") }}</div>
            <div class="info-val">{{ t(detail.character_zh || detail.character || "—") }}</div>
            <div class="info-key">{{ t("分类：") }}</div>
            <div class="info-val">{{ detail.category_path_zh || detail.category_path || "—" }}</div>
            <div class="info-key">{{ t("版本：") }}</div>
            <div class="info-val">{{ detail.version || "—" }}</div>
            <div class="info-key">{{ t("发布：") }}</div>
            <div class="info-val">{{ formatDay(detail.added) || "—" }}</div>
            <div class="info-key">{{ t("最近更新：") }}</div>
            <div class="info-val">{{ formatDay(detail.updated) || "—" }}</div>
            <div class="info-key">{{ t("点赞 / 浏览：") }}</div>
            <div class="info-val">{{ detail.likes }} / {{ detail.views }}</div>
            <div class="info-key">{{ t("总下载：") }}</div>
            <div class="info-val">{{ detail.downloads || "—" }}</div>
          </div>
          <!-- 许可是"元信息"不是基本信息，单独一行挂一条设计稿的分隔线 -->
          <template v-if="detail.license">
            <div class="divider"></div>
            <div class="info-val">{{ t("许可：") }}{{ detail.license }}</div>
          </template>
        </div>
      </div>

      <!-- G. 简介卡：摘要 + 正文（正文 260px 内滚） -->
      <div v-if="detail.description || detail.summary" class="card" style="margin-bottom: var(--sp-3)">
        <div class="card-head">{{ t("简介") }}</div>
        <div class="card-body">
          <div v-if="detail.summary" class="desc-summary">{{ detail.summary }}</div>
          <div v-if="detail.description" class="desc-scroll">{{ detail.description }}</div>
        </div>
      </div>

      <!-- H. 更新记录卡：左边版本 + 日期（定宽，扫得快），右边变更正文 -->
      <div v-if="(detail.updates || []).length" class="card" style="margin-bottom: var(--sp-3)">
        <div class="card-head">{{ t("更新记录") }}</div>
        <div class="card-body" style="padding: var(--sp-2) var(--sp-4)">
          <div v-for="row in detail.updates" :key="row.id" class="changelog-item">
            <div class="changelog-meta">
              <span class="changelog-ver">{{ row.version || t("更新") }}</span>
              <span class="changelog-date">{{ formatDay(row.added) }}</span>
            </div>
            <div v-if="row.text" class="changelog-body">{{ row.text }}</div>
          </div>
        </div>
      </div>

      <!-- I. 文件卡（前 8 个）：版本 / 文件名 / 大小 / 已归档 · 已扫描 -->
      <div v-if="(detail.files || []).length" class="card">
        <div class="card-head">{{ t("文件") }}</div>
        <div class="file-hint">{{ t("会自动挑作者最新版里要下的文件。") }}</div>
        <div>
          <div v-for="file in detail.files.slice(0, 8)" :key="file.id" class="file-row">
            <span v-if="file.version" class="badge badge-muted" style="flex-shrink: 0">v{{ file.version }}</span>
            <span class="file-name">{{ file.name }}</span>
            <span class="file-size">{{ formatSize(file.size) }}</span>
            <span v-if="file.archived" class="badge badge-muted" style="flex-shrink: 0">{{ t("已归档") }}</span>
            <span v-if="file.av === 'clean'" class="badge badge-success" style="flex-shrink: 0">{{ t("✓ 已扫描") }}</span>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
