// SPDX-License-Identifier: AGPL-3.0-only
// 商城页的**视图模型**：这一屏该显示什么、按什么顺序调。
//
// 分工（整洁架构）：
//   · 领域层 `domain/store` 管判断（R18 档 / 分页 / 分类计数 / 时龄 / 图该画哪一档 / 空态归类）；
//   · 本层管**时序与编排**（防抖攒批、并发与轮询、详情请求序号、滚动恢复、扫描轮询）；
//   · 视图层（StorePage + components/store/*）只吃属性、只发事件。
//
// 图片通道（2026-10-07 三轮实测定下来，别再简化）：
//   后端 `mod_store_prepare_images` 一次备好一页的图，返回本地只读服务地址；
//   `<img>` 直接指向它，WebView2 自己并发取、自己缓存 —— 只有本地服务起不来时才降级 data URI。
import { computed, nextTick, onActivated, onDeactivated, onMounted, onUnmounted, ref, watch } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { store } from "../store.js";
import { showAlert, showToast } from "../lib/dialog.js";
import {
  NSFW_MODES,
  SORTS,
  appendItems,
  asDetail,
  canDownload,
  catalogTotalOf,
  countLookupOf,
  detailImagesOf,
  detailTierOf,
  emptyKindOf,
  headAgeOf,
  indexAgeOf,
  indexButtonLabel,
  isBlurred,
  lightboxWanted,
  listCoverOf,
  missingCountOf,
  nextPageOf,
  pageQuery,
  pickPending,
  pickSettled,
  resolveNsfw,
  rowsWithCounts,
  shouldFill,
  showsR18Tag,
  stallReached,
  updateCountOf,
  updateRowsOf,
} from "../domain/store";
import type {
  AgeParts,
  NsfwMode,
  StoreCategories,
  StoreCounts,
  StoreDetail,
  StoreIndexMeta,
  StoreListItem,
  StoreListResult,
  StoreScanState,
  StoreTaskStatus,
  StoreUpdate,
} from "../domain/store";

/** 三档的 localStorage 键（config.json 才是权威，见 domain 的 resolveNsfw）。 */
const LOCAL_NSFW_KEY = "mc-store-nsfw";
/** 降级（data URI）路径用的缩略图宽度（本地服务直出时用站点原图，不重编码）。 */
const IMG_LIST = 360;
/** 后台取图的轮询节奏与"多久没进展才认输"。 */
const PENDING_POLL_MS = 600;
const PENDING_STALL_MS = 120 * 1000;
/** 灯箱 12 秒还拿不到图就说实话（有些截图根本没有大档）。 */
const LIGHTBOX_SLOW_MS = 12000;
/** 停留商城页时继续做顶部增量刷新（切走 / 在详情页时不做）。 */
const HEAD_REFRESH_MS = 60 * 1000;
/** 全量索引在建（busy）时的排队重试：6 秒一次，最多 5 次。 */
const HEAD_RETRY_MS = 6000;
const HEAD_MAX_RETRIES = 5;
/** 哨兵离视口多近就开始补页。 */
const FILL_MARGIN = 400;
/** 顶部有新增时，"用户还在顶部"的判据（滚得很下面就不打断他）。 */
const HEAD_AUTORELOAD_SCROLL_Y = 800;
/** 边打边搜的防抖：停手 300ms 才发一次（列表读的是本地索引，一次很便宜，但别每敲一个字都问）。 */
const SEARCH_DEBOUNCE_MS = 300;

/** 状态行的一段文案（tone 决定颜色，视图不再自己拼字符串）。 */
export interface StatusPart {
  text: string;
  tone?: "accent" | "danger";
  /** 粘在前一段后面（括号补充，别再插一个「·」）。 */
  glue?: boolean;
}

