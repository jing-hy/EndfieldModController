// SPDX-License-Identifier: AGPL-3.0-only
// 商城页的**判断**（纯函数）：R18 档、分页与补页、分类计数、时龄、图片档位、空态归类。
//
// 分工（整洁架构）：
//   · 本文件只做判断，不认识 Vue、不认识桥接、不认识弹窗（eslint 守着）；
//   · 视图模型 `viewmodels/useStore` 管时序（防抖 / 并发上限 / 轮询 / 滚动恢复）；
//   · 视图（StorePage + components/store/*）只吃属性、只发事件。
//
// ⚠️ 与后端的分工：后端决定"有哪些 Mod、怎么排序、索引多旧"；前端只决定
// "这一屏显示哪些、图该用哪一档、数字该跟着谁走"。
import { humanSize } from "./format";

/** R18 三档（照 JASM 的 Show / Blur / Hide，默认模糊）。 */
export type NsfwMode = "show" | "blur" | "hide";

export interface NsfwOption {
  key: NsfwMode;
  /** 中文原文即 i18n key（显示时走 t()）。 */
  label: string;
}

export const NSFW_MODES: readonly NsfwOption[] = [
  { key: "show", label: "显示" },
  { key: "blur", label: "模糊" },
  { key: "hide", label: "隐藏" },
];

/** 默认档：模糊（三档里"能看到有这个东西，但得点进去"）。 */
export const DEFAULT_NSFW: NsfwMode = "blur";

/** 一页多少条（后端分页单位）。 */
export const PAGE_SIZE = 24;

export interface SortOption {
  key: string;
  label: string;
}

export const SORTS: readonly SortOption[] = [
  { key: "updated", label: "最近更新" },
  { key: "added", label: "最新发布" },
  { key: "likes", label: "最多点赞" },
  { key: "views", label: "最多浏览" },
];

// ── 数据形状（后端 mod_store_* 的返回；只收界面真正读的字段）──────────────────

export interface StoreImage {
  thumb?: string;
  preview?: string;
  big?: string;
  full?: string;
  [extra: string]: unknown;
}

export interface StoreFile {
  id?: string | number;
  name?: string;
  size?: number;
  version?: string;
  archived?: boolean;
  av?: string;
  [extra: string]: unknown;
}

export interface StoreUpdate {
  id?: string | number;
  version?: string;
  added?: number;
  text?: string;
  [extra: string]: unknown;
}

/** 列表里的一条（`mod_store_list` 的 items[]）。 */
export interface StoreListItem {
  id: string | number;
  name?: string;
  author?: string;
  thumb?: string;
  thumb_big?: string;
  thumb_tiny?: string;
  has_files?: boolean;
  likes?: number;
  views?: number;
  nsfw?: boolean;
  installed?: boolean;
  update_available?: boolean;
  version?: string;
  character?: string;
  character_zh?: string;
  root_category?: string;
  root_category_zh?: string;
  url?: string;
  [extra: string]: unknown;
}

/** 详情（`mod_store_detail` 的 item）。 */
export interface StoreDetail extends StoreListItem {
  images?: StoreImage[];
  files?: StoreFile[];
  updates?: StoreUpdate[];
  description?: string;
  summary?: string;
  license?: string;
  downloads?: number;
  added?: number;
  updated?: number;
  category_path?: string;
  category_path_zh?: string;
  /** 界面自己挂的两个标记（后端不返回）。 */
  loading?: boolean;
  error?: string;
}

/** 分类栏一行（根分类 / 角色）。 */
export interface StoreCategoryRow {
  id: string | number;
  name: string;
  name_zh?: string;
  count?: number;
  [extra: string]: unknown;
}

export interface StoreCategories {
  roots: StoreCategoryRow[];
  characters: StoreCategoryRow[];
}

/** 「标签上的数」的来源（与列表同源，见下面 countLookupOf 的说明）。 */
export interface StoreCounts {
  total?: number;
  roots?: Record<string, number>;
  characters?: Record<string, number>;
}

/** 索引元数据（`result.index` / `mod_store_head_refresh` 的 index）。 */
export interface StoreIndexMeta {
  items?: number;
  total?: number;
  complete?: boolean;
  age?: number;
  head_at?: number;
  head_age?: number;
  fetched_at?: number;
  [extra: string]: unknown;
}

