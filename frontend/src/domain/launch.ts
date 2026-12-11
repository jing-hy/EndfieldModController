// SPDX-License-Identifier: AGPL-3.0-only
// 启动页的**判断**（纯函数）：注入开关的清单与锁判据、按钮布局、本屏状态行、日志行着色、
// 启动前预警的取值与结果、启动收尾的结论。
//
// 分工（整洁架构）：
//   · 本层只做判断与格式化，不认识 Vue、不认识桥接、不认识弹窗；
//   · 调用顺序与副作用（轮询 / 弹窗 / 串行队列）在 `viewmodels/useLaunch.ts`；
//   · 视图只吃属性、只发事件。
//
// ⚠️ 注：本层返回的中文串是 **i18n 的 key**（与 `domain/modlib.ts` 的 `OTHER_GROUP_NAME` 同型），
//    视图出口统一套 t()。

// ── 桥接返回值的契约（只在本页用，改后端接口时一起改）────────────────────────

export interface LaunchLogReply { ok?: boolean; text?: string }
export interface RunningReply { running?: boolean }

export interface AlertItem {
  id?: string;
  title?: string;
  body?: string;
  url?: string;
  hold_seconds?: number;
}
export interface AlertsGate {
  blocking?: boolean;
  alerts?: AlertItem[];
  hold_seconds?: number;
}

export interface RiskGroup { label?: string; group?: string; checked_at?: string }
export interface RisksReply { risky?: boolean; conflicts?: RiskGroup[]; crashed?: RiskGroup[] }

export interface FirstRunReply {
  missing_required?: string[];
  first_run?: boolean;
  needs_second_start?: boolean;
  uninitialized?: boolean;
}

export interface ComponentUpdate { key?: string; display?: string; current?: string; latest?: string }
export interface UpdatesReply { outdated?: ComponentUpdate[] }
export interface VcRuntimeReply { missing?: string[] }

export interface LaunchReply {
  ok?: boolean;
  code?: string;
  message?: string;
  missing_modules?: string[];
}

/** `set_*` 一类开关接口的返回：`config` = 你的选择已经落进配置（它才是下次启动的依据）。 */
export interface ToggleReply {
  ok?: boolean;
  message?: string;
  warnings?: string[];
  config?: Record<string, unknown>;
}

export interface AntivirusReply { detections?: Array<{ files?: string[] }> }

export interface IntegrityCheck { key?: string; ok?: boolean; message?: string; path?: string }

/** 文件守护（后端 `get_state().file_watchdog`）。 */
export interface FileWatchdogReply {
  flagged?: boolean;
  acknowledged?: boolean;
  files?: Array<{ name?: string }>;
  watch_dir?: string;
}
export interface IntegrityReply {
  ok?: boolean;
  checks?: IntegrityCheck[];
  needs_download?: string[];
}
export interface RepairReply { ok?: boolean; integrity?: IntegrityReply }

// ── 注入开关：清单与锁判据 ─────────────────────────────────────────────────

export interface LaunchSwitchSpec {
  /** 配置键（`config[<key>]`）——**不许改名**，后端按它决定下次启动注入什么。 */
  key: string;
  /** 行的主文案（i18n key）。 */
  name: string;
  /** 副文案（i18n key，长说明）。 */
  desc: string;
  /** 总闸：要明显区别于其它行（用户 2026-10-09 要求「比其他不一样一点、明显一点」）。 */
  emphasis?: boolean;
  /** 依赖 ReShade 底座：总闸开着时**点不动**（后端还会再拒一次）。 */
  needsReshade?: boolean;
}

export const RESHADE_MASTER_KEY = "reshade_disabled";

/**
 * 8 个开关的**顺序即界面顺序**（冻结）：
 * 总闸 → 两个注入类开关（DLSS5 / 第一人称）→ 面板与锁键 → 皮肤 Mod → 乳摇 → 摆姿。
 * 用户 2026-11-29：「第一人称和 dlss5 挪到上面」。
 */