export function useStore() {
  // ── 列表状态 ────────────────────────────────────────────────────────────
  const items = ref<StoreListItem[]>([]);
  const page = ref(1);
  const hasMore = ref(false);
  const loading = ref(false);
  const loadingMore = ref(false);
  const total = ref(0);
  const errorText = ref("");
  const indexed = ref(false);

  // ── 筛选条件 ────────────────────────────────────────────────────────────
  const query = ref("");
  const category = ref(0);
  const character = ref("");
  const sort = ref(SORTS[0].key);

  /** R18 三档：config 优先，localStorage 回填，最后默认"模糊"。 */
  function initialNsfw(): NsfwMode {
    let local = "";
    try {
      local = String(localStorage.getItem(LOCAL_NSFW_KEY) || "");
    } catch {
      /* 隐私模式：读不到就当没有 */
    }
    const cfg = (store.state && store.state.config && store.state.config.mod_store_nsfw) || "";
    return resolveNsfw(cfg, local);
  }
  const nsfwMode = ref<NsfwMode>(initialNsfw());

  // ⚠️ 首屏那一刻 config 可能还没到（页面先挂载、get_state 后回来）：config 一到就采用它，
  //    并按新档重拉一次；否则"config 是权威"只对第二次进页面成立。
  watch(
    () => (store.state && store.state.config && store.state.config.mod_store_nsfw) || "",
    (value) => {
      const next = resolveNsfw(value, nsfwMode.value);
      if (next === nsfwMode.value) return;
      nsfwMode.value = next;
      reload();
    },
  );

  // ── 分类 / 索引元数据 ───────────────────────────────────────────────────
  const categories = ref<StoreCategories>({ roots: [], characters: [] });
  const counts = ref<StoreCounts | null>(null);
  const indexMeta = ref<StoreIndexMeta | null>(null);
  /** 已经进过下载队列的条目（按钮据此变"已加入下载"）。 */
  const queued = ref<Record<string, boolean>>({});

  // ── 详情 / 灯箱 ─────────────────────────────────────────────────────────
  const detail = ref<StoreDetail | null>(null);
  const detailLoading = ref(false);
  const lightbox = ref("");
  /** 已在本地的缩略图：大图没到之前先用它顶着（点开立刻有画面）。 */
  const lightboxFallback = ref("");
  const lightboxSlow = ref(false);
  const imagesStalled = ref(false);

  // ── 扫描 / 一键更新 ─────────────────────────────────────────────────────
  const scan = ref<StoreScanState>({ running: false, kind: "", message: "", result: {}, saved: {} });
  /** 顶部刷新的那一句话 + 它该用什么颜色（失败必须显眼，别和"新增 3 个"同色）。 */
  const headNote = ref("");
  const headTone = ref<"accent" | "danger">("accent");

  // ── 图片通道 ────────────────────────────────────────────────────────────
  const thumbBase = ref("");
  const thumbFiles = ref<Record<string, string>>({});
  /** 源 URL → data URI（仅在本地服务起不来时使用）。 */
  const fallback = ref<Record<string, string>>({});

  function imageSrc(url: string | null | undefined): string {
    const key = String(url || "");
    if (!key) return "";
    const name = thumbFiles.value[key];
    if (name && thumbBase.value) return thumbBase.value + "/" + name;
    return fallback.value[key] || "";
  }

  const listSrc = (item: StoreListItem): string => listCoverOf(item, imageSrc);

  // ── 后台取图：轮询 + 认输 ────────────────────────────────────────────────
  const pendingImages = new Set<string>();
  let pendingTimer: ReturnType<typeof setInterval> | null = null;

  function stopPending(): void {
    if (pendingTimer) clearInterval(pendingTimer);
    pendingTimer = null;
  }

  /**
   * 盯住"还没到位"的那几张，按 600ms 问后端。
   *
   * 判据是**进展**不是轮数：连续 PENDING_STALL_MS 一点进展都没有才认输，
   * 认输时**不清空**待问清单（详情页的「重试」还要拿它再问一次）。
   */
  function watchPending(urls: readonly string[]): void {
    for (const url of urls) if (url) pendingImages.add(url);
    for (const url of pickSettled(pendingImages, thumbFiles.value)) pendingImages.delete(url);
    if (pendingTimer || !pendingImages.size) return;
    imagesStalled.value = false;
    let lastCount = Object.keys(thumbFiles.value).length;
    let lastProgressAt = Date.now();
    let pendingInFlight = false;
    pendingTimer = setInterval(async () => {
      if (document.hidden || pendingInFlight) return;
      // 别的批次（比如列表滚出来的图）到位也算进展 —— 只要缓存还在长，就别急着放弃
      const count = Object.keys(thumbFiles.value).length;
      if (count !== lastCount) {
        if (count > lastCount) {
          lastProgressAt = Date.now();
          imagesStalled.value = false;
        }
        lastCount = count;
      }
      for (const url of pickSettled(pendingImages, thumbFiles.value)) pendingImages.delete(url);
      if (!pendingImages.size) {
        stopPending();
        return;
      }
      if (stallReached({ now: Date.now(), lastProgressAt, stallMs: PENDING_STALL_MS })) {
        imagesStalled.value = true;
        stopPending();
        return;
      }
      pendingInFlight = true;
      try {
        await prepareBatch(Array.from(pendingImages));
      } finally {
        pendingInFlight = false;
      }
    }, PENDING_POLL_MS);
  }

  async function prepareBatch(urls: readonly string[]): Promise<void> {
    const need = pickPending(
      (urls || []).map((url) => String(url || "").trim()).filter(Boolean),
      thumbFiles.value,
    );
    if (!need.length) return;
    try {
      const result = (await call("mod_store_prepare_images", need)) as
        | { ok?: boolean; base?: string; files?: Record<string, string>; failed?: string[]; pending?: string[] }
        | null;
      if (result && result.ok && result.base) {
        thumbBase.value = result.base;
        const merged = { ...thumbFiles.value, ...(result.files || {}) };
        for (const url of result.failed || []) delete merged[url]; // 失败的允许之后再试
        thumbFiles.value = merged;
        // 后端在**后台**下这批图（只返回"已经在本地"的那些）⇒ 没到位的过一会儿再问一次，
        // 于是图片是"下好一张显一张"，而不是等整批下完才一起出现。
        watchPending(result.pending || []);
        return;
      }
    } catch {
      /* 落到下面的降级路径 */
    }
    // 降级：一张张取 data URI（慢，但至少能看图）
    for (const url of need) {
      try {
        const result = (await call("mod_store_thumbnail", url, IMG_LIST)) as
          | { ok?: boolean; data_uri?: string }
          | null;
        if (result && result.ok && result.data_uri) {
          fallback.value = { ...fallback.value, [url]: result.data_uri };
        }
      } catch {
        /* 单张失败不影响别的 */
      }
    }
  }

  // 把 50ms 内触发的请求攒成一批再发 ⇒ 一屏图片同时起飞（一张一张发会让后端排队，观感像"往外蹦"）
  const queue = new Set<string>();
  let flushTimer: ReturnType<typeof setTimeout> | null = null;

  function queueImage(url: string | null | undefined): void {
    const key = String(url || "").trim();
    if (!key) return;
    if (thumbFiles.value[key] !== undefined || queue.has(key)) return;
    queue.add(key);
    if (flushTimer) return;
    flushTimer = setTimeout(() => {
      flushTimer = null;
      const batch = Array.from(queue);
      queue.clear();
      prepareBatch(batch);
    }, 50);
  }

  // ── 懒加载：只准备**视口内**的图 ────────────────────────────────────────
  // 这台机器到 images.gamebanana.com 实测只有约 9 KB/s：一次性全下 = 打开商城先白等一分多钟。
  let observer: IntersectionObserver | null = null;

  function ensureObserver(): IntersectionObserver {
    if (observer) return observer;
    observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          const url = entry.target.getAttribute("data-thumb");
          if (url) queueImage(url);
          observer?.unobserve(entry.target); // 每张只触发一次
        }
      },
      { rootMargin: "240px 0px" }, // 提前约一屏开始下，滚动时不至于一片空白
    );
    return observer;
  }

  async function observeThumbs(): Promise<void> {
    await nextTick();
    const watcher = ensureObserver();
    document.querySelectorAll("[data-thumb]").forEach((node) => watcher.observe(node));
  }

  // ── 无限滚动：滚到底部自动加载下一页 ────────────────────────────────────
  // ⚠️ 两条腿走路，缺一条都卡住：① observer 负责"滚到附近"；
  //    ② 每次列表变长后再**主动量一次**哨兵位置（列表短/屏幕大时 observer 不会回调）。
  const sentinel = ref<HTMLElement | null>(null);
  let sentinelObserver: IntersectionObserver | null = null;

  /** 视图用函数 ref 把哨兵节点交回来（比 ref="sentinel" 更明确：拿的是 DOM 节点）。 */
  function setSentinel(el: unknown): void {
    sentinel.value = (el as HTMLElement | null) || null;
  }

  async function fillIfNeeded(): Promise<void> {
    const top = sentinel.value ? sentinel.value.getBoundingClientRect().top : Number.POSITIVE_INFINITY;
    if (
      !shouldFillNow(top)
    ) {
      return;
    }
    await loadMore();
    await fillIfNeeded(); // 一页填不满屏幕就继续填（items 变多后自然停下）
  }

  function shouldFillNow(sentinelTop: number): boolean {
    if (!sentinel.value) return false;
    return shouldFill({
      hasMore: hasMore.value,
      busy: loading.value || loadingMore.value,
      detailOpen: !!detail.value,
      sentinelTop,
      viewportBottom: window.innerHeight,
      margin: FILL_MARGIN,
    });
  }

  function watchSentinel(): void {
    if (!sentinelObserver) {
      sentinelObserver = new IntersectionObserver(
        (entries) => {
          if (entries.some((entry) => entry.isIntersecting)) fillIfNeeded();
        },
        { rootMargin: FILL_MARGIN + "px 0px" },
      );
    }
    sentinelObserver.disconnect();
    if (sentinel.value) sentinelObserver.observe(sentinel.value);
  }

  // 列表一变长就重新盯住哨兵（详情切回来时哨兵是新渲染出来的，也得重新盯）+ 主动补填。
  // ⚠️ **必须 post-flush + 等一次 nextTick**：默认 flush='pre' 时回调在 DOM 更新**之前**跑，
  //    首屏那一刻哨兵节点还不存在（模板是 v-if），observer 会从此没盯上任何节点。
  watch(
    () => items.value.length,
    async () => {
      await nextTick();
      watchSentinel();
      await fillIfNeeded();
    },
    { flush: "post" },
  );

  // ── 列表 ────────────────────────────────────────────────────────────────
  let headReloadPending = false;

  async function loadMore(): Promise<void> {
    if (loading.value || loadingMore.value) return;
    const nextPage = nextPageOf(page.value, items.value.length);
    if (nextPage === 1) loading.value = true;
    else loadingMore.value = true;
    try {
      const result = (await call(
        "mod_store_list",
        pageQuery({
          page: nextPage,
          category: category.value,
          character: character.value,
          sort: sort.value,
          query: query.value,
          nsfw: nsfwMode.value,
        }),
      )) as StoreListResult | null;
      if (!result || result.ok === false) {
        errorText.value = (result && result.message) || t("商城数据没取到");
        if (nextPage === 1) items.value = [];
        return;
      }
      errorText.value = "";
      const rows = result.items || [];
      items.value = appendItems(items.value, rows, nextPage === 1);
      page.value = nextPage;
      total.value = Number(result.total || 0);
      hasMore.value = !!result.has_more;
      indexed.value = !!result.indexed;
      // 分类数字跟着列表走（同源）；没有就置空，避免拿上一次的旧数字硬套
      counts.value = result.counts || null;
      indexMeta.value = result.index || null;
      observeThumbs(); // 只把这一页里**进入视口**的图排进下载
    } catch (e) {
      errorText.value = String((e as Error).message || t("商城数据没取到"));
    } finally {
      loading.value = false;
      loadingMore.value = false;
      // 兜底重新盯哨兵：只靠上面的 watcher 会漏（首屏哨兵尚未渲染、或 reload 后节点被替换）
      nextTick(() => {
        watchSentinel();
      });
      if (headReloadPending) {
        headReloadPending = false;
        // 顶部刷新拿到了新条目，而这次列表是从旧索引读出来的 ⇒ 等它落地后重载一次
        loadCategories();
        reload();
      }
    }
  }

  function reload(): void {
    items.value = [];
    page.value = 1;
    hasMore.value = false;
    loadMore();
  }

  async function loadCategories(): Promise<void> {
    try {
      const result = (await call("mod_store_categories")) as
        | { ok?: boolean; roots?: StoreCategories["roots"]; characters?: StoreCategories["characters"] }
        | null;
      if (result && result.ok) {
        categories.value = { roots: result.roots || [], characters: result.characters || [] };
      }
    } catch {
      /* 分类拉不到不影响浏览 */
    }
  }

  async function prefetch(): Promise<void> {
    try {
      await call("mod_store_prefetch");
    } catch {
      /* 后台任务，失败不打扰 */
    }
  }

  // ── 筛选 ────────────────────────────────────────────────────────────────
  // 边打边搜：改动后等 SEARCH_DEBOUNCE_MS 再重拉一次（回车 / 点「搜索」是立刻搜，并取消挂起的那次）。
  let searchTimer: ReturnType<typeof setTimeout> | null = null;

  function setQuery(value: unknown): void {
    query.value = String(value == null ? "" : value);
    if (searchTimer) clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      searchTimer = null;
      reload();
    }, SEARCH_DEBOUNCE_MS);
  }

  /** 立刻按当前条件搜（回车 / 点「搜索」）：把挂起的防抖取消掉，别让同一次输入发两遍。 */
  function runSearch(): void {
    if (searchTimer) {
      clearTimeout(searchTimer);
      searchTimer = null;
    }
    reload();
  }

  /** 换排序 = 立刻重拉第一页。 */
  function setSort(value: unknown): void {
    const key = String(value || "");
    sort.value = SORTS.some((option) => option.key === key) ? key : SORTS[0].key;
    reload();
  }

  function pickCategory(id: number | string): void {
    const next = Number(id) || 0;
    category.value = category.value === next ? 0 : next;
    character.value = "";
    reload();
  }

  function pickCharacter(name: string): void {
    character.value = character.value === name ? "" : name;
    category.value = 0;
    reload();
  }

  function resetFilters(): void {
    category.value = 0;
    character.value = "";
    reload();
  }

  function clearSearch(): void {
    query.value = "";
    reload();
  }

  function setNsfw(mode: string): void {
    if (!NSFW_MODES.some((m) => m.key === mode)) return;
    nsfwMode.value = mode as NsfwMode;
    try {
      localStorage.setItem(LOCAL_NSFW_KEY, mode);
    } catch {
      /* 隐私模式 */
    }
    // 写进 config.json（失败静默，不影响本次显示）—— 下次启动 / 换数据根也记得
    call("save_config", { mod_store_nsfw: mode }).catch(() => {});
    reload();
  }

  // ── 详情（页内视图，非弹窗）─────────────────────────────────────────────
  const detailImages = computed(() => detailImagesOf(detail.value));

  // 详情那排图也走**同一条懒加载通道**（加 data-thumb 后被 observer 盯上）：
  // 每次进详情都是一次新的机会 —— 只靠 openDetail 里那一次预取，慢了/失败了就永远没有第二次机会。
  watch(
    () => (detail.value ? detail.value.id + ":" + detailImages.value.length : ""),
    async () => {
      await nextTick();
      observeThumbs();
    },
    { flush: "post" },
  );

  function retryDetailImages(): void {
    imagesStalled.value = false;
    prepareBatch(detailImages.value.map((img) => String(img.preview || img.thumb || "")));
  }

  function detailImgSrc(img: { preview?: string; thumb?: string }): string {
    return detailTierOf(img, imageSrc);
  }

  // 详情请求序号：加载期间用户点了「返回商城」/ 点了别的详情 ⇒ 旧请求作废，
  // 回来也不许把页面重新拉回详情（用户 2026-11-28：「应该保持加载但不要动页面」）。
  let detailSeq = 0;
  /** 列表的滚动位置：从详情返回时要回到进入前那里，而不是回到顶部。 */
  let listScrollY = 0;

  function restoreListScroll(): void {
    const target = listScrollY;
    if (!target) return;
    // ⚠️ 要重试几帧：列表卡片是 nextTick 之后才渲染出来的，页面高度得等它回来才够，
    //    只滚一次会停在"详情那么高"的位置（表现就是又回到顶上了）。
    let tries = 0;
    const tick = () => {
      window.scrollTo(0, target);
      if (tries++ < 4 && Math.abs(window.scrollY - target) > 2) setTimeout(tick, 50);
    };
    tick();
  }

  async function openDetail(item: StoreListItem): Promise<void> {
    const seq = ++detailSeq;
    if (!detail.value) {
      // 列表 → 详情：记住列表位置（返回时回到这里），详情本身从顶部看起
      listScrollY = window.scrollY || 0;
      window.scrollTo(0, 0);
    }
    detail.value = { ...asDetail(item), loading: true };
    detailLoading.value = true;
    // 先用列表已有的小图顶着，大图另外拉（详情要清晰，值得多等）
    prepareBatch([String(item.thumb_big || item.thumb || "")]);
    try {
      const result = (await call("mod_store_detail", item.id)) as
        | { ok?: boolean; item?: StoreDetail; message?: string }
        | null;
      if (seq !== detailSeq) return; // 期间已离开详情 / 换了详情 ⇒ 丢弃这次结果
      if (result && result.ok) {
        detail.value = { ...asDetail(item), ...result.item, loading: false };
        // 详情那排用 preview（530 档）—— 点开前也已经缓存好，别把预取浪费在缩略图上
        prepareBatch((result.item?.images || []).map((img) => String(img.preview || img.big || img.full || img.thumb || "")));
      } else {
        detail.value = {
          ...asDetail(item),
          loading: false,
          error: (result && result.message) || t("详情没取到"),
        };
      }
    } catch (e) {
      if (seq !== detailSeq) return;
      detail.value = { ...asDetail(item), loading: false, error: String((e as Error).message || t("详情没取到")) };
    } finally {
      if (seq === detailSeq) detailLoading.value = false;
    }
  }

  function closeDetail(): void {
    detailSeq++; // 作废在途的详情请求，避免加载完又弹回详情
    detail.value = null;
    closeLightbox();
    // 列表重新渲染出来 ⇒ 哨兵是新的 DOM，得重新盯上（否则从详情返回后就不再自动加载）
    nextTick(() => {
      watchSentinel();
      fillIfNeeded();
      restoreListScroll();
    });
  }

  // ── 灯箱 ────────────────────────────────────────────────────────────────
  function openLightbox(url: string | undefined, small = ""): void {
    const big = String(url || small || "");
    if (!big) return;
    lightbox.value = big;
    lightboxFallback.value = String(small || "");
    lightboxSlow.value = false;
    // 先把已经在本地的那张备好（点开立刻有画面），再去要真正的大图
    prepareBatch(lightboxWanted(big, lightboxFallback.value));
    setTimeout(() => {
      if (lightbox.value === big && !imageSrc(big) && !imageSrc(lightboxFallback.value)) {
        lightboxSlow.value = true;
      }
    }, LIGHTBOX_SLOW_MS);
  }

  function closeLightbox(): void {
    lightbox.value = "";
    lightboxFallback.value = "";
    lightboxSlow.value = false;
  }

  const lightboxSrc = computed(() => imageSrc(lightbox.value) || imageSrc(lightboxFallback.value) || "");

  // ── 下载（不跳转：进度都汇到「下载」页）────────────────────────────────
  async function download(item: StoreListItem): Promise<void> {
    const url = String(item.url || "https://gamebanana.com/mods/" + item.id);
    try {
      const result = (await call("start_mod_download", url)) as
        | { ok?: boolean; message?: string; added?: boolean; queued?: number }
        | null;
      if (!result || result.ok === false) {
        showToast(String((result && result.message) || t("没能加入下载队列")), "danger");
        return;
      }
      queued.value = { ...queued.value, [String(item.id)]: true };
      store.activeDownloads = Math.max(store.activeDownloads, 1);
      if (result.added) {
        showToast(t("已加入下载队列（共") + String(result.queued) + t("个），看「下载」页"), "success");
      } else {
        showToast(t("已在下载队列里"), "info");
      }
    } catch {
      /* call 已经弹过错误窗 */
    }
  }

  async function openPage(url: string | undefined): Promise<void> {
    if (!url) return;
    try {
      await call("open_external", String(url));
    } catch {
      /* 已经弹过 */
    }
  }

  // ── 索引更新 / 一键更新（2026-11-28 语义更正）──────────────────────────
  // 「索引更新」= 重建索引；「一键更新」= 检查已下载 Mod 有没有新版本，有就加入下载。
  let pendingUpdateAll = false;

  async function scanUpdates(): Promise<boolean> {
    try {
      const result = (await call("mod_store_check_updates")) as { ok?: boolean; message?: string } | null;
      if (!result || result.ok === false) {
        pendingUpdateAll = false; // 没启动成功 ⇒ 别让"扫完自动更新"的旗子挂着
        showAlert(t("扫描没能开始"), (result && result.message) || t("未知原因"));
        return false;
      }
      scan.value = { ...scan.value, running: true, kind: "scan", message: t("正在检查 Mod 更新…") };
      return true;
    } catch {
      pendingUpdateAll = false;
      return false;
    }
  }

  async function updateAll(auto = false): Promise<void> {
    if (!auto) {
      if (scan.value.running) {
        showToast(scan.value.kind === "index" ? t("正在刷新索引，稍等…") : t("正在检查 Mod 更新，稍等…"), "info");
        return;
      }
      pendingUpdateAll = true;
      if (await scanUpdates()) {
        showToast(t("在查新版本，有就自动加入下载。"), "info");
      }
      return;
    }
    if (!updateCount.value) {
      showToast(t("已下载 Mod 都最新"), "info");
      return;
    }
    try {
      const result = (await call("mod_store_update_all", [])) as
        | { ok?: boolean; message?: string; added?: number }
        | null;
      if (!result || result.ok === false) {
        showAlert(t("一键更新没能开始"), (result && result.message) || t("未知原因"));
        return;
      }
      showToast(t("已把") + String(result.added || 0) + t("个更新已排队，看「下载」页"), "success");
    } catch {
      /* 已经弹过 */
    }
  }

  /** 上一轮轮询时"索引任务"是否在跑 —— 用来捕捉"刚跑完"这个时刻。 */
  let indexTaskRunning = false;
  let scanPolling = false;

  async function pollScan(): Promise<void> {
    if (scanPolling) return;
    scanPolling = true;
    try {
      const result = (await call("mod_store_task_status")) as StoreTaskStatus | null;
      if (!result || result.ok === false) return;
      const wasIndexRunning = indexTaskRunning;
      const wasScanRunning = !!scan.value.running;
      indexTaskRunning = !!result.running && String(result.kind || "") === "index";
      scan.value = {
        running: !!result.running,
        kind: String(result.kind || ""),
        message: String(result.message || ""),
        result: (result.result || {}) as Record<string, unknown>,
        saved: result.scan || {},
      };
      // 「一键更新」在无扫描结果时会先发起扫描（pendingUpdateAll）⇒ 扫完自动接着更新
      if (wasScanRunning && !scan.value.running && pendingUpdateAll) {
        pendingUpdateAll = false;
        await updateAll(true);
      }
      // 索引刚建完 ⇒ **立刻重载列表与分类**，否则后台补好的新索引要等用户手动切一次分类才生效
      if (wasIndexRunning && !indexTaskRunning && !detail.value) {
        await loadCategories();
        reload();
      }
    } catch {
      /* 轮询失败忽略 */
    } finally {
      scanPolling = false;
    }
  }

  // ── 顶部增量刷新（每 60 秒一次，且只在停留商城页时）──────────────────────
  let headTimer: ReturnType<typeof setInterval> | null = null;
  let headRetryTimer: ReturnType<typeof setTimeout> | null = null;
  let headRetries = 0;

  async function refreshHead(): Promise<void> {
    try {
      const result = (await call("mod_store_head_refresh", nsfwMode.value)) as StoreListResult | null;
      if (!result) return;
      if (result.ok === false) {
        // 全量索引正在建（busy）：6 秒后再来一次，而不是干等 60 秒的定时器
        if (result.busy) {
          headRetries += 1;
          if (headRetries <= HEAD_MAX_RETRIES) {
            if (headRetryTimer) clearTimeout(headRetryTimer);
            headRetryTimer = setTimeout(() => refreshHead(), HEAD_RETRY_MS);
            headNote.value = t("正在刷新索引，稍后继续（第") + String(headRetries) + t("次等待）");
            return;
          }
          headNote.value = t("正在刷新索引，顶部检查稍后再做");
          headTone.value = "accent";
          return;
        }
        headRetries = 0;
        // 失败**必须让用户看到**：以前把失败全吞了，界面上没有任何痕迹（就像"根本没刷新"）
        headTone.value = "danger";
        headNote.value = result.unreachable
          ? t("连不上香蕉网，开加速器")
          : result.message || t("刷新失败，稍后自动再试。");
        return;
      }
      headRetries = 0;
      headTone.value = "accent";
      if (result.counts) counts.value = result.counts;
      if (result.index) indexMeta.value = result.index;
      const added = Number(result.added || 0);
      if (added > 0) {
        headNote.value = t("顶部新增") + " " + added + " " + t("个 Mod");
        // 用户就在顶部 ⇒ 顺手重载，新 Mod 直接出现在列表里；滚到很下面时不打断他
        const scrollY = window.scrollY || 0;
        if (scrollY < HEAD_AUTORELOAD_SCROLL_Y && !detail.value) {
          if (loading.value || loadingMore.value) headReloadPending = true;
          else {
            await loadCategories();
            reload();
          }
        }
      } else {
        headNote.value = "";
      }
    } catch {
      /* 顶部刷新失败不打扰：网络抖一下很常见 */
    }
  }

  /** 强制重建索引（自动刷新有 TTL，用户"那个 Mod 不见了"是当场的事，不能等一天）。 */
  async function refreshIndex(): Promise<void> {
    try {
      const result = (await call("mod_store_refresh_index")) as { ok?: boolean; message?: string } | null;
      if (!result || result.ok === false) {
        showAlert(t("索引刷新没能开始"), (result && result.message) || t("未知原因"));
        return;
      }
      // 与后端 _store_start_task 的开场白保持一致（自动刷新走同一条状态行）
      scan.value = { ...scan.value, running: true, kind: "index", message: t("正在刷新索引…") };
    } catch {
      /* call 已经弹过错误窗 */
    }
  }

  // ── 派生显示 ────────────────────────────────────────────────────────────
  const countLookup = computed(() => countLookupOf(counts.value));
  const rootRows = computed(() => rowsWithCounts(categories.value.roots, "roots", countLookup.value));
  const characterRows = computed(() =>
    rowsWithCounts(categories.value.characters, "characters", countLookup.value),
  );
  // 目录总数：「全部」那一行右侧的数字。后端 counts 缺席时用当前列表 total 兜底 ——
  // 否则演示数据 / 旧的索引快照下这行是空的（设计稿这里一定有个数）。