/** `mod_store_list` / `mod_store_head_refresh` 的返回。 */
export interface StoreListResult {
  ok?: boolean;
  items?: StoreListItem[];
  total?: number;
  has_more?: boolean;
  indexed?: boolean;
  counts?: StoreCounts;
  index?: StoreIndexMeta;
  message?: string;
  /** `mod_store_head_refresh` 专用。 */
  added?: number;
  busy?: boolean;
  unreachable?: boolean;
}

/** 扫描/索引任务留下的结果（`mod_store_task_status` 的 scan）。 */
export interface StoreScanSaved {
  updates?: StoreUpdate[];
  missing?: unknown[];
  [extra: string]: unknown;
}

export interface StoreScanState {
  running: boolean;
  kind: string;
  message: string;
  result: Record<string, unknown>;
  saved: StoreScanSaved;
}

export interface StoreTaskStatus {
  ok?: boolean;
  running?: boolean;
  kind?: string;
  message?: string;
  result?: Record<string, unknown>;
  scan?: StoreScanSaved;
}

/** `mod_store_list` 的入参。 */
export interface StoreListQuery {
  page: number;
  per_page: number;
  category: number;
  character: string;
  sort: string;
  query: string;
  nsfw: NsfwMode;
}

// ── R18 三档 ────────────────────────────────────────────────────────────────

/** 一个值是不是合法档位（合法就返回它，否则 null）。 */
export function parseNsfw(value: unknown): NsfwMode | null {
  const text = String(value == null ? "" : value);
  for (const mode of NSFW_MODES) if (mode.key === text) return mode.key;
  return null;
}

/**
 * 首屏该用哪一档。
 *
 * config.json 是**权威**（重启 / 换数据根都跟着走），localStorage 只做回填
 * （用户 2026-11-28 要求"三档要记住"）。两个都不合法才回默认"模糊"。
 */
export function resolveNsfw(configValue: unknown, storedValue: unknown): NsfwMode {
  return parseNsfw(configValue) || parseNsfw(storedValue) || DEFAULT_NSFW;
}

/** 这张封面要不要打码（模糊档 + 有 R18 标记）。 */
export function isBlurred(item: StoreListItem | null | undefined, mode: NsfwMode): boolean {
  return !!(item && item.nsfw) && mode === "blur";
}

/** 要不要在封面上盖一个实心 R18 标签（显示档才盖；模糊档由覆盖层说明，隐藏档不该出现在列表里）。 */
export function showsR18Tag(item: StoreListItem | null | undefined, mode: NsfwMode): boolean {
  return !!(item && item.nsfw) && mode === "show";
}

// ── 列表 / 分页 ─────────────────────────────────────────────────────────────

/** 组一份 `mod_store_list` 入参（空关键字不发 query，免得后端把空串当条件）。 */
export function pageQuery(input: {
  page: number;
  category?: number;
  character?: string;
  sort?: string;
  query?: string;
  nsfw: NsfwMode;
}): StoreListQuery {
  return {
    page: Math.max(1, Math.floor(Number(input.page) || 1)),
    per_page: PAGE_SIZE,
    category: Number(input.category) || 0,
    character: String(input.character || ""),
    sort: String(input.sort || SORTS[0].key),
    query: String(input.query || "").trim(),
    nsfw: input.nsfw,
  };
}

/** 下一页是第几页：还没条目时一律从第 1 页开始（重置列表的语义）。 */
export function nextPageOf(currentPage: number, loaded: number): number {
  return loaded ? Math.max(1, Number(currentPage) || 1) + 1 : 1;
}

/** 把新一页拼进已有列表（第一页 = 替换）。 */
export function appendItems<T>(prev: readonly T[], rows: readonly T[], isFirstPage: boolean): T[] {
  return isFirstPage ? rows.slice() : prev.concat(rows);
}

/** 还有没有下一页。 */
export function hasMoreOf(result: StoreListResult | null | undefined): boolean {
  return !!(result && result.has_more);
}

