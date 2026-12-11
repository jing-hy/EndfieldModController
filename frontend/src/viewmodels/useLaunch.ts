// SPDX-License-Identifier: AGPL-3.0-only
// 启动页的**视图模型**：这一屏该显示什么、点下去按什么顺序调谁。
//
// 分工（整洁架构）：
//   · 判断（开关锁、按钮布局、状态行、日志行着色、预警取值）在 `domain/launch.ts`（纯函数）；
//   · 本层管编排与副作用：轮询、串行化一次点击、弹窗动作、跳页、日志增量追加；
//   · 视图（LaunchPage + components/launch/*）只吃属性、只发事件。
//
// ⚠️ **一键启动的顺序一个字都不许动**（门禁 → 内置组件 → 版本表 → VC++ → launch → 跟日志 → 看结果）：
//    它是用户实测踩出来的顺序，重排会把「静默下载 58MB」「拉起 4 个 EFMI」这类事故放回来。
import { computed, onActivated, onMounted, onUnmounted, ref } from "vue";
import { call } from "../lib/bridge.js";
import { t } from "../lib/i18n.js";
import { loadSettings, saveSetting, settings, syncConfig } from "../lib/settings.js";
import { showAlert, showToast } from "../lib/dialog.js";
import * as dialogApi from "../lib/dialog.js";
import { promptVcRuntimeInstall } from "../lib/vcRuntime.js";
import { refreshState, store } from "../store.js";
import {
  LAUNCH_SWITCHES,
  RESHADE_LOCK_REASON,
  alertChoiceAction,
  alertHoldSeconds,
  appendLogLine,
  hasLaunchFailure,
  integrityVerdict,
  isLiteEdition,
  isSwitchLocked,
  isSwitchOn,
  launchLayout,
  launchOutcome,
  launchStatus,
  logLines,
  logStatus,
  normalizeLogText,
  renderApiNotice,
  risksVerdict,
  stageText,
  visibleSwitches,
  type AlertItem,
  type AlertsGate,
  type AntivirusReply,
  type FileWatchdogReply,
  type FirstRunReply,
  type IntegrityReply,
  type LaunchLogReply,
  type LaunchReply,
  type LaunchSwitchSpec,
  type RepairReply,
  type RisksReply,
  type RunningReply,
  type ToggleReply,
  type UpdatesReply,
  type VcRuntimeReply,
} from "../domain/launch";

/** 一行开关在界面上的样子（视图只读它，不再自己判断）。 */
export interface SwitchRow {
  key: string;
  label: string;
  desc: string;
  on: boolean;
  locked: boolean;
  emphasis: boolean;
  /** 上一次动作还没落地（连点无效）。 */
  pending: boolean;
}

// ⚠️ `lib/dialog.d.ts`（主控维护的共享类型声明）还没写全：真实实现里有 `holdSeconds` 与进度提示两件，
//    声明文件里没有。这里**显式收窄一次**，不擅自改共享文件（已在回报里列给主控）。
interface ModalDialogOptions {
  title: string;
  message: string;
  okText?: string;
  cancelText?: string;
  showCancel?: boolean;
  focusCancel?: boolean;
  holdSeconds?: number;
  extraButtons?: Array<{ text: string; value: string }>;
}

const showModalDialog = dialogApi.showModalDialog as unknown as
  (options: ModalDialogOptions) => Promise<unknown>;

const progressToast = dialogApi as unknown as {
  showProgressToast: (key: string, text: string) => void;
  hideProgressToast: (key: string) => void;
};

const LOG_POLL_MS = 1500;
const LOG_POLL_WINDOW_MS = 60000;
const GAME_POLL_MS = 3000;

