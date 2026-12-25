// SPDX-License-Identifier: AGPL-3.0-only
// 依赖页的**判断**（纯函数）：这份组件清单缺什么、缺的能不能就地补、进度怎么读。
//
// 这些规则原先散在 `DepsPage.vue` 的 300 行 script 中间，既没有单测也不能复用；
// 抽到这里之后：视图只画，视图模型只编排，判断只有这一份。
//
// ⚠️ 与后端的分工：后端给 `status`（中文，给人看）与 `present`（布尔，给机器判）。
// 前端判"缺没缺"一律用 `present`，**绝不比中文字符串** —— 历史 bug 就是拿
// `status === "ok"` 去比中文，结果永远落到 muted，缺了组件也看不出来（2026-10-03）。

/** 后端 `get_state().dependency_report` 的样子（`manifest` 是 key → 组件）。 */
export interface DependencyReport {
  manifest?: Record<string, RawDepComponent>;
  required?: string[];
  [extra: string]: unknown;
}

/** 后端 `manifest` 里的一条（字段名照 `dependencies.py` 的实际输出）。 */
export interface RawDepComponent {
  display?: string;
  status?: string;
  version?: string;
  install_dir?: string;
  present?: boolean;
  optional?: boolean;
  update_available?: boolean;
  latest?: string;
  note?: string;
  [extra: string]: unknown;
}

/** 界面认识的一条组件（把后端的可选字段收敛成固定形状）。 */
export interface DepComponent {
  key: string;
  display: string;
  status: string;
  version: string;
  latest: string;
  note: string;
  installDir: string;
  present: boolean;
  optional: boolean;
  updateAvailable: boolean;
  /** 按显卡架构下载的运行库变体（`dlssnr_*`）：这一行要给「下载并启用 / 重新安装」。 */
  isVariant: boolean;
}

/** 徽章语气（与 `components/ui/Badge.vue` 的 tone 同名）。 */
export type DepTone = "success" | "danger" | "muted";

/** 把 `dependency_report` 整形成界面要的清单（顺序=后端 manifest 的顺序）。 */
export function depsFromReport(report: unknown): DepComponent[] {
  const source = (report || {}) as DependencyReport;
  const manifest = (source.manifest || {}) as Record<string, RawDepComponent>;
  return Object.keys(manifest).map((key) => {
    const raw = manifest[key] || {};
    return {
      key,
      display: String(raw.display || key),
      status: String(raw.status || ""),
      version: String(raw.version || ""),
      latest: String(raw.latest || ""),
      note: String(raw.note || ""),
      installDir: String(raw.install_dir || ""),
      present: !!raw.present,
      optional: !!raw.optional,
      updateAvailable: !!raw.update_available,
      isVariant: key.startsWith("dlssnr_"),
    };
  });
}

/** 被别的组件引用的依赖名（卡片里那排中性徽章）。 */
export function requiredNames(report: unknown): string[] {
  const source = (report || {}) as DependencyReport;
  const list = Array.isArray(source.required) ? source.required : [];
  return list.map((name) => String(name));
}

/**
 * 徽章语气。
 *
 * ⚠️ **可选组件没装不是"缺"**（2026-10-05）：按显卡架构下载的运行库变体（`dlssnr_*`）缺了是
 * 正常状态 —— 随包那份已经覆盖本机架构，它只是"更贴合"的优化项。标红会让人以为环境坏了。
 */
export function componentTone(component: DepComponent): DepTone {
  if (component.optional && !component.present) return "muted";
  return component.present ? "success" : "danger";
}

/** 真正缺了（非可选、且没装）。 */
export function isMissing(component: DepComponent): boolean {
  return !component.present && !component.optional;
}

/**
 * 行内动作（视图按它决定显示哪个按钮、点什么）。
 *
 * 两种就地动作：显卡架构变体（下载并启用 / 重新安装）与"有新版"（更新到 vX）。
 * 其余缺失只能走顶部「下载并补齐组件」。
 */
export type DepRowAction = "variant" | "update" | "none";

export function rowAction(component: DepComponent): DepRowAction {
  if (component.isVariant) return "variant";
  if (component.updateAvailable) return "update";
  return "none";
}

/** 摘要三格里的两个数字。 */
export interface DepSummary {
  total: number;
  /** 已就位（`present` 为真）。 */
  ready: number;
  /** 非可选、且没装 —— 才计入「缺失组件」。 */
  missing: number;
  /** 可选组件没装（正常状态，只用来在清单里画 muted）。 */
  optionalMissing: number;
  allReady: boolean;
}