/**
 * 要不要"主动补一页"。
 *
 * 用户 2026-10-07：「划到最下面自动往下加载」。光靠 IntersectionObserver 不够：
 * 列表短 / 屏幕大时哨兵一直待在视口里，observer 只在"进出视口"时回调 ⇒ 会停在第二页。
 * 所以每次列表变长后再**主动量一次**哨兵位置。
 */
export function shouldFill(input: {
  hasMore: boolean;
  busy: boolean;
  detailOpen: boolean;
  sentinelTop: number;
  viewportBottom: number;
  margin?: number;
}): boolean {
  if (!input.hasMore || input.busy || input.detailOpen) return false;
  const margin = input.margin == null ? 400 : input.margin;
  return input.sentinelTop <= input.viewportBottom + margin;
}

// ── 分类栏上的数字 ──────────────────────────────────────────────────────────

/**
 * 分类/角色条目数**从列表用的那份本地索引里数出来**（跟着 `mod_store_list` 一起来）。
 *
 * 用户 2026-11-07 实测：「mod 商城分类显示的数字和右上角不符」「前一小时还在的 mod 现在消失了」——
 * 根因是数字取站点分类接口（分类树缓存 7 天）、列表取本地索引（缓存 1 天、刷新失败还会更旧），
 * 两个来源各说各话。判据：**标签上的数 == 点进去看到的条数**。
 */
export function countLookupOf(counts: StoreCounts | null | undefined): {
  roots: Record<string, number>;
  characters: Record<string, number>;
} | null {
  if (!counts) return null;
  const lower = (source: Record<string, number> | undefined): Record<string, number> => {
    const out: Record<string, number> = {};
    for (const [name, value] of Object.entries(source || {})) {
      out[String(name || "").trim().toLowerCase()] = Number(value) || 0;
    }
    return out;
  };
  return { roots: lower(counts.roots), characters: lower(counts.characters) };
}

/** 给分类栏每一行挂上"与列表同源"的条数（没有索引计数时才退回站点自报的 count）。 */
export function rowsWithCounts(
  rows: readonly StoreCategoryRow[] | null | undefined,
  kind: "roots" | "characters",
  lookup: ReturnType<typeof countLookupOf>,
): StoreCategoryRow[] {
  return (rows || []).map((row) => {
    const key = String(row.name || "").trim().toLowerCase();
    const counted = lookup ? lookup[kind][key] || 0 : Number(row.count) || 0;
    return { ...row, count: counted };
  });
}

/** 目录总数（"全部"那一行右侧的数字）。 */
export function catalogTotalOf(counts: StoreCounts | null | undefined): number {
  return counts ? Number(counts.total || 0) : 0;
}

// ── 时龄（"x 分钟前更新"）──────────────────────────────────────────────────

export interface AgeParts {
  unit: "now" | "minute" | "hour" | "day";
  value: number;
}

const DEFAULT_AGE_THRESHOLDS = { now: 90, hour: 3600, day: 86400 };

/** 秒数 → 时龄的"单位 + 数值"（文案由视图模型用 t() 拼，纯函数不碰 i18n）。 */
export function ageOf(seconds: unknown, thresholds?: { now?: number; hour?: number; day?: number }): AgeParts | null {
  const value = Number(seconds);
  if (!value || !Number.isFinite(value) || value <= 0) return null;
  const limits = { ...DEFAULT_AGE_THRESHOLDS, ...(thresholds || {}) };
  if (value < limits.now) return { unit: "now", value: 0 };
  if (value < limits.hour) return { unit: "minute", value: Math.floor(value / 60) };
  if (value < limits.day) return { unit: "hour", value: Math.floor(value / 3600) };
  return { unit: "day", value: Math.floor(value / 86400) };
}

/** 索引自身的时龄（`indexMeta.age`）：两分钟内算"刚刚更新"。 */
export function indexAgeOf(meta: StoreIndexMeta | null | undefined): AgeParts | null {
  return ageOf(meta && meta.age, { now: 120 });
}

/** 顶部增量检查的时龄（`indexMeta.head_age`）：只到"小时前"这一档，没有 head_at 就不说。 */
export function headAgeOf(meta: StoreIndexMeta | null | undefined): AgeParts | null {
  if (!meta || !meta.head_at) return null;
  return ageOf(meta.head_age, { day: Number.POSITIVE_INFINITY });
}