export function useLaunch() {
  // ── 本屏状态 ────────────────────────────────────────────────────────────
  const running = ref(false);
  const hotReloading = ref(false);
  const gameLive = ref(false);
  const logText = ref("");
  const logPolling = ref(false);
  const renderApi = ref("");
  const pendingKeys = ref<string[]>([]);
  const antivirusInfo = ref<AntivirusReply | null>(null);
  let antivirusPrompted = false;

  let logTimer: ReturnType<typeof setInterval> | null = null;
  let logStopTimer: ReturnType<typeof setTimeout> | null = null;
  let liveTimer: ReturnType<typeof setInterval> | null = null;

  const config = computed(() => settings as Record<string, unknown>);
  const edition = computed(() => (store.state ? store.state.edition : undefined));
  const lite = computed(() => isLiteEdition(edition.value));

  // ── 派生：状态行 / 布局 / 开关行 / 日志 ─────────────────────────────────
  const status = computed(() => launchStatus({
    ready: !!store.ready,
    running: running.value,
    hotReloading: hotReloading.value,
    gameLive: gameLive.value,
    lastFailed: hasLaunchFailure(logText.value),
  }));

  const layout = computed(() => launchLayout(gameLive.value));
  const stage = computed(() => stageText(store.state));
  const renderNotice = computed(() => renderApiNotice(renderApi.value));

  const switchRows = computed<SwitchRow[]>(() =>
    visibleSwitches(edition.value).map((spec) => {
      const locked = isSwitchLocked(config.value, spec);
      return {
        key: spec.key,
        label: t(spec.name),
        desc: t(locked ? RESHADE_LOCK_REASON : spec.desc),
        on: isSwitchOn(config.value, spec.key),
        locked,
        emphasis: !!spec.emphasis,
        pending: pendingKeys.value.includes(spec.key),
      };
    }),
  );

  const logLineList = computed(() => logLines(logText.value));
  const logBadge = computed(() => logStatus({
    polling: logPolling.value,
    running: running.value,
    hasText: logLineList.value.length > 0,
  }));

  // ── 开关动作（拨一下 = 一次真实后端动作，不只是写配置）──────────────────
  // ⚠️ 乳摇 / Poser **拨动即装卸**（用户定过「滑块要真的有用，不要做表面功夫」），
  //    Poser 首次开启还要先补安装包（0.9.5 的顺序）。
  async function applySwitch(spec: LaunchSwitchSpec, value: boolean): Promise<unknown> {
    switch (spec.key) {
      case "reshade_disabled":
        return call("set_reshade_disabled", value);
      case "dlss5_addon_enabled":
        return call("set_component_addon", "dlss5", value);
      case "firstperson_addon_enabled":
        return call("set_component_addon", "firstperson", value);
      case "panel_enabled":
        return call("set_panel_enabled", value);
      case "hotkey_takeover":
        return call("set_hotkey_takeover", value);
      case "secondary_motion_injection":
        return call(value ? "secondary_motion_install" : "secondary_motion_uninstall");
      case "poser_injection": {
        if (value) {
          const installed = await call<{ ok?: boolean; message?: string }>("poser_install");
          if (installed && installed.ok === false) return installed;   // 装机失败就别翻开关
        }
        return call("set_poser_enabled", value);
      }
      default:
        return null;   // 没有专用接口的（皮肤 Mod）只写配置
    }
  }

  /** settings 是 JS 侧的 reactive 对象（TS 侧只认得成 {}），写它要显式收窄。 */
  function writeSetting(key: string, value: unknown): void {
    (settings as Record<string, unknown>)[key] = value;
  }

  async function toggleSwitch(row: SwitchRow): Promise<void> {
    if (!row || !row.key) return;
    if (pendingKeys.value.includes(row.key)) return;               // 上一个动作还没落地
    const spec = LAUNCH_SWITCHES.find((item) => item.key === row.key);
    if (!spec) return;
    // 锁住的开关**点不动**（DOM 上已 disabled；后端在 set_component_addon 里还会再拒一次）
    if (row.locked || isSwitchLocked(config.value, spec)) return;
    const next = !isSwitchOn(config.value, spec.key);
    pendingKeys.value = [...pendingKeys.value, spec.key];
    writeSetting(spec.key, next);                                  // 先动界面，避免点了没反应
    try {
      const hasOwnApply = spec.key !== "efmi_injection";
      if (hasOwnApply) {
        const reply = (await applySwitch(spec, next)) as ToggleReply | null;
        // 后端回传 config = **你的选择已经落进配置**（它才是下次启动的依据）。
        const persisted = !!(reply && reply.config && typeof reply.config === "object"
          && spec.key in reply.config);
        if (reply && reply.ok === false && !persisted) {
          writeSetting(spec.key, !next);
          syncConfig(spec.key, !next);
          await showAlert(t("没能改这个开关"), reply.message || t("未知原因"));
          return;
        }
        if (reply && reply.ok === false && persisted) {
          // 做了但没做全（找不到注入源 / 游戏正在运行占用 dll）：开关保持你点的样子，
          // 把遗留问题说清楚 —— 弹回去才是真正的「关不掉」。
          await showAlert(t("开关已改，但有遗留问题"),
            reply.message || (reply.warnings || []).join("\n") || t("未知原因"));
        }
        const applied = persisted && reply && reply.config
          ? reply.config[spec.key]
          : next;
        writeSetting(spec.key, applied);
        syncConfig(spec.key, applied);
      } else {
        await saveSetting(spec.key, next);
      }
      // ⚠️ 不 await 整份刷新（用户反馈「点了几秒才同步」）：值已经由后端回传同步进 store，刷新丢后台。
      refreshState().then(() => loadSettings()).catch(() => {});
    } catch {
      /* call() 已经弹过窗 */
    } finally {
      pendingKeys.value = pendingKeys.value.filter((key) => key !== spec.key);
    }
  }

  // ── 日志：轮询后端 launch.log（先立刻拉一次，再 1.5 秒一次，60 秒后停）────
  async function pullLaunchLog(): Promise<void> {
    try {
      const reply = await call<LaunchLogReply>("read_launch_log", 200);
      const text = normalizeLogText(reply && reply.text);
      if (text) logText.value = text;
    } catch {
      /* 读不到就保持原样 */
    }
  }

  function startLogPolling(): void {
    logPolling.value = true;
    if (logTimer) return;
    logTimer = setInterval(() => { void pullLaunchLog(); }, LOG_POLL_MS);
    logStopTimer = setTimeout(() => stopLogPolling(), LOG_POLL_WINDOW_MS);
  }

  function stopLogPolling(): void {
    logPolling.value = false;
    if (logTimer) { clearInterval(logTimer); logTimer = null; }
    if (logStopTimer) { clearTimeout(logStopTimer); logStopTimer = null; }
  }

  /** 往日志框追加一行（前端自己的状态说明与后端日志同框）。 */
  function appendLog(line: string): void {
    logText.value = appendLogLine(logText.value, line);
  }

  // ── 「游戏在不在跑」：只用来决定按钮布局，一次 IPC 查询开销极小 ──────────
  async function refreshGameLive(): Promise<void> {
    try {
      const reply = await call<RunningReply>("game_running");
      gameLive.value = !!(reply && reply.running);
    } catch {
      /* 查询失败保持原状态，不能因为一次失败把按钮弹回去 */
    }
  }

  // ── 热重载：改配置按 F10（游戏不用重启）──────────────────────────────────
  async function hotReload(): Promise<void> {
    if (hotReloading.value) return;                 // 一次点击 = 一次热重载
    hotReloading.value = true;
    appendLog(t("热重载：先重铺配置，再给游戏发 F10…"));
    startLogPolling();
    try {
      const reply = await call<{ ok?: boolean; message?: string }>("hot_reload");
      const message = (reply && reply.message) || t("热重载已发起");
      appendLog(message);
      if (reply && reply.ok === false) {
        await showModalDialog({ title: t("热重载没成功"), message: String(message) });
      }
    } catch (e) {
      appendLog(t("热重载失败：") + String((e as Error)?.message || e));
    } finally {
      hotReloading.value = false;
      void refreshGameLive();
    }
  }

  // ── 启动前预警（三段 + 杀毒）────────────────────────────────────────────
  /** ① 异常状态：critical 每次弹、强制停留（秒数来自仓库里的 alerts.json）。 */
  async function alertGate(): Promise<boolean> {
    let gate: AlertsGate | null;
    try {
      gate = await call<AlertsGate>("prelaunch_alerts");
    } catch {
      return true;                    // 查不到就放行，不能因为检查本身挡住启动
    }
    if (!gate || !gate.blocking) return true;
    for (const alert of (gate.alerts || []) as AlertItem[]) {
      const hold = alertHoldSeconds(alert, gate);
      const lines: string[] = [alert.title || t("异常状态"), ""];
      if (alert.body) lines.push(String(alert.body), "");
      if (alert.url) lines.push(t("详情：") + alert.url, "");
      lines.push(
        hold > 0 ? t("（请先读完，") + hold + t(" 秒后按钮才可点）") : "",
        "",
        t("「还原配置」= 关掉所有注入开关 + 把游戏目录的第三方文件备份移走（可恢复）"),
        t("「保持配置」= 什么都不动，只是这次不启动"),
        t("「仍然启动」= 照常启动（配置有问题的话很可能起不来）"),
      );
      const choice = await showModalDialog({
        title: t("检测到异常状态"),
        message: lines.filter((line) => line !== "").join("\n"),
        okText: t("还原配置（推荐）"),
        cancelText: t("保持配置，不启动"),
        holdSeconds: hold,
        extraButtons: [{ text: t("仍然启动"), value: "launch" }],
      });
      const action = alertChoiceAction(choice);
      try {
        await call("alert_action", String(alert.id || ""), action);
      } catch {
        /* 后端会记日志 */
      }
      if (action !== "launch") {
        appendLog(action === "restore"
          ? t("已按你的选择还原配置，这次不启动。")
          : t("已保持配置，这次不启动。"));
        return false;
      }
      appendLog(t("你选择了「仍然启动」，继续。"));
    }
    return true;
  }

  /** ② 启动前风险：资源冲突 / 崩溃记忆（两者分开讲，不许混成一句）。 */
  async function riskGate(): Promise<boolean> {
    let risks: RisksReply | null;
    try {
      risks = await call<RisksReply>("prelaunch_risks");
    } catch {
      return true;
    }
    const verdict = risksVerdict(risks);
    if (!verdict.risky) return true;
    const lines: string[] = [];
    if (verdict.conflicts.length) {
      lines.push(t("**资源冲突**（这些 Mod 改的是同一批资源，同时开常常会让游戏崩）："));
      for (const item of verdict.conflicts.slice(0, 6)) {
        lines.push("· " + (item.label || item.group || t("一组 Mod")));
      }
      lines.push("");
    }
    if (verdict.crashed.length) {
      lines.push(t("**以前崩过**（这套组合在你这台机器上留下过崩溃记录）："));
      for (const item of verdict.crashed.slice(0, 6)) {
        const when = item.checked_at ? `（${item.checked_at}）` : "";
        lines.push("· " + (item.label || item.group || t("一组 Mod")) + when);
      }
      lines.push("", t("（以前崩过 ≠ 现在一定冲突；后来跑通过的话记录会被自动忽略。）"));
    }
    const cleanup = await showModalDialog({
      title: t(verdict.title),
      message: lines.join("\n"),
      okText: t("先去清理"),
      cancelText: t("仍然启动"),
      focusCancel: false,
    });
    if (cleanup) {
      store.tab = "library";
      appendLog(t("已按提示先去清理冲突，这次不启动。"));
      return false;
    }
    appendLog(t("你选择了「仍然启动」，继续。"));
    return true;
  }

  /** ③ 文件守护：关键文件被反复删 ⇒ 建议加杀毒白名单（只提醒，不拦启动）。 */
  async function fileWatchdogGate(): Promise<boolean> {
    try {
      const info = store.state.file_watchdog as FileWatchdogReply | undefined;
      if (!info || !info.flagged || info.acknowledged) return true;
      const names = (info.files || []).slice(0, 6)
        .map((file) => "· " + String(file.name || file)).join("\n");
      const acknowledged = await showModalDialog({
        title: t("有文件被反复删除"),
        message: [
          t("这些关键文件被删掉过不止一次："),
          names || t("（见日志）"),
          "",
          t("**多半是杀毒软件误删**。建议把下面这个目录加进杀毒软件的白名单："),
          String(info.watch_dir || store.state.data_root || ""),
          "",
          t("选「知道了」以后不再提醒；选「继续提醒」则会保留这条提醒。"),
        ].join("\n"),
        okText: t("知道了，不再提醒"),
        cancelText: t("继续提醒我"),
      });
      if (acknowledged) {
        try { await call("file_watchdog_ack"); } catch { /* 忽略 */ }
        await refreshState();
      }
      return true;                    // 这条只是提醒，不拦启动
    } catch {
      return true;
    }
  }

  /** ④ 杀毒：Defender 处置过要与本程序相关的文件 ⇒ 说清并给一键还原。 */
  async function antivirusGate(): Promise<boolean> {
    const info = antivirusInfo.value;
    if (!info || antivirusPrompted) return true;
    const hits = info.detections || [];
    if (!hits.length) return true;
    antivirusPrompted = true;
    const names: string[] = [];
    for (const hit of hits.slice(0, 3)) {
      for (const file of (hit.files || []).slice(0, 3)) names.push("· " + file);
    }
    const ok = await showModalDialog({
      title: t("Windows Defender 处理过这些文件"),
      message: [
        t("Defender 最近隔离 / 删除了本程序或游戏要用的文件："),
        ...names,
        "",
        t("缺了它们游戏可能起不来、或者装好的功能失效。点下面的按钮把它们从隔离区还原回去。"),
        t("若反复发生，可在设置里确认「自动加 Defender 白名单」是开着的（默认开）。"),
      ].join("\n"),
      okText: t("从隔离区还原"),
      cancelText: t("知道了"),
    });
    if (!ok) return true;
    let done = 0;
    for (const hit of hits) {
      for (const file of (hit.files || []).slice(0, 3)) {
        try {
          const reply = await call<{ ok?: boolean }>("antivirus_restore", file);
          if (reply && reply.ok) done += 1;
        } catch {
          /* 单个失败不影响其它 */
        }
      }
    }
    showToast(
      done ? t("已还原") + " " + done + " " + t("个文件") : t("还原没成功，原始错误在日志里"),
      done ? "success" : "danger",
    );
    return true;
  }

  /** 三段预警按顺序跑；任一环节用户选择「不启动」就返回 false。 */
  async function preflightGate(): Promise<boolean> {
    if (!(await alertGate())) return false;
    if (!(await riskGate())) return false;
    await fileWatchdogGate();
    await antivirusGate();
    return true;
  }

  // ── 跳「下载」页（缺组件 / 缺系统模块都走它）────────────────────────────
  function goToDepsDownload(keys: string[]): void {
    const list = (Array.isArray(keys) ? keys : []).filter(Boolean);
    appendLog(
      t("有") + " " + list.length + " " + t("项需要联网下载：") + list.join(t("、"))
      + " " + t("—— 已跳到「下载」页开始下载"),
    );
    store.autoStartDepsNote = t("完整性检查发现") + " " + list.length + " " + t("项缺失，开始联网下载补齐…");
    store.autoStartDeps = true;
    store.tab = "downloads";
    showToast(t("已跳到「下载」页，正在开始下载…"), "info");
  }

  // ── 一键启动（顺序冻结）──────────────────────────────────────────────────
  async function oneClick(): Promise<void> {
    // 「正在启动」**必须早于任何 await**：否则快速双击会并发跑进两趟完整流程、各调一次 launch
    //（用户实测两个进程相隔 68 毫秒，任务管理器里 4 个 XXMI Launcher）。
    if (running.value) return;
    running.value = true;
    if (!(await preflightGate())) { running.value = false; return; }

    // 内置组件本地根本没有 ⇒ 直接送到「下载」页（绝不在这里静默下几十 MB）。
    try {
      const firstRun = await call<FirstRunReply>("first_run_state");
      const missing = (firstRun && firstRun.missing_required) || [];
      if (missing.length) {
        goToDepsDownload(missing);
        running.value = false;
        return;
      }
    } catch { /* 查不到就照常启动，绝不因为它挡住用户 */ }

    // 随包版本表（本地读，微秒级；旧版 exe 没有这张表 ⇒ 空列表 ⇒ 自动跳过）。
    try {
      const updates = await call<UpdatesReply>("pending_component_updates");
      const outdated = (updates && updates.outdated) || [];
      if (outdated.length) {
        const lines = outdated
          .map((item) => "· " + (item.display || item.key) + t("：") + item.current + " → " + item.latest)
          .join("\n");
        const go = await showModalDialog({
          title: outdated.length + " " + t("个组件有新版本"),
          message: t("这些组件有新版本可用：") + "\n" + lines + "\n\n"
            + t("去「下载」页点「一键更新全部组件」就能装上（那里有进度和速度）。") + "\n\n"
            + t("想先不管、直接启动也可以。"),
          okText: t("去下载页更新"),
          cancelText: t("仍然启动"),
        });
        if (go) {
          store.autoStartDeps = true;
          store.tab = "downloads";
          running.value = false;          // ★ 早退必须复位，否则按钮永远灰着
          return;
        }
      }
    } catch { /* 查不到就照常启动 */ }

    // 缺 VC++ 运行库 ⇒ 建议安装一次（跳过也照常启动）。轻量版没有那条链路，跳过。
    if (!lite.value) {
      try {
        const vc = await call<VcRuntimeReply>("vc_runtime_status");
        if (vc && Array.isArray(vc.missing) && vc.missing.length) await promptVcRuntimeInstall();
      } catch { /* 查不到就别挡启动 */ }
    }

    try {
      const result = await call<LaunchReply>("launch");
      // 缺系统模块不再是死路：说清缺哪些 dll，送去「下载」页从官方 CDN 补回，补完自动回来继续。
      if (result && result.ok === false && result.code === "system_module_missing") {
        const names = (result.missing_modules || []).join(t("、")) || t("未知文件");
        appendLog(t("缺少系统模块：") + names
          + t(" —— 已转到「下载」页从官方 CDN 补回，补完自动回来继续启动"));
        showToast(t("缺少系统模块：") + names + t("，已转到「下载」页补回"), "warning");
        store.autoStartOfficialNote = t("缺少系统模块") + " " + names + t("，正在从官方 CDN 补回…");
        store.autoStartOfficialRepair = true;
        store.resumeLaunchAfterRepair = true;
        store.tab = "downloads";
        return;                          // finally 会复位按钮
      }
      renderApi.value = String((store.state && store.state.render_api) || "");
      // ⚠️ 不打印 launch() 的返回值（那是 JSON，不是启动过程）—— 跟日志才看得出发生了什么。
      await pullLaunchLog();
      startLogPolling();
      // 下半段（等 XXMI 退出 → 看游戏起没起来）独立跑，不挡按钮的「正在启动…」。
      void watchLaunchOutcome();
    } catch (e) {
      appendLog(t("启动失败：") + String((e as Error)?.message || e));
    } finally {
      running.value = false;
    }
  }

  // ── 一键启动的下半段：XXMI 退出后看终末地到底起没起来 ────────────────────
  async function waitXxmiClosed(timeoutMs = 10 * 60 * 1000): Promise<boolean> {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
      await new Promise((resolve) => setTimeout(resolve, 2000));
      try {
        const state = await call<RunningReply>("xxmi_running");
        if (!state || !state.running) return true;
      } catch { /* 查询失败不拦路，继续等 */ }
    }
    return false;
  }

  async function watchGameAfterXxmi(appearMs = 30000, aliveMs = 10000)
    : Promise<{ ok: boolean; reason: string }> {
    const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
    const appearDeadline = Date.now() + appearMs;
    let sawGame = false;
    while (Date.now() < appearDeadline) {
      await sleep(1000);
      try {
        const reply = await call<RunningReply>("game_running");
        if (reply && reply.running) { sawGame = true; break; }
      } catch { /* 查询失败继续等 */ }
    }
    if (!sawGame) return { ok: false, reason: t("等了 30 秒没看到终末地进程 —— 游戏没有启动") };
    const aliveDeadline = Date.now() + aliveMs;
    while (Date.now() < aliveDeadline) {
      await sleep(1000);
      try {
        const reply = await call<RunningReply>("game_running");
        // 查询失败**当作还在跑**（不能因为一次失败就说人家崩了）
        if (reply && !reply.running) {
          return { ok: false, reason: t("终末地启动后 10 秒内就退出了（启动失败）") };
        }
      } catch { /* 当作还在跑 */ }
    }
    return { ok: true, reason: "" };
  }

  async function watchLaunchOutcome(): Promise<void> {
    const closed = await waitXxmiClosed();
    if (!closed) {
      appendLog(t("等了 10 分钟 XXMI Launcher 还开着，就不再往下判定了（它可能还在正常工作）。"));
      return;
    }
    // 「这一次算不算第一次启动」不能用 first_run（它只看内置组件装没装）。
    let needSecondStart = false;
    try {
      const firstRun = await call<FirstRunReply>("first_run_state");
      needSecondStart = !!(firstRun
        && (firstRun.first_run || firstRun.needs_second_start || firstRun.uninitialized));
    } catch { /* 拿不到就不按「第一次」提示 */ }
    const game = await watchGameAfterXxmi();
    const verdict = launchOutcome({ gameOk: game.ok, needSecondStart, reason: game.reason });
    if (!verdict.promptAgain) return;                    // 起来了、也不是第一次 → 静默成功
    const again = await showModalDialog({
      title: t(verdict.title),
      message: verdict.lines.map((line) => t(line)).join("\n"),
      okText: t("再次启动"),
      cancelText: t("先不启动"),
    });
    if (again) {
      appendLog(t("按提示再来一次一键启动…"));
      await oneClick();
    }
  }

  // ── 工具动作 ────────────────────────────────────────────────────────────
  /** ⚠️ 不能静默：失败要看返回值并说清楚（历史上这里吞掉异常 ⇒「点了没反应」）。 */
  async function run(method: Parameters<typeof call>[0], ...args: unknown[]): Promise<unknown> {
    try {
      const result = await call<Record<string, unknown>>(method, ...args);
      if (result && result.ok === false) {
        await showAlert(t("操作未完成"), String(result.message || result.reason || t("未知原因")));
      }
      return result;
    } catch (e) {
      await showAlert(t("操作失败"), String((e as Error)?.message || e || t("未知原因")));
      return null;
    }
  }

  /** 完整性检查 → 能本地修的修，要联网的送去「下载」页。 */
  async function checkIntegrity(): Promise<void> {
    let reply: IntegrityReply | null;
    try {
      reply = await call<IntegrityReply>("check_integrity");
    } catch (e) {
      await showAlert(t("完整性检查失败"), String((e as Error)?.message || e || t("未知原因")));
      return;
    }
    if (!reply || typeof reply !== "object") {
      await showAlert(t("完整性检查失败"), t("后端没有返回检查结果。"));
      return;
    }
    const verdict = integrityVerdict(reply);
    if (!verdict.bad.length) {
      await showModalDialog({
        title: t("完整性检查：全部正常"),
        message: verdict.lines.join("\n") || t("没有可检查的项。"),
        okText: t("知道了"),
        showCancel: false,
      });
      return;
    }
    const head = verdict.needsDownload.length
      ? "\n\n" + t("其中") + " **" + verdict.needsDownload.length + " " + t("项需要联网下载")
        + "** " + t("才能补齐：") + "\n    " + verdict.needsDownload.join(t("、"))
      : "";
    const go = await showModalDialog({
      title: t("完整性检查：") + verdict.bad.length + " " + t("项缺失"),
      message: verdict.lines.join("\n") + head + "\n\n"
        + t("要不要现在自动修复？（**只做本地能做的**：补文件、写配置、重建 staging；需要下载的部分会引导你去「下载」页）"),
      okText: verdict.needsDownload.length ? t("去下载页下载") : t("自动修复"),
      cancelText: verdict.needsDownload.length ? t("先本地修复") : t("先不修"),
    });
    if (go && verdict.needsDownload.length) {
      goToDepsDownload(verdict.needsDownload);
      return;
    }
    if (!go && !verdict.needsDownload.length) return;
    progressToast.showProgressToast("integrity-repair", t("正在修复完整性…（只做本地能做的部分）"));
    try {
      const repaired = await call<RepairReply>("repair_integrity");
      const after = (repaired && repaired.integrity) || {};
      const still = integrityVerdict(after);
      if (still.needsDownload.length) {
        const again = await showModalDialog({
          title: t("还有") + " " + still.needsDownload.length + " " + t("项要联网下载"),
          message: t("本地能做的都做完了；下面这些需要从网上取：") + "\n    "
            + still.needsDownload.join(t("、")) + "\n\n"
            + t("要现在跳到「下载」页下载吗？（那边会显示线路与进度，可暂停）"),
          okText: t("去下载页下载"),
          cancelText: t("稍后自己弄"),
        });
        if (again) goToDepsDownload(still.needsDownload);
      } else {
        await showModalDialog({
          title: still.bad.length
            ? t("修复完成，还有") + " " + still.bad.length + " " + t("项没修好")
            : t("完整性已修复"),
          message: still.bad.length
            ? still.lines.join("\n")
            : t("所有缺失项都已补齐。"),
          okText: t("知道了"),
          showCancel: false,
        });
      }
      await refreshState();
    } catch (e) {
      showToast(String((e as Error)?.message || t("修复失败")), "danger");
    } finally {
      progressToast.hideProgressToast("integrity-repair");
    }
  }

  /** 清空日志：先确认（默认聚焦「保留日志」），清成功后立刻重拉一次。 */
  async function clearLaunchLog(): Promise<void> {
    const ok = await showModalDialog({
      title: t("清空启动日志"),
      message: t("会清空 `runtime\\logs\\launch.log`。") + "\n\n"
        + t("排查问题时日志很有用，建议**先导出一份诊断包**再清。"),
      okText: t("清空"),
      cancelText: t("保留日志"),
      focusCancel: true,
    });
    if (!ok) return;
    const result = await run("clear_launch_log") as Record<string, unknown> | null;
    if (result && result.ok !== false) {
      showToast(t("启动日志已清空"), "success");
      logText.value = "";
      await pullLaunchLog();
    }
  }

  // ── 生命周期（KeepAlive：切走切回状态还在）────────────────────────────────
  onMounted(() => {
    void refreshGameLive();
    if (!liveTimer) liveTimer = setInterval(() => { void refreshGameLive(); }, GAME_POLL_MS);
    // 杀毒检测走 PowerShell（1~3 秒），页面一加载就发、**不 await**：点启动时结果通常已经回来了。
    call<AntivirusReply>("antivirus_check")
      .then((reply) => { antivirusInfo.value = reply || null; })
      .catch(() => {});
  });

  // 官方文件修复补完 ⇒ 下载页置 autoLaunchPending 并切回本页：直接再跑一次一键启动。
  onActivated(() => {
    if (!store.autoLaunchPending) return;
    store.autoLaunchPending = false;
    if (running.value) return;
    void oneClick();
  });

  onUnmounted(() => {
    stopLogPolling();
    if (liveTimer) { clearInterval(liveTimer); liveTimer = null; }
  });

  return {
    // 状态
    running, hotReloading, gameLive, stage, status, layout, renderNotice,
    switchRows, logText, logLineList, logBadge, edition,
    // 动作
    oneClick, hotReload, toggleSwitch, checkIntegrity, clearLaunchLog, run,
  };
}
