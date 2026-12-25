// SPDX-License-Identifier: AGPL-3.0-only
// 设置页的**判断**（纯函数）：分区表、路径拼接、下载线路/镜像表的整理、
// 后端返回值的"翻译成人话"、以及一串取值归一（端口 / 保留天数 / 更新通道）。
//
// 这些规则原先散在 SettingsPage.vue 的 1400 行里，既没有单测也不能复用：
// 页面改一次版就重写一遍，历史上"备份位置永远不显示""size_kb 读不到"这类 bug
// 全是"把后端返回字段猜错"造成的。收敛到这里之后：页面只把数据交给它、把结果画出来。
//
// ⚠️ 与后端的分工：后端拥有全部真相（config / state / 各种 get_* 返回值），
// 前端只做"这一屏显示什么"，不新增判定、不改后端语义。
import { humanSize } from "./format";
import type { ThemeAccent, ThemeBase } from "./theme";
import { THEME_ACCENTS, THEME_BASES, normalizeTheme } from "./theme";

/** 文案翻译器（t()）；领域层不认识 i18n，只接收这个能力。 */
export type Translator = (key: string) => string;

/** 后端返回的任意 JSON 结构（字段真源在后端，这里只做安全读取）。 */
export type BridgePayload = Record<string, unknown>;

// ── 安全读取（后端字段可能缺、可能是字符串化数字、可能是 null）──────────────
function obj(value: unknown): BridgePayload {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as BridgePayload)
    : {};
}