// ── 图片 ────────────────────────────────────────────────────────────────────

/** 一张图在界面上到底画哪个 URL（本地只读服务直出优先，其次降级 data URI）。 */
export function imageSrcOf(
  url: string | null | undefined,
  files: Record<string, string>,
  base: string,
): string {
  const key = String(url || "");
  if (!key) return "";
  const name = files[key];
  if (name && base) return base + "/" + name;
  return "";
}

/** 列表卡片画哪张：220 档到位就画它，没到就先用 100 档顶着（别让格子空着）。 */
export function listCoverOf(
  item: StoreListItem | null | undefined,
  srcOf: (url: string | undefined) => string,
): string {
  if (!item) return "";
  return srcOf(item.thumb) || srcOf(item.thumb_tiny);
}

/**
 * 详情那排图：只留真有 thumb 的；一条都没有时用列表封面顶上（详情页不至于一片空白）。
 */
export function detailImagesOf(detail: StoreDetail | null | undefined): StoreImage[] {
  if (!detail) return [];
  const images = (detail.images || []).filter((img) => img && img.thumb);
  if (images.length) return images;
  return detail.thumb ? [{ thumb: detail.thumb, big: detail.thumb, full: detail.thumb }] : [];
}

/** 详情那排图**画哪一档**：preview（530）到位就画它；没到位时 thumb 已在本地就先用它顶着。 */
export function detailTierOf(img: StoreImage, srcOf: (url: string | undefined) => string): string {
  return srcOf(img.preview) || srcOf(img.thumb);
}

/** 灯箱要的大图（越清晰越好：full → big → preview）。 */
export function lightboxBigOf(img: StoreImage): string {
  return String(img.full || img.big || img.preview || img.thumb || "");
}

/** 灯箱点开时先要的那几张（大图 + 本地兜底）。 */
export function lightboxWanted(big: string, fallback: string): string[] {
  return [big, fallback].filter(Boolean);
}

/** 详情那排图懒加载时挂到 `data-thumb` 上的 URL（preview 优先）。 */
export function detailThumbUrlOf(img: StoreImage): string {
  return String(img.preview || img.thumb || "");
}

// ── 后台取图的轮询 ──────────────────────────────────────────────────────────

/**
 * 还有哪些图没到位（要接着问后端的那些）。
 *
 * 判据只看"缓存里有没有**文件名**"：后端只返回已经在本地的那几张，其余在后台下。
 */
export function pickPending(pending: Iterable<string>, files: Record<string, string>): string[] {
  const out: string[] = [];
  for (const url of pending) {
    const key = String(url || "");
    if (!key || files[key]) continue;
    if (!out.includes(key)) out.push(key);
  }
  return out;
}

/** 已经**到位**的那些（要从等待清单里摘掉，别拿它当"还要问的"）。 */
export function pickSettled(pending: Iterable<string>, files: Record<string, string>): string[] {
  const out: string[] = [];
  for (const url of pending) {
    const key = String(url || "");
    if (key && files[key]) out.push(key);
  }
  return out;
}

/**
 * 轮询该不该认输。
 *
 * ⚠️ 2026-11-14 修过的真故障：原来固定 60 轮（约 36 秒）一刀切，到点就走人；
 * 而慢网下详情原图单张要十几到几十秒，后端还在继续下 ⇒ 前端放弃后再也不问，
 * 界面永远停在"加载中"，点开灯箱时才又调一次（表现成"点进去就有了"）。
 * 现在**按进展判**：连续 stallMs 一点进展都没有才认输。
 */
export function stallReached(input: {
  now: number;
  lastProgressAt: number;
  stallMs: number;
}): boolean {
  return input.now - input.lastProgressAt > input.stallMs;
}

// ── 空态归类 ────────────────────────────────────────────────────────────────

export type StoreEmptyKind = "" | "loading" | "search" | "filter" | "vacuum" | "error";

/**
 * 内容区该显示哪种"没东西"。
 *
 * 四种必须分开说（混用会让人以为 Mod 丢了）：还在读 / 搜索没匹配 / 筛选没匹配 / 目录真的空。
 * 出错时单独一格：错误卡已经给了「重试」，内容区就**不许再塞一个「刷新索引」**去跟它抢主意。
 */
