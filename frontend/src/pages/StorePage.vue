<!-- SPDX-License-Identifier: AGPL-3.0-only -->
<script setup>
// Mod 商城页（2026-10-07 新增，2026-12-11 第一基准页，2026-12-12 严格照设计稿返工）。
//
// 用户原话（2026-10-07 两轮）：「可以看看 jasm 是怎么做的，然后匹配现在 emc 的 ui 和接入下载功能」
// 「mod 批量扫描、一键更新」「看商城不用下一个就跳转一次，但是要有动态」
// 「显示详情可以不要用弹窗，直接在页面显示」「搜索输入框太长」「r18 应该是显示、模糊、隐藏三档」。
//
// ⚠️ 视觉与结构以 design-ref/pages/store/preview.html 为准，类名一个都别自己发明：
//    样式整份在 styles/pages/store.css（= 设计稿 components.css），这里只负责接线。
// 分层：本文件只装配模板（吃属性、发事件）；
// 该显示什么、按什么顺序调（轮询 / 攒批 / 恢复滚动）在 viewmodels/useStore；
// 筛/排/格式化/图片该画哪一档在 domain/store（纯函数，有用例）。
import { t } from "../lib/i18n.js";
import { Library, LayoutList, Search } from "lucide-vue-next";
import { detailThumbUrlOf, fileSizeLabel, formatDay, lightboxBigOf } from "../domain/store";
import StoreDetailView from "../components/store/StoreDetailView.vue";
import StoreLightbox from "../components/store/StoreLightbox.vue";
import StoreRail from "../components/store/StoreRail.vue";
import StoreTile from "../components/store/StoreTile.vue";
import StoreToolbar from "../components/store/StoreToolbar.vue";
import { useStore } from "../viewmodels/useStore";

const vm = useStore();

const {
  // 列表
  items, hasMore, loading, loadingMore, total, errorText, setSentinel,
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
  listSrc,
} = vm;
</script>