export const LAUNCH_SWITCHES: readonly LaunchSwitchSpec[] = [
  {
    key: RESHADE_MASTER_KEY,
    name: "禁用所有 ReShade 注入",
    desc:
      "阻止所有 ReShade 注入，能大幅提升账号安全性（风险不为零）；开启后会把已有的 ReShade 注入清理出"
      + "终末地（可还原）。代价是 DLSS5 神经渲染、第一人称视角都不可用"
      + "（统一面板与 Mod 快捷键锁定与 ReShade 无关，不受这个总闸影响）。",
    emphasis: true,
  },
  {
    key: "dlss5_addon_enabled",
    name: "DLSS5 神经渲染",
    desc: "把游戏自身的 DLSS 输出替换成 DLSS5 神经渲染",
    needsReshade: true,
  },
  {
    key: "firstperson_addon_enabled",
    name: "第一人称视角",
    desc: "进游戏按 F1 切换第一人称",
    needsReshade: true,
  },
  {
    key: "panel_enabled",
    name: "统一面板",
    desc: "游戏内浮窗：按热键呼出，点一下就切 Mod 档位（不依赖 ReShade；改了要重启管理器生效）",
  },
  {
    key: "hotkey_takeover",
    name: "Mod 快捷键锁定",
    desc: "把 Mod 自带快捷键锁成内部键，避免多个 Mod 抢同一个键；操作改到统一面板",
  },
  { key: "efmi_injection", name: "皮肤 Mod", desc: "EFMI 服装 Mod 注入（关掉后不加载任何皮肤）" },
  { key: "secondary_motion_injection", name: "ShakingBreastManager", desc: "乳摇物理效果" },
  { key: "poser_injection", name: "Endfield Poser", desc: "摆姿 / MMD 播放" },
];

/** 轻量版不含 ReShade ⇒ 这三个开关整行不渲染（后端同样门控，这里只是不让人点空气）。 */
export const LITE_HIDDEN_KEYS: readonly string[] = [
  RESHADE_MASTER_KEY,
  "dlss5_addon_enabled",
  "firstperson_addon_enabled",
];

export const RESHADE_LOCK_REASON = "「禁用所有 ReShade 注入」开着 —— 先关掉它才能开这个";

/** 是不是轻量版（后端 `get_state().edition`；缺省按完整版）。 */
export function isLiteEdition(edition: unknown): boolean {
  return String(edition || "full") === "lite";
}

/** 本机这一版要渲染的开关（顺序不变，只是轻量版少了 ReShade 那一组）。 */
export function visibleSwitches(edition: unknown): LaunchSwitchSpec[] {
  if (!isLiteEdition(edition)) return LAUNCH_SWITCHES.slice();
  return LAUNCH_SWITCHES.filter((spec) => !LITE_HIDDEN_KEYS.includes(spec.key));
}

export function isSwitchOn(config: Record<string, unknown> | undefined, key: string): boolean {
  return !!(config && config[key]);
}

/** 总闸开着 + 这个开关依赖 ReShade ⇒ 锁住（点了也不发请求）。 */
export function isSwitchLocked(
  config: Record<string, unknown> | undefined,
  spec: LaunchSwitchSpec,
): boolean {
  if (!spec.needsReshade) return false;
  return isSwitchOn(config, RESHADE_MASTER_KEY);
}

// ── 主操作布局 ────────────────────────────────────────────────────────────

/** `split` = 左边一键启动、右边热重载（游戏在跑）；`single` = 一键启动整行满宽。 */
export type LaunchLayout = "single" | "split";

export function launchLayout(gameLive: boolean): LaunchLayout {
  return gameLive ? "split" : "single";
}

// ── 本屏状态行 ────────────────────────────────────────────────────────────

export type StatusTone = "waiting" | "ready" | "busy" | "live" | "error";

export interface LaunchStatus {
  tone: StatusTone;
  /** 一行结论（i18n key）。 */
  title: string;
  /** 一行次要说明（i18n key）。 */
  sub: string;
  /** 卡头徽章（i18n key）。 */
  badge: string;
}

export interface LaunchStatusInput {
  /** `store.ready`：状态读到了没有。 */
  ready: boolean;
  running: boolean;
  hotReloading: boolean;
  gameLive: boolean;
  /** 最近一次启动在日志里留下了失败行。 */
  lastFailed: boolean;
}

/**
 * 本屏那一行状态。**优先级即用户此刻最关心的事**：
 * 正在启动 > 正在热重载 > 上次失败 > 游戏在跑 > 就绪 > 等待状态。
 */
