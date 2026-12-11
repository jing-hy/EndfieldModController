<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Mod 商城页（2026-10-07 新增，2026-12-11 按第一基准页重做）。
//
// 用户原话（2026-10-07 两轮）：「可以看看 jasm 是怎么做的，然后匹配现在 emc 的 ui 和接入下载功能」
// 「mod 批量扫描、一键更新」「看商城不用下一个就跳转一次，但是要有动态」
// 「显示详情可以不要用弹窗，直接在页面显示」「搜索输入框太长」「r18 应该是显示、模糊、隐藏三档」。
// ⇒ 排布照 JASM（左侧分类栏 + 右侧网格 + 页内详情），样式一律用 EMC 自己的令牌与组件。
//
// 分层：本文件只装配模板（吃属性、发事件）；
// 该显示什么、按什么顺序调（轮询 / 攒批 / 恢复滚动）在 viewmodels/useStore；
// 筛/排/格式化/图片该画哪一档在 domain/store（纯函数，有用例）。
import { t } from "../lib/i18n.js";
import { Library } from "lucide-vue-next";
import { detailThumbUrlOf, fileSizeLabel, formatDay, lightboxBigOf } from "../domain/store";
import Btn from "../components/ui/Btn.vue";
import Card from "../components/ui/Card.vue";
import StoreDetailView from "../components/store/StoreDetailView.vue";
import StoreLightbox from "../components/store/StoreLightbox.vue";
import StoreRail from "../components/store/StoreRail.vue";
import StoreTile from "../components/store/StoreTile.vue";
import StoreToolbar from "../components/store/StoreToolbar.vue";
import { useStore } from "../viewmodels/useStore";

const vm = useStore();

const {
  // 列表
  items, hasMore, loading, loadingMore, total, errorText, listSrc, setSentinel,
  // 筛选
  query, category, character, sort, nsfwMode, NSFW_MODES, SORTS,
  pickCategory, pickCharacter, resetFilters, clearSearch, setNsfw, reload, setQuery, setSort, runSearch,
  // 分类
  rootRows, characterRows, catalogTotal,
  // 状态
  scan, statusParts, indexLabel, updateCount, emptyKind,
  // 详情 / 灯箱
  detail, detailImages, detailImgSrc, openDetail, closeDetail, retryDetailImages, imagesStalled,
  lightbox, lightboxSrc, lightboxSlow, openLightbox, closeLightbox,
  // 动作
  download, openPage, refreshIndex, updateAll,
  // 小问句
  isBlurred, showsR18Tag, isQueuedOf, canDownload,
} = vm;
</script>

