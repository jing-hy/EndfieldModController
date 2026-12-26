// SPDX-License-Identifier: AGPL-3.0-only
// 下载页的**判断**（纯函数）：分区、进度口径、速度/字节格式化、停滞判定。
//
// 这些规则原先散在 pages/DownloadsPage.vue 的 400 行 script 里（没有单测、不能复用）。
// 抽到这里后：视图只装配，视图模型只编排，**口径与边界只在这里定义一次**。
//
// ⚠️ 与后端的分工：后端（downloads.snapshot）算"这个东西现在什么状态、多少字节"，
// 前端只决定"这一屏显示哪些、按什么口径表达、哪种情况算停滞"——不新增判定。
import { humanSize } from "./format";

/** 一「项」已完结并入库的状态（唯一的一个：其余都还留在队列里）。 */
export const DONE_STATUS = "已入库";

/** 后端 downloads.ACTIVE_STATUSES 的镜像：这些状态算"还在跑"。 */
export const ACTIVE_STATUSES: readonly string[] = ["等待中", "读取香蕉网信息", "下载中", "解压中"];

/**
 * **只有这个状态真的在传字节**（后端 `tasks.SPEED_STATUSES` 的镜像）。
 *
 * 为什么单列一条：进度回调只在下载时来，离开「下载中」之后任务项上的 `speed_bps`
 * 会停在最后一次的值上永不清零 —— 单项卡片如果照旧显示它，用户就会把解压中 / 已入库
 * 的那些也算进「单项速度之和」，跟总速度对不上（2026-12-12 用户实测）。
 */
export const DOWNLOADING_STATUS = "下载中";

/** 状态 → 徽章色调（与后端 moddl.summarize() 的口径对齐）。 */
const STATUS_TONES: Readonly<Record<string, string>> = {
  "已入库": "success",
  "下载中": "accent",
  "读取香蕉网信息": "accent",
  "解压中": "accent",
  "等待中": "muted",
  "需手动解压": "warn",
  "已暂停": "warn",
  "已终止": "muted",
  // 失败但半成品还在（网络断线）：黄色提醒"能接着下"，不是不可挽回的红色
  "失败": "danger",
};

/** 一个下载项（后端 downloads.mod_item() 的镜像，见 endfieldmodcontroller/downloads.py）。 */
export interface DownloadItem {
  id: string;
  url: string;
  origin_url: string;
  name: string;
  title: string;
  author: string;
  version: string;
  page: string;
  site_category: string;
  status: string;
  message: string;
  percent: number;
  received: number;
  size: number;
  speed_bps: number;
  path: string;
  source_path: string;
  target_dir: string;
  retired: string[];
  unreachable: boolean;
  stalled: boolean;
  cover_data: string;
  /** 「已解压但没有 .ini」的特殊标记（后端 mod_item 之外的旁路字段）。 */
  warning?: boolean;
  /** 失败但保留了半成品，支持点「继续」续传。 */
  resumable?: boolean;
  [extra: string]: unknown;
}

/** 一个下载任务（mods / deps / avatars / official 归一化后的同一形状）。 */
export interface DownloadTask {
  id: string;
  kind: string;
  title: string;
  status: string;
  running: boolean;
  done: boolean;
  percent: number;
  byte_percent: number;
  done_bytes: number;
  total_bytes: number;
  speed_bps: number;
  chunks?: number[];
  message: string;
  log: string[];
  items: DownloadItem[];
  counts: Record<string, number>;
  started_at: string;
  dir: string;
  controls: string[];
  paused: boolean;
  stopped: boolean;
  cancelled?: boolean;
  /** 角色立绘：总张数 / 已完成张数（只有 avatars 任务给）。 */
  total?: number;
  finished?: number;
  /** 官方文件修复：复检结果（只有 official 任务给）。 */
  verify?: { remaining?: string[] } | null;
  [extra: string]: unknown;
}

/** downloads_snapshot() 的返回。 */
export interface DownloadsSnapshot {
  ok?: boolean;
  tasks: DownloadTask[];
  active: number;
  speed_bps: number;
  kinds?: string[];
  active_mod_items?: number;
  [extra: string]: unknown;
}