<template>
  <div class="space-y-4" data-page="store">
    <!-- ══════════ 详情（页内视图，不是弹窗）══════════ -->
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

    <!-- ══════════ 列表视图（左分类栏 + 右网格）══════════ -->
    <template v-else>
      <!-- A. 商城大卡（设计稿 §1）。id 是引导第 2 步的落点，也是自动化找"商城那张卡"的锚点：改名即打回。
           ⚠️ 这张卡里**最后两个 button 必须是「索引更新 / 一键更新」**（用例按位置取）；
           分类栏因此放在卡外（设计稿把两栏并进同一面板，但契约优先，见 design-ref README §6）。 -->
      <section id="store-browse-box" class="card">
        <div class="card-head">
          {{ t("Mod 商城") }}
          <span class="card-badge ml-auto">
            {{ t("香蕉网 · 终末地") }}{{ total ? " · " + total + " " + t("个 Mod") : "" }}
          </span>
        </div>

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

        <!-- A2. 状态行（SPEC 契约：.text-xs.mt-2）—— 索引必须说清楚：条数 / 多久以前 /
             完整不完整 / 这次顶部刷没刷成功。「数字对不上」「Mod 消失了」时用户看这一行就能判断。
             段与段之间的「·」由这里加（第一段前面不加，否则行首会挂一个孤零零的点）。 -->
        <div v-if="statusParts.length" class="status-row text-xs mt-2">
          <template v-for="(part, index) in statusParts" :key="index">
            <span v-if="index > 0 && !part.glue" class="sep">·</span>
            <span :class="{ accent: part.tone === 'accent', danger: part.tone === 'danger' }">{{ part.text }}</span>
          </template>
          <a class="link" @click="scan.running ? null : refreshIndex()">{{ t("刷新索引") }}</a>
        </div>

        <!-- C. 两栏（左 198px 分类栏 + 右自适应网格）
             ⚠️ 设计稿 §1：两栏与卡头 / 工具栏 / 状态行在**同一张商城面板**里，分类栏不是独立卡片。 -->
      <div class="store-layout">
        <!-- C1. 分类栏：角色小节跟着窗口高度滚（SPEC：「可滚动，max-height 随窗口」）。
             设计稿把高度交给外层容器，落地这里用行内 max-height 给同样的效果，
             不为它单造一个类名（见 design-ref README §6）。 -->
        <StoreRail
          style="max-height: max(420px, calc(100vh - 320px))"
          :total="catalogTotal"
          :roots="rootRows"
          :characters="characterRows"
          :category="category"
          :character="character"
          @pick-all="resetFilters"
          @pick-category="pickCategory"
          @pick-character="pickCharacter"
        />

        <!-- C2. 内容区（三态：网格 / 首屏加载 / 空态；出错只留错误卡上的「重试」） -->
        <div class="content-area">
          <!-- B. 错误卡（设计稿 §6）：危险描边 + 后端原话 + 排查提示 + 重试。
               放在内容区里替换网格 —— 不要在外面另起一张卡，那样和"空态"看起来没区别。 -->
          <div v-if="errorText" class="error-card">
            <div class="error-title">{{ t("商城数据没取到") }}</div>
            <div class="error-body">{{ errorText }}</div>
            <div class="error-hint">
              {{ t("先用浏览器确认能不能打开 gamebanana.com；直连不通就开一下加速器/VPN 再点重试。") }}
            </div>
            <div class="error-actions">
              <button class="btn btn-primary btn-sm" @click="reload">{{ t("重试") }}</button>
            </div>
          </div>

          <div v-else-if="items.length" class="tile-grid">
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

          <!-- 首屏加载（设计稿 §2）：还没有任何条目 + 列表还在飞 -->
          <div v-else-if="emptyKind === 'loading'" class="card">
            <div class="loading-state">
              <div class="loading-icon"></div>
              <div class="loading-title">{{ t("正在读取商城列表…") }}</div>
              <div class="loading-hint">{{ t("列表出来后自动出现") }}</div>
            </div>
          </div>

          <!-- 空态三型（设计稿 §3）：搜索没匹配 / 筛选没匹配 / 目录真的空
               （出错时内容区留空 —— 上面那张错误卡已经给了「重试」，别再塞第二个主意） -->
          <div v-else-if="emptyKind === 'search' || emptyKind === 'filter' || emptyKind === 'vacuum'" class="card">
            <div class="empty-state">
              <Search v-if="emptyKind === 'search'" class="empty-icon" />
              <LayoutList v-else-if="emptyKind === 'filter'" class="empty-icon" />
              <Library v-else class="empty-icon" />
              <template v-if="emptyKind === 'search'">
                <div class="empty-title">{{ t("没有匹配的 Mod") }}</div>
                <div class="empty-desc">
                  {{ t("当前搜索「") }}{{ query }}{{ t("」没有结果。换个关键字，或者清空搜索框看全部。") }}
                </div>
                <div class="empty-action">
                  <button class="btn btn-secondary btn-sm" @click="clearSearch">{{ t("清空搜索") }}</button>
                </div>
              </template>
              <template v-else-if="emptyKind === 'filter'">
                <div class="empty-title">{{ t("这个分类下还没有 Mod") }}</div>
                <div class="empty-desc">{{ t("换一个分类或角色看看，也可以回到「全部」。") }}</div>
                <div class="empty-action">
                  <button class="btn btn-secondary btn-sm" @click="resetFilters">{{ t("回到全部") }}</button>
                </div>
              </template>
              <template v-else>
                <div class="empty-title">{{ t("商城还没读到内容") }}</div>
                <div class="empty-desc">
                  {{ t("先用浏览器确认能不能打开 gamebanana.com；直连不通就开一下加速器/VPN，再点下面的按钮。") }}
                </div>
                <div class="empty-action">
                  <button class="btn btn-primary btn-sm" :disabled="scan.running" @click="refreshIndex">
                    {{ t("刷新索引") }}
                  </button>
                </div>
              </template>
            </div>
          </div>

          <!-- 哨兵行（设计稿 §9 底部）：滚到这儿自动加载下一页
               （用户 2026-10-07：「划到最下面自动往下加载，而不是靠我手点」） -->
          <div v-if="items.length" :ref="setSentinel" class="sentinel-row">
            <span class="text-muted text-xs">
              <template v-if="loadingMore">{{ t("正在加载更多…") }}</template>
              <template v-else-if="!hasMore">
                {{ t("已经到底了") }}{{ t("（") }}{{ t("共") }} {{ items.length }} {{ t("个") }}{{ t("）") }}
              </template>
              <template v-else>{{ t("往下滑自动加载") }}</template>
            </span>
          </div>
          <div v-else-if="loading" class="sentinel-row">
            <span class="text-muted text-xs">{{ t("正在加载更多…") }}</span>
          </div>
        </div>
      </div>
      </section>
    </template>

    <!-- J. 灯箱 -->
    <StoreLightbox v-if="lightbox" :src="lightboxSrc" :slow="lightboxSlow" @close="closeLightbox" />
  </div>
</template>

<style src="../styles/pages/store.css"></style>