function list(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function str(value: unknown): string {
  if (value == null) return "";
  return String(value);
}

function num(value: unknown): number {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
}

function bool(value: unknown): boolean {
  return value === true;
}

// ── 分区表（左栏导航与独立切页共用，按使用频率从高到低排）────────────────────
export interface SettingsSectionMeta {
  /** 分区标识：DOM id 为 settings-section-<id>，左栏为 settings:section:<id>。 */
  id: string;
  /** 中文分区名（走 t()）。 */
  name: string;
}

export const DEFAULT_SETTINGS_SECTION = "maintenance";

export const SETTINGS_SECTIONS: readonly SettingsSectionMeta[] = [
  { id: "maintenance", name: "维护与诊断" },
  { id: "general", name: "通用" },
  { id: "appearance", name: "外观" },
  { id: "downloads", name: "下载" },
  { id: "paths", name: "路径" },
  { id: "webserver", name: "Web 服务" },
  { id: "about", name: "关于" },
];

/** 历史分区 id 别名（原独立「日志」已并入「维护与诊断」）。 */
const SECTION_ALIASES: Record<string, string> = {
  log: "maintenance",
};

/** 归一化分区 id；非法值返回空串。 */
export function normalizeSettingsSection(id: unknown): string {
  const raw = str(id);
  const mapped = SECTION_ALIASES[raw] ?? raw;
  return SETTINGS_SECTIONS.some((section) => section.id === mapped) ? mapped : "";
}

/** 合法分区 id（导航时校验用）。 */
export function isSettingsSection(id: unknown): boolean {
  return Boolean(normalizeSettingsSection(id));
}

// ── 版本分支 ─────────────────────────────────────────────────────────────────
/** 轻量版（不含 ReShade / DLSS5 / 第一人称链路）。缺省按完整版处理。 */
export function isLiteEdition(edition: unknown): boolean {
  return str(edition || "full").toLowerCase() === "lite";
}

/** 「使用内置 XXMI/EFMI」是否开着（开着时相关路径框由程序决定，必须置灰）。 */
export function usesBuiltinRuntime(settings: BridgePayload | null | undefined): boolean {
  return obj(settings).use_builtin_runtime !== false;
}

/** 「锁定所有路径」开着没有（后端 `get_state().paths_locked`）。 */
export function isPathLocked(state: BridgePayload | null | undefined): boolean {
  return bool(obj(state).paths_locked);
}

/** 锁着时**不许改**的键（后端 `get_state().locked_path_keys`；锁开关本身不在里面）。 */
export function lockedPathKeys(state: BridgePayload | null | undefined): string[] {
  return list(obj(state).locked_path_keys).map(str);
}

/**
 * 一行路径**显示**什么：锁着时一律显示**程序算的默认值**（`get_state().path_defaults`），
 * 不是配置里存的旧值 —— 灰着也要让人看见"它现在用的到底是哪个位置"。
 */
export function pathDisplayValue(
  state: BridgePayload | null | undefined,
  settings: BridgePayload | null | undefined,
  key: string,
): string {
  if (!isPathLocked(state)) return str(obj(settings)[key]);
  return str(obj(obj(state).path_defaults)[key]);
}


/**
 * 「中转 Mod 目录」这一栏该**显示**什么。
 *
 * 开内置时这个框是置灰的（由程序决定），显示值必须跟着**生效的那份 EFMI**走，
 * 而不是配置里存着的旧值：旧值可能是之前用外部 XXMI 时的 `D:\EFMI\Mods`，
 * 灰着显示它会让用户以为 Mod 还在那儿（2026-12-13 现场：Mod 铺一处、游戏读另一处）。
 * 外部模式下照旧显示用户自己填的值 —— 这时由他管。
 *
 * `staging_auto` 是后端给的**派生值**（`config.staging_auto_value`），已按同一判据算好。
 * 锁路径时它也按派生值显示（锁着 = 一律显示程序算的那个位置）。
 */
export function stagingDisplayValue(
  state: BridgePayload | null | undefined,
  settings: BridgePayload | null | undefined,
  fallback: unknown,
): string {
  if (isPathLocked(state)) return pathDisplayValue(state, settings, "staging_mods_dir") || str(fallback);
  if (!usesBuiltinRuntime(settings)) return str(fallback);
  return str(obj(settings).staging_auto || "") || str(fallback);
}

// ── 取值归一 ─────────────────────────────────────────────────────────────────
/** 端口：0..65535 的整数（0 = 每次启动随机）。非法输入回 0。 */
export function clampPort(value: unknown): number {
  const n = Math.floor(Number(value) || 0);
  if (!Number.isFinite(n) || n < 0) return 0;
  return Math.min(65535, n);
}

/** 运行日志保留天数：只认下拉里的四档 + 0（不按时间清理），其余按 14。 */
const RETENTION_DAYS = [7, 14, 30, 90] as const;
export function normalizeRetentionDays(value: unknown): number {
  if (String(value ?? "") === "0") return 0;
  const n = Math.floor(Number(value) || 0);
  return (RETENTION_DAYS as readonly number[]).includes(n) ? n : 14;
}

/** 更新通道：只认 stable / preview（其余按正式版）。 */
export function normalizeUpdateChannel(value: unknown): "stable" | "preview" {
  return str(value) === "preview" ? "preview" : "stable";
}

/** 背景不透明度：0..100 的整数（缺省 80）。 */
export function normalizeOpacity(value: unknown): number {
  const n = Math.round(Number(value));
  if (!Number.isFinite(n)) return 80;
  return Math.max(0, Math.min(100, n));
}

/**
 * 保存前的取值归一（**唯一一处**）：分区组件把输入原始值交上来，
 * 这里按"这个键后端要什么类型"把它变成合法值 —— 免得每个子组件各写一遍 Number()/夹取。
 */
export function normalizeSettingValue(key: string, value: unknown): unknown {
  switch (key) {
    case "log_retention_days":
      return normalizeRetentionDays(value);
    case "update_channel":
      return normalizeUpdateChannel(value);
    case "ui_api_port":
      return clampPort(value);
    case "ui_background_opacity":
      return normalizeOpacity(value);
    default:
      return value;
  }
}

// ── 主题选项（值来自领域层白名单，显示名走 t()）─────────────────────────────
export interface ThemeOption<T extends string> {
  value: T;
  label: string;
}

export function themeBaseOptions(t: Translator): ThemeOption<ThemeBase>[] {
  const labels: Record<ThemeBase, string> = { light: "浅色", dark: "深色" };
  return THEME_BASES.map((value) => ({ value, label: t(labels[value]) }));
}

export function themeAccentOptions(t: Translator): ThemeOption<ThemeAccent>[] {
  const labels: Record<ThemeAccent, string> = {
    blue: "默认蓝", amber: "琥珀", cyan: "青蓝", violet: "紫罗兰", emerald: "翡翠",
  };
  return THEME_ACCENTS.map((value) => ({ value, label: t(labels[value]) }));
}

/** 下拉 / 单选按钮的通用选项形状（值可能是数字，例如保留天数）。 */
export interface SelectOption {
  value: string | number;
  label: string;
}

/** 界面语言（中文为第一语言，英文是给外面用户的）。 */
export function languageOptions(): SelectOption[] {
  return [
    { value: "zh", label: "中文" },
    { value: "en", label: "English" },
  ];
}

/** 运行日志保留天数（0 = 不按时间清理）。 */
export function retentionOptions(t: Translator): SelectOption[] {
  return [
    { value: 7, label: t("保留 7 天") },
    { value: 14, label: t("保留 14 天") },
    { value: 30, label: t("保留 30 天") },
    { value: 90, label: t("保留 90 天") },
    { value: 0, label: t("不按时间清理") },
  ];
}

/**
 * ReShade 注入方式（2026-12-12 用户拍板：「外部注入用不了」）。
 *
 * 只剩两档：经 XXMI 注入库（默认）/ 不注入。外部注入在实机上跑不通，
 * 留着只会让人以为多一个选项 —— 旧配置（`external`）一律按"经注入库"处理。
 */
export function injectionOptions(t: Translator): SelectOption[] {
  return [
    { value: "xxmi_extra", label: t("XXMI 注入（推荐）") },
    { value: "none", label: t("不注入（只服装）") },
  ];
}

/** 把历史配置里的注入方式归一：只有明确"不注入"才是 none，其余一律经注入库。 */
export function normalizeInjection(value: unknown): string {
  return str(value).toLowerCase() === "none" ? "none" : "xxmi_extra";
}

/** 下载加速策略。 */
export function downloadBoostOptions(t: Translator): SelectOption[] {
  return [
    { value: "auto", label: t("自动（慢时并发）") },
    { value: "always", label: t("强制并发") },
    { value: "never", label: t("只用单连接") },
  ];
}

/** 下载线路策略。 */
export function downloadLineOptions(t: Translator): SelectOption[] {
  return [
    { value: "auto", label: t("自动（直连优先）") },
    { value: "direct", label: t("仅直连") },
    { value: "mirror", label: t("只用镜像") },
  ];
}

/** 更新通道（正式版默认；预览版指向预发布）。 */
export function updateChannelOptions(t: Translator): SelectOption[] {
  return [
    { value: "stable", label: t("正式版（推荐）") },
    { value: "preview", label: t("预览版（预发布）") },
  ];
}

/** 主题 → 合法 (底色, 强调色)（非法值回落，与 store 用的是同一份规则）。 */
export function resolveTheme(base: unknown, accent: unknown): [ThemeBase, ThemeAccent] {
  return normalizeTheme(base, accent);
}

// ── 路径 ─────────────────────────────────────────────────────────────────────
export interface SettingsPaths {
  controller: string;
  reshade: string;
  staging: string;
  mod_backup: string;
}

/** get_state() → 四个运行目录（state 里没有 paths，由 data_root + config 拼）。 */
export function settingsPathsOf(state: BridgePayload | null | undefined): SettingsPaths {
  const root = obj(state);
  const config = obj(root.config);
  return {
    controller: str(root.data_root),
    reshade: str(config.reshade_dll),
    staging: str(config.staging_mods_dir),
    mod_backup: str(config.mod_backup_dir),
  };
}

export interface RunDirRow {
  label: string;
  value: string;
  /** 打开时传给后端的目录标识（log() 返回的键）。 */
  kind: string;
}

/** 「运行目录」卡的三行（ReShade 只在完整版出现）。 */
export function runDirRows(paths: SettingsPaths, lite: boolean): RunDirRow[] {
  const rows: RunDirRow[] = [{ label: "Controller", value: paths.controller, kind: "controller" }];
  if (!lite) rows.push({ label: "ReShade", value: paths.reshade, kind: "reshade" });
  rows.push({ label: "Staging", value: paths.staging, kind: "staging" });
  return rows;
}

/**
 * 配置里的背景图（可能是绝对路径，也可能是相对数据根的路径）→ file:/// URL。
 * 空值返回空串（调用方据此决定显不显示预览）。
 */
export function backgroundImageUrl(config: BridgePayload | null | undefined, dataRoot: unknown): string {
  const raw = str(obj(config).ui_background_image).trim();
  if (!raw) return "";
  const root = str(dataRoot).replace(/[\\/]+$/, "");
  const isAbsolute = /^[A-Za-z]:[\\/]/.test(raw) || raw.startsWith("\\\\") || raw.startsWith("/");
  const absolute = isAbsolute ? raw : (root ? root + "\\" + raw.replace(/\//g, "\\") : raw);
  const encoded = encodeURI(absolute.replace(/\\/g, "/"))
    .replace(/#/g, "%23")
    .replace(/\?/g, "%3F");
  return "file:///" + encoded.replace(/^\/+/, "");
}

// ── 渲染 API（维护 → 运行状态那一格）────────────────────────────────────────
export interface RenderApiInfo {
  text: string;
  /** true = 服装 Mod 会不生效（Vulkan / D3D12），要用警告色。 */
  warn: boolean;
}

export function describeRenderApi(api: unknown, t: Translator): RenderApiInfo {
  const value = str(api).toLowerCase();
  if (value === "vulkan") {
    return { text: t("Vulkan —— 服装 Mod 不生效，请在启动器里选 DirectX 11"), warn: true };
  }
  if (value === "d3d12") {
    return { text: t("DirectX 12 —— 服装 Mod 不生效，请在启动器里选 DirectX 11"), warn: true };
  }
  if (value === "d3d11") return { text: "DirectX 11", warn: false };
  return { text: t("未知（还没启动过）"), warn: false };
}

// ── 官方基线（维护 → 维护操作）───────────────────────────────────────────────
/** 「官方基线」那一行：未读取 / 还没有 / 已就绪（带旧备份副本提示）。 */
export function describeGameOriginal(raw: unknown, t: Translator): string {
  const payload = obj(raw);
  if (!Object.keys(payload).length) return t("官方基线：未读取");
  if (!bool(payload.has_official)) return t("官方基线：还没有（点「获取官方基线」）");
  const tail = bool(payload.legacy_backup) ? t(" · 仍有旧的本地备份副本（可点「清理旧本地备份」）") : "";
  return t("官方基线：") + t("版本") + " " + str(payload.official_version || "?")
    + " · " + str(payload.message) + tail;
}

/** 是否要显示「清理旧本地备份」（只在后端说有旧副本时出现）。 */
export function hasLegacyBaselineBackup(raw: unknown): boolean {
  return bool(obj(raw).legacy_backup);
}

// ── 下载：镜像表 / 线路状况 ──────────────────────────────────────────────────
export interface DownloadLineView {
  name: string;
  ok: boolean;
  blocked: boolean;
  mbps: number;
  fails: number;
  /** 徽章色调（与 Badge 组件的 tone 对应）。 */
  tone: "danger" | "success" | "warning" | "muted";
  /** 徽章里那句状态。 */
  status: string;
}

export interface MirrorView {
  name: string;
  label: string;
  url: string;
  hint: string;
  selected: boolean;
}

export interface DownloadStatusView {
  lines: DownloadLineView[];
  mirrors: MirrorView[];
  /** 当前选中的镜像名（空串 = 自动）。 */
  selected: string;
  /** 「上次下载：线路 · x MB/s · 临时并发 ×N · 失败」。 */
  lastLine: string;
}

/** get_download_settings() → 这一屏要显示的东西（线路排序 / 徽章色调 / 上次摘要）。 */
export function describeDownloadStatus(raw: unknown, t: Translator): DownloadStatusView {
  const payload = obj(raw);
  const lines: DownloadLineView[] = list(payload.lines)
    .map((item) => {
      const row = obj(item);
      const name = str(row.line);
      const blocked = bool(row.blocked);
      const ok = bool(row.ok);
      const mbps = num(row.mbps);
      const fails = num(row.fails);
      let tone: DownloadLineView["tone"] = "muted";
      if (blocked) tone = "danger";
      else if (ok) tone = "success";
      else if (mbps > 0) tone = "warning";
      const status = blocked
        ? t("已封锁")
        : (mbps > 0 ? mbps.toFixed(2) + " MB/s" : (ok ? t("可用") : t("未测速")));
      return { name, ok, blocked, mbps, fails, tone, status };
    })
    .filter((line) => line.name);
  // 有速度的排前面（用户最关心"哪条线路能跑"）
  lines.sort((a, b) => (b.mbps - a.mbps) || (Number(a.blocked) - Number(b.blocked)));

  // 镜像表顺序由后端给定（自动 / 仅直连 / 各镜像），别在这里重排：
  // 下载器实际优先顺序以那个为准，前端排一遍就会"看到的和用到的不是一回事"。
  const mirrors: MirrorView[] = list(payload.mirrors)
    .map((item) => {
      const row = obj(item);
      return {
        name: str(row.name),
        label: str(row.label || row.name) || t("自动"),
        url: str(row.url),
        hint: str(row.hint),
        selected: bool(row.selected),
      };
    });
    // ⚠️ 这里**不过滤空 name**：name="" 就是「自动」那一条（后端给的合法选项）。
  const chosen = mirrors.find((mirror) => mirror.selected);

  return {
    lines,
    mirrors,
    selected: chosen ? chosen.name : "",
    lastLine: describeLastDownload(payload.status, t),
  };
}

/** 「上次下载：线路 · x MB/s（· 临时并发 ×N）（· 失败）」；没有记录返回空串。 */
export function describeLastDownload(status: unknown, t: Translator): string {
  const payload = obj(status);
  const last = obj(payload.last);
  const mbps = num(last.mbps);
  const line = str(last.line);
  if (!mbps && !line) return "";
  const parts: string[] = [];
  if (line) parts.push(line);
  if (mbps) parts.push(mbps.toFixed(2) + " MB/s");
  if (num(last.threads) > 1) parts.push(t("临时并发连接") + " × " + str(last.threads));
  if (last.ok === false) parts.push(t("失败"));
  return parts.join(" · ");
}

// ── 探针（调试 → 详细状态）───────────────────────────────────────────────────
export interface ProbeMeta {
  method: string;
  label: string;
}

/** 6 个探针（轻量版没有 DLSS5 链路，去掉那一条）。 */
export function probeList(lite: boolean): ProbeMeta[] {
  const all: ProbeMeta[] = [
    { method: "dlss5_status", label: "DLSS5 状态" },
    { method: "poser_status", label: "Poser 状态" },
    { method: "jiggle_efmi_status", label: "EndfieldJiggle 状态" },
    { method: "component_versions", label: "组件版本" },
    { method: "check_integrity", label: "完整性检查" },
    { method: "first_run_state", label: "初始化自检" },
  ];
  return lite ? all.filter((probe) => probe.method !== "dlss5_status") : all;
}

/** 日志框的占位文案（空态给"下一步动作"）。 */
export function probeIdleText(lite: boolean, t: Translator): string {
  return lite
    ? t("点上面的按钮查询：Poser / 组件版本 / 完整性 / 初始化自检。")
    : t("点上面的按钮查询：DLSS5 / Poser / 组件版本 / 完整性 / 初始化自检。");
}

// ── 后端返回值 → 人话（结果弹窗正文）────────────────────────────────────────
/** 把任意后端返回值整理成可读文本：各接口结构不同，这里做通用兜底 + 针对性美化。 */
export function formatResult(method: string, raw: unknown, t: Translator): string {
  if (raw == null) return t("（没有返回内容）");
  const payload = obj(raw);
  if (payload.ok === false) return t("失败：") + str(payload.message || payload.reason || t("未知原因"));
  switch (method) {
    case "read_launch_log": {
      const text = str(payload.text || payload.log).trim();
      if (!text) return t("启动日志是空的（可能还没启动过，或日志刚被清过）。");
      // 只给最后 400 行 —— 完整日志用户可以去运行目录看，弹窗里给尾巴最有用
      const all = text.split("\n");
      const tail = all.slice(-400).join("\n");
      return t("（共") + " " + all.length + " " + t("行，这里显示最后") + " "
        + Math.min(400, all.length) + " " + t("行）") + "\n\n" + tail;
    }
    case "poser_log_tail": {
      const lines = list(payload.lines).length ? list(payload.lines) : list(payload.tail);
      if (!lines.length) return str(payload.message) || t("没有 Poser 日志（可能还没用过摆姿功能）。");
      return t("路径：") + (str(payload.path) || t("（未知）")) + "\n\n" + lines.map(str).join("\n");
    }
    case "game_clean_audit": {
      const findings = list(payload.findings).map(obj);
      const head = [
        t("游戏目录：") + (str(payload.game_dir) || t("（未定位）")),
        t("第三方注入文件：") + " " + num(payload.injections) + " " + t("个"),
        num(payload.multi_instance) ? t("⚠ 检测到多个实例（") + str(payload.multi_instance) + t("）") : "",
        "",
      ].filter((line) => line !== "");
      if (!findings.length) return head.join("\n") + t("没有发现问题。");
      const body = findings.map((finding) => {
        // ⚠️ 后端给的是 size（字节），不是 size_kb —— 读错就永远不显示大小。
        const size = num(finding.size) ? "　" + humanSize(num(finding.size)) : "";
        const title = str(finding.label || finding.name || finding.path);
        const detail = str(finding.detail) ? "　" + str(finding.detail) : "";
        return "· " + title + size + detail;
      });
      return head.join("\n") + findings.length + " " + t("项：") + "\n" + body.join("\n");
    }
    case "game_clean_backup_and_clean":
    case "game_clean_restore":
    case "clean_game_injections":
    case "restore_game_injections": {
      const actions = list(payload.actions).length
        ? list(payload.actions)
        : (list(payload.moved).length ? list(payload.moved) : list(payload.items));
      const lines = [str(payload.message) || t("完成。")];
      if (actions.length) {
        lines.push("", actions.length + " " + t("项："));
        for (const action of actions.slice(0, 60)) {
          const row = obj(action);
          lines.push("· " + (typeof action === "string"
            ? action
            : (str(row.label || row.name || row.path) || JSON.stringify(action))));
        }
        if (actions.length > 60) lines.push(t("…另有") + " " + (actions.length - 60) + " " + t("项"));
      }
      // ⚠️ 后端返回的键是 backup_dir：这是用户唯一能找回被移走文件的线索，必须显示。
      const backupDir = str(payload.backup_dir || payload.backup);
      if (backupDir) lines.push("", t("备份位置：") + backupDir);
      return lines.join("\n");
    }
    case "check_component_updates": {
      const components = list(payload.components).length
        ? list(payload.components)
        : (list(payload.items).length ? list(payload.items) : list(payload.updates));
      if (!components.length && !payload.report) return str(payload.message) || t("没有可检查的组件。");
      const lines = components.map((component) => {
        const row = obj(component);
        const current = str(row.current || row.installed) || t("未装");
        const latest = str(row.latest || row.available);
        const tail = bool(row.update_available) ? "　→ " + latest + t("【有新版】") : "　" + t("（已是最新）");
        return "· " + str(row.display || row.name || row.key) + "：" + current + (latest ? tail : "");
      });
      return lines.length ? lines.join("\n") : (str(payload.message) || t("检查完成。"));
    }
    case "check_app_update": {
      if (payload.error) return t("检查失败：") + str(payload.error);
      const lines: string[] = [];
      if (payload.current) lines.push(t("当前版本：") + str(payload.current));
      if (payload.latest) lines.push(t("最新版本：") + str(payload.latest));
      const published = payload.published || payload.published_at;
      if (published) lines.push(t("发布时间：") + str(published));
      if (num(payload.asset_size)) {
        lines.push(t("更新包大小：") + (num(payload.asset_size) / 1048576).toFixed(1) + " MB");
      }
      if (bool(payload.update_available)) lines.push("", t("有新版本可以更新。"));
      else lines.push("", t("已经是最新版。"));
      if (payload.notes) lines.push("", t("更新说明："), str(payload.notes).slice(0, 1200));
      return lines.join("\n");
    }
    case "force_close_game": {
      const killed = list(payload.killed).map(str);
      if (!killed.length) return t("没有发现残留的游戏进程。");
      const errors = list(payload.errors).map(str);
      return t("已结束") + " " + killed.length + " " + t("个进程：") + "\n"
        + killed.map((name) => "· " + name).join("\n")
        + (errors.length
          ? "\n\n" + errors.length + " " + t("项没能结束：") + "\n" + errors.map((name) => "· " + name).join("\n")
          : "");
    }
    default:
      break;
  }
  // 通用兜底：优先挑常见的"内容字段"，都没有才把 JSON 打出来（截断）
  for (const key of ["message", "text", "log", "summary"]) {
    const value = payload[key];
    if (typeof value === "string" && value.trim()) return value;
  }
  return JSON.stringify(payload, null, 1).slice(0, 4000);
}

// ── 自检（一键检测全部）──────────────────────────────────────────────────────
export interface SelfCheckReport {
  title: string;
  message: string;
}

/** ensure_initialized() → 自检报告弹窗（每条 check + 待人工处理项数）。 */
export function describeSelfCheck(raw: unknown, t: Translator): SelfCheckReport {
  const payload = obj(raw);
  const checks = payload.checks || payload.report;
  const entries: BridgePayload[] = Array.isArray(checks)
    ? checks.map(obj)
    : Object.entries(obj(checks)).map(([key, value]) => ({ key, ...obj(value) }));
  const lines: string[] = entries.map((check) => {
    const mark = check.ok === false ? "✗" : (bool(check.manual) ? "!" : "✓");
    const extra = str(check.message) ? "　" + str(check.message) : "";
    return mark + " " + str(check.label || check.key || check.name) + extra;
  });
  const actions = list(payload.actions).map(str);
  const pending = list(payload.pending).map(obj);
  if (actions.length) lines.push("", t("已自动处理："), ...actions.map((action) => "· " + action));
  if (pending.length) {
    lines.push("", t("还有") + " " + pending.length + " " + t("项需要你处理："));
    // ⚠️ 后端 pending 是字典列表（key / ok / fixed / manual / message）：
    // 直接拼模板会输出 [object Object]。
    for (const item of pending) {
      lines.push("· " + (str(item.message || item.label) || str(item.key) || JSON.stringify(item)));
    }
  }
  const bad = entries.filter((check) => check.ok === false).length;
  return {
    title: bad ? t("自检完成：") + bad + " " + t("项有问题") : t("自检完成：全部正常"),
    message: lines.length ? lines.join("\n") : t("自检完成，没有需要处理的内容。"),
  };
}

// ── 官方核对计划（还原游戏本体那一步）───────────────────────────────────────
export interface RepairPlan {
  state: string;
  message: string;
  needDownload: BridgePayload[];
  needRemove: BridgePayload[];
}

export function describeRepairPlan(raw: unknown): RepairPlan {
  const payload = obj(raw);
  return {
    state: str(payload.state),
    message: str(payload.message),
    needDownload: list(payload.need_download).map(obj),
    needRemove: list(payload.need_remove).map(obj),
  };
}

/** 一条"与官方不一致的文件"的可读行（相对路径 + 本地 → 官方）。 */
export function repairPlanLine(item: BridgePayload): string {
  return "· " + str(item.relative) + "  " + humanSize(num(item.local_size))
    + " → " + humanSize(num(item.official_size));
}

// ── 动作清单（维护卡里的按钮组，顺序冻结）──────────────────────────────────
export interface ActionButton {
  /** 显示名（走 t()）。 */
  label: string;
  /** 本页动作名（视图模型里的键）或后端方法名。 */
  action: string;
  /** primary = 第一主操作；danger = 会改文件且不可轻易撤销。 */
  variant: "primary" | "danger" | "secondary";
}