// ── 状态与分区 ────────────────────────────────────────────────────────────────

/** 状态徽章的色调（未知状态按中性处理，绝不猜）。 */
export function itemTone(status: unknown): string {
  return STATUS_TONES[String(status == null ? "" : status)] || "muted";
}

/** 这个状态算不算"还在跑"（等待中 / 读取香蕉网信息 / 下载中 / 解压中）。 */
export function isActiveStatus(status: unknown): boolean {
  return ACTIVE_STATUSES.includes(String(status == null ? "" : status));
}

/** 这一项此刻要不要显示速度（只有「下载中」有真实速度，其余是残留值）。 */
export function showsSpeed(item: Pick<DownloadItem, "speed_bps" | "status"> | null | undefined): boolean {
  if (!item) return false;
  if (String(item.status || "") !== DOWNLOADING_STATUS) return false;
  const speed = Number(item.speed_bps || 0);
  return Number.isFinite(speed) && speed > 0;
}

/** 这一项是不是已经完结入库（已入库 = 从队列移出、只出现在「已下载」）。 */
export function isDoneItem(item: Pick<DownloadItem, "status"> | null | undefined): boolean {
  return String((item && item.status) || "") === DONE_STATUS;
}

export interface ItemSplit {
  /** 还留在队列里的项（进行中 / 等待 / 暂停 / 失败 / 需手动解压……）。 */
  pending: DownloadItem[];
  /** 已入库的项（进「已下载」卡）。 */
  done: DownloadItem[];
}

/**
 * 把队列项按"已入库 / 还在队列"分成两份，**保持后端给的顺序**。
 *
 * 为什么要分：用户 2026-11-28 明确要求下完的挪去下方「已下载」卡片，
 * 不要和"还在跑"的混在同一列里（混着看不出还剩几个）。
 */
export function splitItems(items: readonly DownloadItem[] | null | undefined): ItemSplit {
  const pending: DownloadItem[] = [];
  const done: DownloadItem[] = [];
  for (const item of items || []) {
    if (isDoneItem(item)) done.push(item);
    else pending.push(item);
  }
  return { pending, done };
}

export interface QueueStats {
  /** 队列项总数。 */
  entries: number;
  /** 还在队列里的条数。 */
  pending: number;
  /** 已入库条数。 */
  done: number;
  /** 状态是"失败"的条数。 */
  failed: number;
  /** 还在跑的条数（等待/读取/下载/解压）。 */
  active: number;
  /** 后端计数里的"已入库"（任务级统计，缺省退回本地算）。 */
  imported: number;
  /** 队列里还有没有活要干（角标与提示用）。 */
  hasQueue: boolean;
}

/** 队列卡角标与「都下完了」提示用的派生量（全部为数字，不含文案）。 */
export function queueStats(
  items: readonly DownloadItem[] | null | undefined,
  counts?: Record<string, number> | null,
): QueueStats {
  const list = items || [];
  const done = list.filter(isDoneItem).length;
  const failed = list.filter((item) => String(item.status || "") === "失败").length;
  const active = list.filter((item) => isActiveStatus(item.status)).length;
  const imported = counts && Number.isFinite(Number(counts.imported))
    ? Number(counts.imported)
    : done;
  return {
    entries: list.length,
    pending: list.length - done,
    done,
    failed,
    active,
    imported,
    hasQueue: list.length > 0,
  };
}

/** 任务级的"还在跑的数"（汇总卡与侧栏徽标用同一口径）。 */
export function activeTaskCount(tasks: readonly DownloadTask[] | null | undefined): number {
  return (tasks || []).filter((task) => !!(task && task.running)).length;
}

/** 所有任务的速度之和（拿不到就 0，不做"估计"）。 */
export function totalSpeed(tasks: readonly DownloadTask[] | null | undefined): number {
  let sum = 0;
  for (const task of tasks || []) {
    const speed = Number((task && task.speed_bps) || 0);
    if (Number.isFinite(speed) && speed > 0) sum += speed;
  }
  return sum;
}