<template>
  <div class="space-y-4">
    <!-- ══════════ 详情（页内视图，不用弹窗）══════════ -->
    <StoreDetailView
      v-if="detail"
      :detail="detail"
      :images="detailImages"
      :image-src="detailImgSrc"
      :thumb-url="detailThumbUrlOf"
      :stalled="imagesStalled"
      :queued="isQueuedOf(detail.id)"
      :downloadable="canDownload(detail)"
      :format-day="formatDay"
      :format-size="fileSizeLabel"
      @back="closeDetail"
      @download="download(detail)"
      @open-page="openPage"
      @lightbox="(img) => openLightbox(lightboxBigOf(img), String(img.preview || img.thumb || ''))"
      @retry-images="retryDetailImages"
    />

    <!-- ══════════ 列表视图（左侧分类栏 + 右侧网格）══════════ -->
    <template v-else>
      <!-- id 是引导第 2 步的落点，也是自动化找"商城那张卡"的锚点：改名即打回 -->
      <Card id="store-browse-box" :title="t('Mod 商城')">
        <template #badge>
          <span class="store-card-badge">
            {{ t("香蕉网 · 终末地") }}{{ total ? " · " + total + " " + t("个 Mod") : "" }}
          </span>
        </template>

        <StoreToolbar
          :query="query"
          :sort="sort"
          :nsfw="nsfwMode"
          :sorts="SORTS"
          :nsfw-modes="NSFW_MODES"
          :scanning="scan.running"
          :index-label="indexLabel"
          :update-count="updateCount"
          @update:query="setQuery"
          @search="runSearch"
          @sort="setSort"
          @nsfw="setNsfw"
          @refresh-index="refreshIndex"
          @update-all="updateAll()"
        />

        <!-- 索引状态**必须说清楚**：条数 / 多久以前 / 完整不完整 / 这次顶部刷没刷成功 ——
             「数字对不上」「Mod 消失了」时，用户看这一行就能判断是不是索引的问题。
             段与段之间的分隔符由这里加（第一段前面不加，否则行首会挂一个孤零零的「·」）。 -->
        <div v-if="statusParts.length" class="text-xs mt-2 store-status">
          <template v-for="(part, index) in statusParts" :key="index">
            <span v-if="index > 0 && !part.glue" class="store-status-sep">·</span>
            <span :class="{ 'store-status-accent': part.tone === 'accent', 'store-status-danger': part.tone === 'danger' }">{{ part.text }}</span>
          </template>
          <a class="store-status-link" :class="{ 'is-disabled': scan.running }" @click="refreshIndex">
            {{ t("刷新索引") }}
          </a>
        </div>
      </Card>

      <!-- 出错时整块换成一张"危险底色"的卡：标题 + 后端原话 + 排查提示 + 重试。
           不要只用一行红字贴在卡片里 —— 那与"空态"看起来没区别。 -->
      <div v-if="errorText" class="store-error-card">
        <div class="store-error-title">{{ t("商城数据没取到") }}</div>
        <div class="store-error-body">{{ errorText }}</div>
        <div class="store-error-hint">
          {{ t("先用浏览器确认能不能打开 gamebanana.com；直连不通就开一下加速器/VPN 再点重试。") }}
        </div>
        <div class="store-error-actions"><Btn variant="primary" @click="reload">{{ t("重试") }}</Btn></div>
      </div>

      <div class="store-cols">
        <!-- 左：分类 + 角色（JASM 也是这个排布；EMC 里用现有 Card） -->
        <Card :title="t('分类')" class="store-rail-card">
          <StoreRail
            :total="catalogTotal"
            :roots="rootRows"
            :characters="characterRows"
            :category="category"
            :character="character"
            @pick-all="resetFilters"
            @pick-category="pickCategory"
            @pick-character="pickCharacter"
          />
        </Card>

        <!-- 右：网格 / 空态 -->
        <div class="store-main">
          <div v-if="items.length" class="store-grid">
            <StoreTile
              v-for="item in items"
              :key="item.id"
              :item="item"
              :cover="listSrc(item)"
              :blur="isBlurred(item)"
              :r18-tag="showsR18Tag(item)"
              :queued="isQueuedOf(item.id)"
              :downloadable="canDownload(item)"
              @open="openDetail(item)"
              @download="download(item)"
            />
          </div>

          <!-- 空态分五种：还在读 / 搜索没匹配 / 筛选没匹配 / 目录真的空 / 列表出错
               （混用会让人以为 Mod 丢了；出错时动作只留错误卡上那一个「重试」） -->
          <Card v-else>
            <div class="empty-state">
              <Library v-if="emptyKind !== 'error'" :size="30" class="empty-icon" />
              <template v-if="emptyKind === 'error'">
                <div class="empty-title">{{ t("列表没读到") }}</div>
                <div class="empty-desc">{{ t("按上面的提示重试一次；要是浏览器也打不开，就开一下加速器/VPN。") }}</div>
              </template>
              <template v-else-if="emptyKind === 'loading'">
                <div class="empty-title">{{ t("正在读取商城列表…") }}</div>
                <div class="empty-desc">{{ t("列表读完后会自动出现（首次进商城要读一遍本地索引）。") }}</div>
              </template>
              <template v-else-if="emptyKind === 'search'">
                <div class="empty-title">{{ t("没有匹配的 Mod") }}</div>
                <div class="empty-desc">
                  {{ t("当前搜索「") }}{{ query }}{{ t("」没有结果。换个关键字，或者清空搜索框看全部。") }}
                </div>
                <div class="store-empty-action"><Btn size="sm" @click="clearSearch">{{ t("清空搜索") }}</Btn></div>
              </template>
              <template v-else-if="emptyKind === 'filter'">
                <div class="empty-title">{{ t("这个分类下还没有 Mod") }}</div>
                <div class="empty-desc">{{ t("换一个分类或角色看看，也可以回到「全部」。") }}</div>
                <div class="store-empty-action"><Btn size="sm" @click="resetFilters">{{ t("回到全部") }}</Btn></div>
              </template>
              <template v-else>
                <div class="empty-title">{{ t("商城还没读到内容") }}</div>
                <div class="empty-desc">
                  {{ t("先用浏览器确认能不能打开 gamebanana.com；直连不通就开一下加速器/VPN，再点下面的按钮。") }}
                </div>
                <div class="store-empty-action">
                  <Btn size="sm" :disabled="scan.running" @click="refreshIndex">{{ t("刷新索引") }}</Btn>
                </div>
              </template>
            </div>
          </Card>

          <!-- 哨兵：滚到这儿自动加载下一页（用户 2026-10-07：「划到最下面自动往下加载，而不是靠我手点」） -->
          <div v-if="items.length" :ref="setSentinel" class="store-sentinel">
            <span v-if="loadingMore" class="store-sentinel-text">{{ t("正在加载更多…") }}</span>
            <span v-else-if="!hasMore" class="store-sentinel-text">
              {{ t("已经到底了") }}{{ t("（") }}{{ t("共") }} {{ items.length }} {{ t("个") }}{{ t("）") }}
            </span>
            <span v-else class="store-sentinel-text">{{ t("往下滑自动加载") }}</span>
          </div>
          <div v-else-if="loading" class="store-sentinel">
            <span class="store-sentinel-text">{{ t("正在加载更多…") }}</span>
          </div>
        </div>
      </div>
    </template>

    <StoreLightbox v-if="lightbox" :src="lightboxSrc" :slow="lightboxSlow" @close="closeLightbox" />
  </div>