export function launchStatus(input: LaunchStatusInput): LaunchStatus {
  if (input.running) {
    return {
      tone: "busy",
      title: "正在启动…",
      sub: "先跑初始化自检、重建 Mod 目录，再拉起 XXMI Launcher —— 过程中可以看下面的运行日志。",
      badge: "启动中",
    };
  }
  if (input.hotReloading) {
    return {
      tone: "busy",
      title: "正在热重载…",
      sub: "重铺配置后给游戏发 F10，让它重新读 Mod —— 游戏不用重启。",
      badge: "热重载中",
    };
  }
  if (input.lastFailed) {
    return {
      tone: "error",
      title: "这次启动没成功。",
      sub: "往下看运行日志的最后几行；常见原因是缺组件、杀毒拦截，或者第一次启动。",
      badge: "启动失败",
    };
  }
  if (input.gameLive) {
    return {
      tone: "live",
      title: "终末地正在运行。",
      sub: "改了 Mod 或配置就点「热重载」，不用重启游戏。",
      badge: "游戏在跑",
    };
  }
  if (!input.ready) {
    return {
      tone: "waiting",
      title: "正在读取启动环境…",
      sub: "状态读完后这里会显示能干什么；现在也可以直接点一键启动。",
      badge: "等待状态",
    };
  }
  return {
    tone: "ready",
    title: "就绪。",
    sub: "点「一键启动」：先跑初始化自检（缺什么补什么），再拉起 XXMI Launcher。",
    badge: "就绪",
  };
}

/** 启动阶段文案（后端在启动链的关键节点写 `launch_stage`；读不到就是空串）。 */
export function stageText(state: unknown): string {
  const stage = (state as { launch_stage?: { text?: string } } | undefined)?.launch_stage;
  return String((stage && stage.text) || "");
}

// ── 渲染 API ──────────────────────────────────────────────────────────────

export interface RenderApiNotice { tone: "warn" | "muted"; text: string }

/**
 * 上次启动用的渲染 API。Vulkan / D3D12 ⇒ **服装 Mod 不生效**（最常见的「我装了 Mod 怎么没效果」），
 * 所以那条要用警告色并给出解法；其余中性。读不到返回 null（整条不显示）。
 */
export function renderApiNotice(api: unknown): RenderApiNotice | null {
  const value = String(api || "").toLowerCase();
  if (!value) return null;
  if (value === "vulkan") {
    return { tone: "warn", text: "上次启动：Vulkan —— 服装 Mod 不生效，请在启动器里选 DirectX 11 启动" };
  }
  if (value === "d3d12") {
    return { tone: "warn", text: "上次启动：DirectX 12 —— 服装 Mod 不生效，请在启动器里选 DirectX 11 启动" };
  }
  if (value === "d3d11") return { tone: "muted", text: "上次启动：DirectX 11" };
  return { tone: "muted", text: "上次启动：未知（还没启动过，或读不到渲染 API）" };
}

// ── 日志 ──────────────────────────────────────────────────────────────────

/** 后端 `read_launch_log` 返回的整段文本 → 规整的日志（统一换行、去掉空行）。 */
export function normalizeLogText(raw: unknown): string {
  return String(raw == null ? "" : raw)
    .split(/\r?\n/)
    .filter((line) => line.trim())
    .join("\n");
}

/** 往日志尾部追加一行（保留历史，不重复空行）。 */
export function appendLogLine(current: string, line: string): string {
  const base = String(current || "").replace(/\n+$/, "");
  const next = String(line == null ? "" : line);
  return base ? base + "\n" + next : next;
}

export function logLines(text: string): string[] {
  const raw = String(text || "");
  if (!raw.trim()) return [];
  return raw.split(/\r?\n/);
}

export type LogLineTone = "error" | "warn" | "ok" | "busy" | "normal";

const ERROR_RE = /失败|错误|异常|Error|error|Traceback/;
const WARN_RE = /警告|缺失|未找到|warn|Warn|WARN|杀毒|拦截/;
const OK_RE = /已(完成|就位|清空|还原|同步|拉起|启动)|就绪|成功|完成/;
const BUSY_RE = /正在|…|\.\.\./;

/**
 * 日志行着色（长时间盯着看时靠它找重点）：错误 > 警告 > 成功 > 进行中 > 常规。
 * 判据只看这一行文本，不做跨行状态机 —— 启动日志是逐行追加的。
 */
export function logLineTone(line: string): LogLineTone {
  const text = String(line || "");
  if (ERROR_RE.test(text)) return "error";
  if (WARN_RE.test(text)) return "warn";
  if (OK_RE.test(text)) return "ok";
  if (BUSY_RE.test(text)) return "busy";
  return "normal";
}

/**
 * 日志**末尾**有没有「启动失败」那一行（决定状态行要不要报警）。
 *
 * ⚠️ 只看最后几行：launch.log 是追加写的，历史里留着上次失败的记录很正常 ——
 *    拿整段文本判断会让用户在这次启动成功之后仍然看到「启动失败」。
 */
export function hasLaunchFailure(text: string, tail = 4): boolean {
  const rows = logLines(text);
  if (!rows.length) return false;
  return /启动失败|热重载失败/.test(rows.slice(-Math.max(1, tail)).join("\n"));
}