export function emptyKindOf(input: {
  hasItems: boolean;
  loading: boolean;
  keyword: string;
  category: number | string;
  character: string;
  error?: string;
}): StoreEmptyKind {
  if (input.hasItems) return "";
  if (String(input.error || "").trim()) return "error";
  if (input.loading) return "loading";
  if (String(input.keyword || "").trim()) return "search";
  if (Number(input.category) || String(input.character || "")) return "filter";
  return "vacuum";
}

// ── 扫描 / 一键更新 ─────────────────────────────────────────────────────────

/** 这次扫描说哪些已下载的 Mod 有新版本。 */
export function updateRowsOf(scan: StoreScanSaved | null | undefined): StoreUpdate[] {
  return (scan && scan.updates) || [];
}

/** 这次扫描说哪些 Mod 在远端已经找不到了。 */
export function missingCountOf(scan: StoreScanSaved | null | undefined): number {
  return ((scan && scan.missing) || []).length;
}

/** 一键更新按钮上的后缀条数（0 就不显示）。 */
export function updateCountOf(scan: StoreScanSaved | null | undefined): number {
  return updateRowsOf(scan).length;
}

/** 「刷新索引」按钮的文案键：索引任务在跑时说"刷新中…"。 */
export function indexButtonLabel(scan: StoreScanState | null | undefined): string {
  return scan && scan.running && scan.kind === "index" ? "刷新中…" : "刷新索引";
}

// ── 格式化 ──────────────────────────────────────────────────────────────────

/** 秒级时间戳 → YYYY-MM-DD（站点给的都是秒）。 */
export function formatDay(seconds: unknown): string {
  const value = Number(seconds || 0);
  if (!value || !Number.isFinite(value)) return "";
  const date = new Date(value * 1000);
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return date.getFullYear() + "-" + month + "-" + day;
}

/** 文件大小（"1.5 MB"/"12 KB"）—— 统一走 domain/format 的 humanSize，别再各写一份。 */
export function fileSizeLabel(bytes: unknown): string {
  const value = Number(bytes || 0);
  return value > 0 ? humanSize(value) : "";
}

export interface DownloadActionState {
  /** 按钮文案键（中文原文即 i18n key）。 */
  label: "已加入下载" | "更新" | "已安装" | "下载";
  /** 按钮视觉样式。 */
  kind: "primary" | "secondary";
  /** 是否禁用。 */
  disabled: boolean;
}

/** 详情/卡片里主下载按钮的状态：已加入 > 可更新 > 已安装 > 可下载。 */
export function downloadActionOf(
  item: StoreListItem | null | undefined,
  queued: boolean,
): DownloadActionState {
  if (queued) {
    return { label: "已加入下载", kind: "secondary", disabled: true };
  }
  const hasFiles = !!item && item.has_files !== false;
  if (item && item.installed && item.update_available) {
    return { label: "更新", kind: "primary", disabled: !hasFiles };
  }
  if (item && item.installed) {
    return { label: "已安装", kind: "secondary", disabled: true };
  }
  return { label: "下载", kind: "primary", disabled: !hasFiles };
}

/** 详情里"下载"能不能点（没文件、已入队、或已安装且无更新时不能点）。 */
export function canDownload(item: StoreListItem | null | undefined, queued: boolean): boolean {
  return !downloadActionOf(item, queued).disabled;
}

/** 这一条是不是已经进过下载队列。 */
export function isQueued(queued: Record<string, boolean>, id: string | number | undefined): boolean {
  return !!(id != null && queued[String(id)]);
}

/** 点赞/浏览这类统计的展示值（后端可能缺字段，别把 undefined 印上屏）。 */
export function statOf(value: unknown): number {
  const n = Number(value);
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : 0;
}

/** 角色位的展示名（中文优先；都没有就退回根分类）。 */
export function characterLabelOf(item: StoreListItem): string {
  return String(item.character_zh || item.character || item.root_category_zh || item.root_category || "");
}

/** 列表项 → 详情视图的起点（详情复用了列表字段，后端可能只回一部分）。 */
export function asDetail(item: StoreListItem): StoreDetail {
  return { ...(item as StoreDetail) };
}