const catalogTotal = computed(() => catalogTotalOf(counts.value) || total.value);

  /** 时龄 → 一句话（拼的是既有词典里的键，别新增一堆碎片键）。 */
  function ageText(parts: AgeParts | null, kind: "index" | "head"): string {
    if (!parts) return "";
    if (kind === "head") {
      if (parts.unit === "now") return t("顶部已检查（刚刚）");
      if (parts.unit === "minute") return t("顶部已检查（") + String(parts.value) + t(" 分钟前）");
      return t("顶部已检查（") + String(parts.value) + t(" 小时前）");
    }
    if (parts.unit === "now") return t("刚刚更新");
    if (parts.unit === "minute") return String(parts.value) + t(" 分钟前更新");
    if (parts.unit === "hour") return String(parts.value) + t(" 小时前更新");
    return String(parts.value) + t(" 天前更新");
  }

  const headAgeText = computed(() => ageText(headAgeOf(indexMeta.value), "head"));
  const indexAgeText = computed(() => ageText(indexAgeOf(indexMeta.value), "index"));

  const updateRows = computed<StoreUpdate[]>(() => updateRowsOf(scan.value.saved));
  const updateCount = computed(() => updateCountOf(scan.value.saved));
  const missingCount = computed(() => missingCountOf(scan.value.saved));
  const indexLabel = computed(() => t(indexButtonLabel(scan.value)));
  /** 状态行的一段：文案 + 该用哪种色（分隔符由视图按"不是第一段"来加）。 */
  const statusParts = computed<StatusPart[]>(() => {
    const out: StatusPart[] = [];
    const push = (text: string, tone?: StatusPart["tone"], glue?: boolean): void => {
      const value = String(text || "").trim();
      if (value) out.push(glue ? { text: value, tone, glue: true } : { text: value, tone });
    };
    push(scan.value.message);
    if (updateCount.value) push(t("有") + " " + updateCount.value + " " + t("个可更新"));
    if (missingCount.value) push(missingCount.value + " " + t("个远端已找不到"));
    if (indexed.value) push(t("已用本地索引"));
    push(headNote.value, headTone.value);
    const meta = indexMeta.value;
    if (meta && meta.items) {
      push(t("索引") + " " + meta.items + " " + t("个"));
      if (!indexComplete.value) {
        push(t("（") + t("不完整") + " " + indexItems.value + "/" + indexTotal.value + t("）"), "danger", true);
      } else if (indexAgeText.value) {
        push(t("（") + indexAgeText.value + t("）"), undefined, true);
      }
      push(headAgeText.value, "accent");
    }
    return out;
  });
  const emptyKind = computed(() =>
    emptyKindOf({
      hasItems: items.value.length > 0,
      loading: loading.value,
      keyword: query.value,
      category: category.value,
      character: character.value,
      error: errorText.value,
    }),
  );

  // 索引完整度提示用的两个数（模板里要分开着色）
  const indexItems = computed(() => Number((indexMeta.value && indexMeta.value.items) || 0));
  const indexTotal = computed(() => Number((indexMeta.value && indexMeta.value.total) || 0));
  const indexComplete = computed(() => !!(indexMeta.value && indexMeta.value.complete));

  // ── 生命周期 ────────────────────────────────────────────────────────────
  let scanTimer: ReturnType<typeof setInterval> | null = null;
  function startStoreTimers() {
    if (!scanTimer) {
      scanTimer = setInterval(() => {
        if (!document.hidden) void pollScan();
      }, 2000);
    }
    if (!headTimer) {
      headTimer = setInterval(() => {
        if (!document.hidden && !detail.value) refreshHead();
      }, HEAD_REFRESH_MS);
    }
  }
  function stopStoreTimers() {
    if (scanTimer) {
      clearInterval(scanTimer);
      scanTimer = null;
    }
    if (headTimer) {
      clearInterval(headTimer);
      headTimer = null;
    }
  }

  onMounted(() => {
    // R18 以 config 为准（localStorage 只作回填）—— 换数据根/重启都记住
    const saved = resolveNsfw(
      (store.state && store.state.config && store.state.config.mod_store_nsfw) || "",
      nsfwMode.value,
    );
    if (saved !== nsfwMode.value) nsfwMode.value = saved;
    prefetch(); // 索引过期/残缺 ⇒ 后台全量重建（启动时已发起，这里只兜底）
    loadCategories();
    // 列表先用本地索引出（毫秒级）；**顶部增量刷新并行起**（进页面就要刷新，不是等列表读完）
    loadMore();
    refreshHead();
    pollScan();
    startStoreTimers();
  });

  onActivated(() => {
    startStoreTimers();
  });

  onDeactivated(() => {
    stopStoreTimers();
  });

  onUnmounted(() => {
    stopStoreTimers();
    if (headRetryTimer) {
      clearTimeout(headRetryTimer);
      headRetryTimer = null;
    }
    if (flushTimer) {
      clearTimeout(flushTimer);
      flushTimer = null;
    }
    if (searchTimer) {
      clearTimeout(searchTimer);
      searchTimer = null;
    }
    stopPending();
    if (observer) {
      observer.disconnect();
      observer = null;
    }
    if (sentinelObserver) {
      sentinelObserver.disconnect();
      sentinelObserver = null;
    }
  });

  return {
    // 列表
    items, page, hasMore, loading, loadingMore, total, errorText, indexed, setSentinel,
    listSrc, imageSrc, isQueuedOf: (id: string | number | undefined) => !!(id != null && queued.value[String(id)]),
    canDownload: (item: StoreListItem) => canDownload(item, !!(item && queued.value[String(item.id)])),
    // 筛选
    query, category, character, sort, nsfwMode, NSFW_MODES, SORTS,
    setQuery, setSort, runSearch, pickCategory, pickCharacter, resetFilters, clearSearch, setNsfw, reload,
    // 分类
    categories, rootRows, characterRows, catalogTotal, counts,
    // 状态
    scan, statusParts,
    headNote, headAgeText, indexAgeText, indexLabel, updateRows, updateCount, missingCount,
    emptyKind,
    // 详情 / 灯箱
    detail, detailImages, detailImgSrc, openDetail, closeDetail, retryDetailImages, imagesStalled,
    lightbox, lightboxSrc, lightboxSlow, openLightbox, closeLightbox,
    // 动作
    download, openPage, refreshIndex, updateAll, loadMore,
    // 判定给模板用的两个小问句
    isBlurred: (item: StoreListItem) => isBlurred(item, nsfwMode.value),
    showsR18Tag: (item: StoreListItem) => showsR18Tag(item, nsfwMode.value),
  };
}