export interface LogStatus { key: string; tone: "muted" | "accent" | "ok" }

/** 日志卡头那一句：是否在跟随、是否已经停了。 */
export function logStatus(input: { polling: boolean; running: boolean; hasText: boolean }): LogStatus {
  if (input.running) return { key: "实时跟随中", tone: "accent" };
  if (input.polling) return { key: "日志实时跟随中", tone: "accent" };
  if (input.hasText) return { key: "已停止跟随（点一键启动会继续）", tone: "muted" };
  return { key: "未开始", tone: "muted" };
}

// ── 启动前预警（三段）──────────────────────────────────────────────────────

/** 强制停留秒数：取单条 > 整份 > 默认 10（与仓库里的 alerts.json 一致）。 */
export function alertHoldSeconds(alert: AlertItem | undefined, gate: AlertsGate | undefined): number {
  const raw = Number((alert && alert.hold_seconds) ?? (gate && gate.hold_seconds) ?? 10);
  return raw > 0 ? raw : 0;
}

/** 三选一的结果 → 要发给后端的动作（用户 2026-09-30 定的顺序）。 */
export type AlertAction = "restore" | "launch" | "hold";

export function alertChoiceAction(choice: unknown): AlertAction {
  if (choice === "launch") return "launch";
  if (choice === true) return "restore";
  return "hold";
}

export interface RisksVerdict {
  risky: boolean;
  conflicts: RiskGroup[];
  crashed: RiskGroup[];
  /** 弹窗标题（i18n key）。 */
  title: string;
}

/** 资源冲突与「以前崩过」必须分开讲（用户强调过不许混为一谈）。 */
export function risksVerdict(risks: RisksReply | null | undefined): RisksVerdict {
  const conflicts = (risks && risks.conflicts) || [];
  const crashed = (risks && risks.crashed) || [];
  return {
    risky: !!(risks && risks.risky),
    conflicts,
    crashed,
    title: conflicts.length ? "发现 Mod 冲突风险" : "这套组合以前崩过",
  };
}

/** 风险弹窗的选项 → 是否继续启动（主按钮 = 先去清理）。 */
export function riskContinue(goCleanup: unknown): boolean {
  return !goCleanup;
}

export interface OutcomeVerdict {
  title: string;
  lines: string[];
  /** 要不要弹「再来一次」。 */
  promptAgain: boolean;
}

/**
 * 一键启动的收尾判定（等 XXMI 退出 → 看游戏起没起来）。
 * - 起来了且不是第一次 ⇒ 静默成功，**不打扰**；
 * - 起来了但是第一次 ⇒ 提醒可以再点一次；
 * - 没起来 / 10 秒内退出 ⇒ 说清原因并给「再次启动」。
 */
export function launchOutcome(input: {
  gameOk: boolean;
  needSecondStart: boolean;
  reason?: string;
}): OutcomeVerdict {
  if (input.gameOk && !input.needSecondStart) {
    return { title: "", lines: [], promptAgain: false };
  }
  if (input.gameOk) {
    return {
      title: "第一次启动：请再点一次",
      lines: [
        "看起来是第一次启动（内置组件刚装好 / 配置刚生成）。",
        "**终末地已经起来了**，但第一次常常会起不来或很快退出。",
        "如果它没进游戏，再点一次「一键启动」就好。",
      ],
      promptAgain: true,
    };
  }
  return {
    title: "终末地没有起来",
    lines: [
      String(input.reason || "等了 30 秒没看到终末地进程 —— 游戏没有启动"),
      "**第一次启动有概率起不来**，再点一次通常就好了。",
      "如果连续几次都不行，去「依赖」页看运行日志和自检结果。",
    ],
    promptAgain: true,
  };
}

// ── 完整性检查 ────────────────────────────────────────────────────────────

export interface IntegrityVerdict {
  /** 逐条检查结果（✓/✗ + 说明，失败项带路径）。 */
  lines: string[];
  bad: IntegrityCheck[];
  needsDownload: string[];
}

/** ⚠️ `ok === false` 的语义是「**有 critical 缺失**」，不是「接口没调通」——不许当成调用失败。 */
export function integrityVerdict(reply: IntegrityReply | null | undefined): IntegrityVerdict {
  const checks = (reply && reply.checks) || [];
  const bad = checks.filter((item) => item.ok === false);
  return {
    lines: checks.map((item) => (item.ok
      ? `✓ ${item.message || item.key}`
      : `✗ ${item.message || item.key}` + (item.path ? `\n    ${item.path}` : ""))),
    bad,
    needsDownload: (reply && Array.isArray(reply.needs_download)) ? reply.needs_download : [],
  };
}