/** 按 kind 找任务（找不到给 null：模板里据此决定整张卡显不显示）。 */
export function taskOf(tasks: readonly DownloadTask[] | null | undefined, kind: string): DownloadTask | null {
  return (tasks || []).find((task) => !!task && String(task.kind) === kind) || null;
}

// ── 进度口径 ─────────────────────────────────────────────────────────────────

/** 把任意输入夹成 0..100 的百分数（NaN / 负数 / 超界都不许漏到进度条上）。 */
export function clampPercent(value: unknown): number {
  const n = Number(value);
  if (!Number.isFinite(n)) return 0;
  return Math.min(100, Math.max(0, n));
}

/**
 * 一个任务的进度值（0..100）。
 *
 * **字节口径优先**（byte_percent / percent）：项数口径下 138 MB 的资产包只算 1 项，
 * 进度条会长时间不动（用户 2026-10-03 报过「进度条不要一卡一卡的，应该跟着实际大小走」）。
 * 任务已完结且有总量时直接给 100 —— 后端的百分数可能因为"最后一项没上报"停在 99.x。
 */
export function taskPercent(
  task: Pick<DownloadTask, "byte_percent" | "percent" | "done" | "total_bytes" | "cancelled" | "stopped" | "paused" | "counts"> | null | undefined,
): number {
  if (!task) return 0;
  const raw = Number(task.byte_percent || task.percent || 0);
  const failed = Number((task.counts && task.counts.failed) || 0);
  if (task.done && Number(task.total_bytes || 0) > 0
      && !task.cancelled && !task.stopped && !task.paused && failed <= 0) {
    return 100;
  }
  return clampPercent(raw);
}

/**
 * 一个下载项的进度值（0..100）。
 *
 * 后端给的 percent 是整数（截断），刚开始下的那几秒可能一直是 0 —— 这时按字节自己补一次，
 * 免得用户看到「已经在传了，进度条却一动不动」。size 未知时不做这种补偿（没有分母）。
 */
export function itemPercent(
  item: { percent?: unknown; received?: unknown; size?: unknown } | null | undefined,
): number {
  const percent = clampPercent(item && item.percent);
  const size = Number((item && item.size) || 0);
  if (percent > 0 || size <= 0) return percent;
  const received = Number((item && item.received) || 0);
  if (received <= 0) return 0;
  return clampPercent((received / size) * 100);
}

/** 进度条右侧的字节文案；**总量未知（size=0）时只给已收**，不编一个假分母。 */
export function progressText(item: { received?: unknown; size?: unknown } | null | undefined): string {
  const received = Number((item && item.received) || 0);
  const size = Number((item && item.size) || 0);
  if (size > 0) return humanSize(received) + " / " + humanSize(size);
  return humanSize(received);
}

/** 速度文案：0 / 负数 / 非数字 → 「—」；极慢（<1 KB/s）说明"在动但很慢"，别显示成 0。 */
export function speedText(bps: unknown): string {
  const value = Number(bps);
  if (!Number.isFinite(value) || value <= 0) return "—";
  if (value < 1024) return "<1 KB/s";
  return humanSize(value) + "/s";
}

// ── 停滞判定 ─────────────────────────────────────────────────────────────────

/** 连续多久字节数不动就算停滞（与后端 8 秒一跳的采样同量级）。 */
export const STALL_WINDOW_MS = 8000;

/** 低于这个速度算「很慢」（64 KB/s）：还在动，但要给用户一个解释。 */
export const SLOW_BPS = 64 * 1024;

/** 一项的采样点（只留判断需要的两个数，避免把整条数据留着）。 */
export interface ProgressSample {
  received: number;
  at: number;
}

/** 停滞判定的结论。 */
export type StallVerdict = "idle" | "warming" | "moving" | "slow" | "stalled" | "unreachable";

/** 当前这一刻的采样点。 */
export function sampleOf(item: Pick<DownloadItem, "received"> | null | undefined, now: number): ProgressSample {
  return { received: Number((item && item.received) || 0), at: now };
}