export function summarizeDeps(components: readonly DepComponent[]): DepSummary {
  const ready = components.filter((item) => item.present).length;
  const missing = components.filter(isMissing).length;
  const optionalMissing = components.filter((item) => item.optional && !item.present).length;
  return {
    total: components.length,
    ready,
    missing,
    optionalMissing,
    allReady: components.length > 0 && missing === 0,
  };
}

/** `get_dependency_progress` 的快照（只收界面用得到的字段）。 */
export interface DependencyProgressSnapshot {
  running?: boolean;
  percent?: number;
  byte_percent?: number;
  expected_bytes?: number;
  total?: number;
  current?: number;
  computed_bytes?: number;
  message?: string;
  results?: Array<{ key?: string; status?: string }>;
  [extra: string]: unknown;
}

/** 进度条下面那行字要显示什么（视图映射成文案）。 */
export type DepProgressLabel = "items" | "message" | "idle";

export interface DependencyProgress {
  /** 0–100 的**整数**。 */
  percent: number;
  running: boolean;
  /** 项数口径的"第 N/M 项"。 */
  current: number;
  total: number;
  computedBytes: number;
  message: string;
  label: DepProgressLabel;
}

function clampPercent(value: number): number {
  return Math.max(0, Math.min(100, Math.round(value)));
}

/**
 * 从后端快照算进度百分比。
 *
 * 三条历史结论，一条都不能丢（每一条都对应过真实投诉）：
 *  ① **字节口径优先**（`byte_percent`）：跟着实际大小走；项数口径下 138 MB 的大包只算 1 项，
 *     进度条会长时间不动（2026-10-03「进度条不要一卡一卡的」）。
 *  ② **跑完就是 100%**：文字已经说"完成"、进度条却停在一半（`byte_percent` 按预估总字节算，
 *     预估偏大就会这样）。终态以"跑完了"为准。
 *  ③ **"跑完但没有结果"不许谎报 100%**：那是异常退出，如实停在原处。
 * 另外：一律取整（前端不显示 `23.76781745624384%` 这种数）。
 */
export function dependencyProgress(snapshot: unknown): DependencyProgress {
  const p = (snapshot || {}) as DependencyProgressSnapshot;
  const running = !!p.running;
  const results = Array.isArray(p.results) ? p.results : [];
  const total = Number(p.total || 0);
  const current = Number(p.current || 0);
  const computedBytes = Number(p.computed_bytes || 0);
  const message = String(p.message || "");

  let percent = 0;
  if (!running && results.length) {
    percent = 100;
  } else if (p.plan_ready && typeof p.percent === "number") {
    percent = clampPercent(p.percent);
  } else if (typeof p.byte_percent === "number" && Number(p.expected_bytes || 0) > 0) {
    percent = clampPercent(p.byte_percent);
  } else if (typeof p.percent === "number") {
    percent = clampPercent(p.percent);
  }

  const label: DepProgressLabel = total > 0 ? "items" : message ? "message" : "idle";
  return { percent, running, current, total, computedBytes, message, label };
}

/** 归类一次任务的收尾结果（完成提示用）：失败几项、缺失几项。 */
export interface DependencyOutcome {
  failed: number;
  missing: number;
  message: string;
  ok: boolean;
}

export function dependencyOutcome(snapshot: unknown): DependencyOutcome {
  const p = (snapshot || {}) as DependencyProgressSnapshot;
  const results = Array.isArray(p.results) ? p.results : [];
  const failed = results.filter((item) => String((item && item.status) || "") === "error").length;
  const missing = results.filter((item) => String((item && item.status) || "") === "missing").length;
  const message = String(p.message || "");
  return { failed, missing, message, ok: failed === 0 && missing === 0 && !message.startsWith("失败") };
}

/**
 * dry-run 结果（`check_component_updates`）→ 「缺什么 / 能更新什么」两份清单。
 *
 * 后端返回三种形状都见过（`components` / `items` / `updates`，可能是数组也可能是字典），
 * 这里统一成数组再分流 —— 别在视图里写这段 try。
 */
export interface DependencyCheckList {
  missing: string[];
  updatable: string[];
}

export function dependencyCheckList(result: unknown): DependencyCheckList {
  const r = (result || {}) as Record<string, unknown>;
  const raw = r.components || r.items || r.updates;
  const list: Array<Record<string, unknown>> = Array.isArray(raw)
    ? (raw as Array<Record<string, unknown>>)
    : Object.values((raw || {}) as Record<string, Record<string, unknown>>);
  const nameOf = (item: Record<string, unknown>) =>
    String(item.display || item.name || item.key || "?");
  const missing = list.filter((item) => !item.current && !item.installed).map(nameOf);
  const updatable = list.filter((item) => item.update_available).map(nameOf);
  return { missing, updatable };
}