</template>

<style scoped>
.store-card-badge {
  font-size: var(--fs-xs);
  color: var(--text-muted);
}
/* 状态行是这张卡的"页脚条"：与工具栏之间用一条分隔线断开（与设计稿 .status-row 一致） */
.store-status {
  color: var(--text-muted);
  line-height: 1.7;
  margin-top: var(--sp-2);
  padding-top: var(--sp-2);
  border-top: 1px solid var(--border);
}
.store-status-sep {
  margin: 0 var(--sp-1);
  opacity: 0.6;
}
.store-status-accent {
  color: var(--accent);
}
.store-status-danger {
  color: var(--danger);
}
.store-status-link {
  margin-left: var(--sp-2);
  padding-left: var(--sp-2);
  border-left: 1px solid var(--border);
  color: var(--accent);
  cursor: pointer;
}
.store-status-link:hover {
  color: var(--accent-hover);
  text-decoration: underline;
  text-underline-offset: 2px;
}
.store-status-link.is-disabled {
  opacity: 0.4;
  pointer-events: none;
}
/* 错误卡：危险色描边 + 极淡危险底（设计稿 .error-card），一眼能与空态分开 */
.store-error-card {
  display: flex;
  flex-direction: column;
  gap: var(--sp-2);
  padding: var(--sp-4) var(--sp-5);
  border: 1px solid color-mix(in srgb, var(--danger) 35%, var(--border));
  border-radius: var(--r-lg);
  background: color-mix(in srgb, var(--danger) 6%, var(--surface));
}
.store-error-title {
  font-size: var(--fs-md);
  font-weight: 700;
  color: var(--danger);
}
.store-error-body {
  font-size: var(--fs-base);
  color: var(--text);
  line-height: 1.6;
}
.store-error-hint {
  font-size: var(--fs-sm);
  color: var(--text-muted);
  line-height: 1.5;
}
.store-error-actions {
  display: flex;
  gap: var(--sp-2);
  margin-top: var(--sp-1);
}
.store-cols {
  display: flex;
  gap: var(--sp-4);
  align-items: flex-start;
}
.store-rail-card {
  width: 198px;
  flex: none;
}
.store-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--sp-3);
}
.store-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: var(--sp-3);
}
.store-empty-action {
  margin-top: var(--sp-1);
}
/* 哨兵行是内容区的收尾条（设计稿 .sentinel-row）：一条细线 + 居中一句 */
.store-sentinel {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  padding: var(--sp-3) var(--sp-4);
  border-top: 1px solid var(--border);
}
.store-sentinel-text {
  font-size: var(--fs-xs);
  color: var(--text-muted);
  letter-spacing: 0.02em;
}
</style>