/**
 * 这一项**算不算停滞**（纯函数）。
 *
 * 判据（顺序即优先级）：
 *   1. 不在跑（已入库 / 失败 / 已暂停 / 已终止）→ idle；
 *   2. 后端标了 unreachable → unreachable（正在换线路，不是卡死）；
 *   3. 后端标了 stalled → stalled（后端按线路读超时判的，比前端更准）；
 *   4. 还没开始传（等待中 / 读取香蕉网信息）→ warming；
 *   5. 没有上一次采样，或采样时间倒流 → 只按当前速度给 slow / moving；
 *   6. 距上次采样 ≥ STALL_WINDOW_MS 且字节数没变、速度也是 0 → stalled；
 *   7. 速度 > 0 但低于 SLOW_BPS → slow；
 *   8. 其余 → moving。
 *
 * 边界：字节数变小（换线路重下）不算停滞，算 moving。
 */
export function evaluateStall(
  previous: ProgressSample | null | undefined,
  item: DownloadItem | null | undefined,
  now: number,
): StallVerdict {
  if (!item || !isActiveStatus(item.status)) return "idle";
  if (item.unreachable) return "unreachable";
  if (item.stalled) return "stalled";
  const status = String(item.status || "");
  if (status === "等待中" || status === "读取香蕉网信息") return "warming";

  const received = Number(item.received || 0);
  const speed = Number(item.speed_bps || 0);
  const slow = Number.isFinite(speed) && speed > 0 && speed < SLOW_BPS;

  if (!previous || !Number.isFinite(previous.at) || now <= previous.at) {
    return slow ? "slow" : "moving";
  }
  if (received < Number(previous.received || 0)) return "moving";
  const idleFor = now - previous.at;
  if (
    received === Number(previous.received || 0)
    && (!Number.isFinite(speed) || speed <= 0)
    && idleFor >= STALL_WINDOW_MS
  ) {
    return "stalled";
  }
  return slow ? "slow" : "moving";
}

/** 停滞已经持续了多久（秒，取整；用于「已停滞 12 秒」这类提示）。 */
export function stalledSeconds(previous: ProgressSample | null | undefined, now: number): number {
  if (!previous || !Number.isFinite(previous.at)) return 0;
  return Math.max(0, Math.round((now - previous.at) / 1000));
}

// ── 其余两类任务 ─────────────────────────────────────────────────────────────

export interface OfficialStats {
  done: number;
  failed: number;
  total: number;
  /** 复检后仍与官方不一致的文件（有值 ⇒ 不自动回启动页，并给警告色提示）。 */
  remaining: string[];
}

/** 官方文件修复里单个文件的状态色调（已完成 / 失败 / 进行中或重试 / 其余）。 */
export function officialItemTone(status: unknown): string {
  const text = String(status == null ? "" : status);
  if (text === "失败") return "danger";
  if (text === "已完成") return "success";
  if (text === "下载中" || text.startsWith("重试中")) return "accent";
  return "muted";
}

/** 官方文件修复的进度与复检结果（后端 normalize_official_task）。 */
export function officialStats(task: DownloadTask | null | undefined): OfficialStats {
  const items = (task && task.items) || [];
  const counts = (task && task.counts) || {};
  const done = Number.isFinite(Number(counts.done))
    ? Number(counts.done)
    : items.filter((item) => String(item.status || "") === "已完成").length;
  const failed = Number.isFinite(Number(counts.failed))
    ? Number(counts.failed)
    : items.filter((item) => String(item.status || "") === "失败").length;
  const total = Number.isFinite(Number(counts.total)) && Number(counts.total) > 0
    ? Number(counts.total)
    : items.length;
  const remaining = ((task && task.verify && task.verify.remaining) || []) as string[];
  return { done, failed, total, remaining };
}

export interface AvatarStats {
  finished: number;
  total: number;
  percent: number;
  text: string;
}

/** 角色立绘：按张数的进度（"12 / 40"）。 */
export function avatarStats(task: DownloadTask | null | undefined): AvatarStats {
  const total = Number((task && task.total) || 0);
  const finished = Number((task && task.finished) || 0);
  return {
    finished,
    total,
    percent: clampPercent(task && task.percent),
    text: finished + " / " + total,
  };
}