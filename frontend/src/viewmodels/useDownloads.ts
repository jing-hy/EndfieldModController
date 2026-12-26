// SPDX-License-Identifier: AGPL-3.0-only
// 下载页的**视图模型**：这一屏该显示什么、动作按什么顺序走。
//
// 分工（整洁架构）：
//   · 领域层 domain/downloads 管判断（分区 / 进度口径 / 速度格式 / 停滞判定）；
//   · 本层管编排与状态（轮询、控制动作、从别的页送来的标志、弹窗、采样记忆）；
//   · 视图层（DownloadsPage + components/downloads/*）只吃属性、只发事件。
//
// ⚠️ 两条踩过坑的设计约束（改之前先读 pages/DownloadsPage.vue 的历史注释）：
//   ① 数据只来自后端快照，前端**不再自己累积日志**（否则切走再回来日志就空了）；
//   ② 进度一律字节口径优先（项数口径下 138 MB 资产包只算 1 项，进度条会长时间不动）。
import { computed, onActivated, onDeactivated, onMounted, onUnmounted, ref } from "vue";
import { call } from "../lib/bridge.js";
import { showModalDialog, showToast } from "../lib/dialog.js";
import { t } from "../lib/i18n.js";
import { sleep } from "../lib/util.js";
import { humanSize } from "../domain/format";
import { loadSettings } from "../lib/settings.js";
import { refreshState, store } from "../store.js";
import {
  activeTaskCount,
  avatarStats,
  evaluateStall,
  isActiveStatus,
  itemPercent,
  officialItemTone,
  officialStats,
  progressText,
  queueStats,
  sampleOf,
  splitItems,
  speedText,
  stalledSeconds,
  taskOf,
  taskPercent,
  totalSpeed,
  type DownloadItem,
  type DownloadTask,
  type DownloadsSnapshot,
  type ProgressSample,
  type StallVerdict,
} from "../domain/downloads";

/** 队列轮询间隔（与旧实现一致：1 秒）。 */
export const POLL_INTERVAL_MS = 1000;

/** 汇总卡的四种状态（决定角标文字与统计格显示什么）。 */
export type SummaryState = "loading" | "error" | "idle" | "active";

/** 一格统计（视图只负责摆位置）。 */
export interface SummaryCell {
  key: string;
  label: string;
  value: string;
}

/** 日志框的一行（分级着色在视图里做，判断在这里）。 */
export interface LogEntry {
  text: string;
  tone: "" | "danger" | "success";
}

/** 一项的停滞视图数据。 */
export interface StallInfo {
  verdict: StallVerdict;
  seconds: number;
}

/** 控制动作名（与后端 downloads_* 一一对应）。 */
export type ControlAction = "pause" | "resume" | "cancel" | "clear";

const METHODS: Record<ControlAction, "downloads_pause" | "downloads_resume" | "downloads_cancel" | "downloads_clear"> = {
  pause: "downloads_pause",
  resume: "downloads_resume",
  cancel: "downloads_cancel",
  clear: "downloads_clear",
};

const DONE_TEXT: Record<ControlAction, string> = {
  pause: "已暂停（断点保留，点「继续」可接着下）",
  resume: "已继续下载",
  cancel: "已终止（半成品已清掉）",
  clear: "已清除下载记录",
};

export function useDownloads() {
  const tasks = ref<DownloadTask[]>([]);
  /** 首份快照是否已经拿到（之前的「当前空闲」会误导成"真没有任务"）。 */
  const loaded = ref(false);
  /** 首份快照失败的人话（轮询失败不写这里，免得每秒都变）。 */
  const errorMessage = ref("");
  const draft = ref("");
  const starting = ref(false);
  /** 正在请求中的控制动作（按钮据此禁用，避免连点发两次）。 */
  const controlBusy = ref("");

  let timer: ReturnType<typeof setInterval> | null = null;
  // 每一项的"字节数上次变化的时刻"——停滞判定要靠它算"多久没动"。
  const samples = new Map<string, ProgressSample>();
  const stalls = ref<Record<string, StallInfo>>({});

  const modTask = computed(() => taskOf(tasks.value, "mods"));
  const depTask = computed(() => taskOf(tasks.value, "deps"));
  const avatarTask = computed(() => taskOf(tasks.value, "avatars"));
  const officialTask = computed(() => taskOf(tasks.value, "official"));

  const split = computed(() => splitItems((modTask.value && modTask.value.items) || []));
  const pendingItems = computed(() => split.value.pending);
  const avatarDone = computed(() => Boolean(avatarTask.value && !avatarTask.value.running));
  const doneItems = computed(() => {
    const list = split.value.done.slice();
    if (avatarDone.value && avatarTask.value) {
      const done = Number(avatars.value.done || 0);
      const total = Number(avatars.value.total || done);
      list.push({
        id: "avatars-done",
        title: t("角色立绘"),
        status: "已入库",
        message: String(avatarTask.value.message || (done + " / " + total)),
      } as DownloadItem);
    }
    return list;
  });
  const queue = computed(() => queueStats(
    (modTask.value && modTask.value.items) || [],
    (modTask.value && modTask.value.counts) || null,
  ));
  const hasQueue = computed(() => queue.value.entries > 0);
  const hasDone = computed(() => doneItems.value.length > 0);
  const nothing = computed(
    () => !hasQueue.value && !depTask.value && !avatarTask.value && !officialTask.value,
  );
  /** 队列里没有待办了，但还留着已入库的记录（给一句"都下完了"的说明）。 */
  const queueAllDone = computed(
    () => hasQueue.value && pendingItems.value.length === 0 && hasDone.value,
  );

  const avatars = computed(() => avatarStats(avatarTask.value));

  // ── 官方文件修复卡要的读数（视图不自己算）─────────────────────────────────
  const official = computed(() => officialStats(officialTask.value));
  const officialRows = computed(() => {
    const items = (officialTask.value && officialTask.value.items) || [];
    return items.map((item, index) => ({
      key: String(item.relative || index),
      relative: String(item.relative || ""),
      status: String(item.status || ""),
      tone: officialItemTone(item.status),
      size: item.size ? humanSize(item.size) : "",
      message: String(item.message || ""),
    }));
  });
  const officialPercent = computed(() => taskPercent(officialTask.value));
  const officialText = computed(() => {
    const task = officialTask.value;
    if (task) {
      const total = Number(task.total_bytes || 0);
      if (total > 0) {
        return humanSize(Number(task.done_bytes || 0)) + " / " + humanSize(total);
      }
    }
    return official.value.done + " / " + official.value.total;
  });
  const officialBadge = computed(() => {
    const task = officialTask.value;
    const base = officialText.value;
    if (!task || !task.running) return base;
    const speed = speedText(task.speed_bps);
    return speed === "—" ? base : base + " · " + speed;
  });
  const officialCanRetry = computed(() => {
    const task = officialTask.value;
    if (!task || task.running) return false;
    return official.value.failed > 0 || official.value.remaining.length > 0 || !!task.cancelled;
  });

  // ── 依赖 / 组件卡要的读数 ─────────────────────────────────────────────────
  const depPercent = computed(() => taskPercent(depTask.value));
  const depText = computed(() => {
    const task = depTask.value;
    if (!task) return "";
    const total = Number(task.total_bytes || 0);
    if (total > 0) return humanSize(Number(task.done_bytes || 0)) + " / " + humanSize(total);
    return Math.round(taskPercent(task)) + "%";
  });
  const depBadge = computed(() => {
    const task = depTask.value;
    if (!task) return "";
    return task.running ? speedText(task.speed_bps) : String(task.status || "");
  });
  const activeCount = computed(() => activeTaskCount(tasks.value));
  const speedBps = computed(() => totalSpeed(tasks.value));

  const summaryState = computed<SummaryState>(() => {
    if (!loaded.value && errorMessage.value) return "error";
    if (!loaded.value) return "loading";
    return activeCount.value > 0 ? "active" : "idle";
  });

  const summaryBadge = computed(() => {
    if (summaryState.value === "error") return t("状态读取失败");
    if (summaryState.value === "loading") return t("正在读取下载状态…");
    if (summaryState.value === "active") return activeCount.value + " " + t("个进行中");
    return t("当前空闲");
  });

  const summaryCells = computed<SummaryCell[]>(() => {
    const pending = summaryState.value === "loading" || summaryState.value === "error";
    return [
      { key: "active", label: t("进行中的任务"), value: pending ? "—" : String(activeCount.value) },
      { key: "speed", label: t("总速度"), value: pending ? "—" : speedText(speedBps.value) },
      { key: "queue", label: t("Mod 队列"), value: pending ? "—" : String(queue.value.entries) },
      {
        key: "imported",
        label: t("本次已入库"),
        value: modTask.value ? String(queue.value.imported) : "—",
      },
    ];
  });

  /** 日志分级：行首 "!!" = 错误（危险色）、"✓" = 成功（成功色），其余保持常规色。 */
  const logEntries = computed<LogEntry[]>(() => {
    const lines = (depTask.value && depTask.value.log) || [];
    return lines.map((line) => {
      const text = String(line == null ? "" : line);
      if (text.startsWith("!!")) return { text, tone: "danger" as const };
      if (text.startsWith("✓")) return { text, tone: "success" as const };
      return { text, tone: "" as const };
    });
  });

  function stallOf(item: DownloadItem | null | undefined): StallInfo {
    const key = String((item && item.id) || "");
    return (key && stalls.value[key]) || { verdict: "idle", seconds: 0 };
  }

  /** 把一次快照落到界面状态上（停滞采样也在这里推进）。 */
  function applySnapshot(result: DownloadsSnapshot | null): void {
    const now = Date.now();
    const list = (result && result.tasks) || [];
    tasks.value = list;
    store.activeDownloads = Number(
      result && typeof result.active_mod_items === "number"
        ? result.active_mod_items + list.filter((t) => t && t.kind !== "mods" && t.running).length
        : ((result && result.active) || 0),
    );
    const next: Record<string, StallInfo> = {};
    const seen = new Set<string>();
    for (const task of list) {
      for (const item of (task && task.items) || []) {
        const key = String(item.id || "");
        if (!key || !isActiveStatus(item.status)) continue;
        seen.add(key);
        const previous = samples.get(key) || null;
        next[key] = {
          verdict: evaluateStall(previous, item, now),
          seconds: stalledSeconds(previous, now),
        };
        // 采样只在"字节数变了"时才推进 —— 否则每次轮询都把计时器清零，永远判不出停滞。
        const received = Number(item.received || 0);
        if (!previous || previous.received !== received) samples.set(key, sampleOf(item, now));
      }
    }
    for (const key of Array.from(samples.keys())) {
      if (!seen.has(key)) samples.delete(key);
    }
    stalls.value = next;
  }

  let refreshInFlight: Promise<void> | null = null;

  async function refresh(): Promise<void> {
    if (refreshInFlight) return refreshInFlight;
    const run = (async () => {
      try {
        const result = (await call("downloads_snapshot")) as DownloadsSnapshot | null;
        if (!result || result.ok === false) {
          if (!loaded.value) errorMessage.value = t("读不到下载状态，点「重试」再试。");
          return;
        }
        errorMessage.value = "";
        loaded.value = true;
        applySnapshot(result);
        maybeSuggestOffline(depTask.value);
        // Mod 下载刚跑完 ⇒ 主动刷新一次 Mod 库（服装/辅助页无需手动重扫）
        maybeRefreshLibraryAfterMods();
        // 角色立绘刚下完 ⇒ 归入「已下载」并自动跳回服装页
        maybeReturnAfterAvatars();
        // 官方文件修复跑完 ⇒ 若这次是启动页送来的，回启动页继续启动
        maybeResumeAfterRepair();
      } catch {
        // 轮询失败保持上一次的显示，不打扰用户；但首屏一次都没拿到要说清楚。
        if (!loaded.value) errorMessage.value = t("读不到下载状态，点「重试」再试。");
      } finally {
        if (refreshInFlight === run) refreshInFlight = null;
      }
    })();
    refreshInFlight = run;
    return run;
  }

  /** 用户在出错态手动重试。 */
  async function retry(): Promise<void> {
    errorMessage.value = "";
    await refresh();
  }

  let modsWereRunning = false;
  async function maybeRefreshLibraryAfterMods(): Promise<void> {
    const running = Boolean(modTask.value && modTask.value.running);
    if (modsWereRunning && !running) {
      try {
        await call("scan");
        await refreshState();
        loadSettings();
      } catch {
        /* 刷新失败不影响下载页显示 */
      }
    }
    modsWereRunning = running;
  }

  let avatarsWereRunning = false;
  function maybeReturnAfterAvatars(): void {
    const task = avatarTask.value;
    const running = Boolean(task && task.running);
    if (avatarsWereRunning && !running && task) {
      showToast(t("角色立绘已下载完成，已返回服装页"), "success");
      store.tab = "library";
    }
    avatarsWereRunning = running;
  }

  // ★ 下载失败 ⇒ 建议改用离线依赖包（后端只在**真失败**时给 offline_hint；
  //   中途"换线路/重试"是正常自动切换，不算失败）。同一条提示只弹一次。
  let hintShown = "";
  async function maybeSuggestOffline(task: DownloadTask | null): Promise<void> {
    const hint = task && (task as Record<string, unknown>).offline_hint;
    if (!hint || task?.running || hintShown === String(hint)) return;
    hintShown = String(hint);
    const ok = await showModalDialog({
      title: t("组件下载失败"),
      message: String(hint) + "\n\n" + t("拿到包后到依赖页点「导入依赖包…」。"),
      okText: t("知道了"),
      cancelText: t("去依赖页导入"),
    });
    if (!ok) store.tab = "dependencies";
  }

  // ── 开始下载（粘贴网址）────────────────────────────────────────────────────
  async function submit(): Promise<void> {
    const value = String(draft.value || "").trim();
    if (!value) {
      await showModalDialog({ title: t("还没填网址"), message: t("把下载网址粘进来，一行一个。"), okText: t("知道了"), showCancel: false });
      return;
    }
    if (starting.value) return;
    starting.value = true;
    try {
      const result = (await call("start_mod_download", value)) as Record<string, unknown> | null;
      if (!result || result.ok === false) {
        await showModalDialog({
          title: t("没能开始下载"),
          message: String((result && result.message) || t("未知原因")),
          okText: t("知道了"),
          showCancel: false,
        });
        return;
      }
      draft.value = "";
      const queued = Number((result && (result.queued || result.total)) || 0);
      showToast(t("已加入下载队列（共") + " " + queued + " " + t("个），下方可看进度"), "success");
      // 任务已经进队列了；这里只把 store 里的活跃数抬起来（徽标与汇总卡都读它）
      store.autoStartModDownload = true;
      store.activeDownloads = Math.max(store.activeDownloads, 1);
      await refresh();
    } catch {
      /* call 已经弹过错误窗 */
    } finally {
      starting.value = false;
    }
  }

  function setDraft(value: string): void {
    draft.value = String(value == null ? "" : value);
  }

  // ── 任务控制（与后端 downloads_* 一一对应）────────────────────────────────
  async function control(act: ControlAction): Promise<void> {
    const method = METHODS[act];
    if (!method || controlBusy.value) return;
    if (act === "cancel") {
      // 破坏性动作：写清后果 + 默认聚焦安全项（项目既定规矩）
      const ok = await showModalDialog({
        title: t("终止下载"),
        message: t("会停下所有任务，已下完的部分也会清掉。") + "\n\n"
          + t("确定终止吗？") + "\n"
          + t("（只想暂存进度请选「暂停」。）"),
        okText: t("终止并清理"),
        cancelText: t("继续下载"),
        focusCancel: true,
      });
      if (!ok) return;
    }
    controlBusy.value = act;
    try {
      const result = (await call(method, "")) as Record<string, unknown> | null;
      if (result && result.ok === false) {
        showToast(String(result.message || t("操作失败")), "danger");
        return;
      }
      if (result && Number(result.resumed) === 0 && act === "resume") {
        showToast(t("没有可继续的任务"), "info");
      } else if (act !== "pause") {
        // ⚠️ 暂停**不弹提示**（2026-12-12 用户：「下载页暂停不应该专门弹窗」）：
        // 它是常规操作，按下后卡片当场变成「已暂停 + 继续」，再飘一条提示只是噪音。
        // 失败仍然弹（上一分支）；终止/继续/清除保留提示 —— 它们的后果不是一眼可见。
        showToast(t(DONE_TEXT[act]), act === "cancel" ? "warn" : "success");
      }
    } catch {
      return; // call 已经弹过错误窗
    } finally {
      controlBusy.value = "";
    }
    if (act !== "pause") {
      await sleep(250);   // 给后端一点时间落状态
    }
    await refresh();
  }

  // ── 打开位置 ───────────────────────────────────────────────────────────────
  async function openDir(): Promise<void> {
    try {
      const result = (await call("open_download_dir")) as Record<string, unknown> | null;
      if (result && result.ok === false) showToast(String(result.message || t("打不开下载目录")), "danger");
    } catch {
      /* call 已经弹过错误窗 */
    }
  }

  async function openPath(path: unknown): Promise<void> {
    const target = String(path || "");
    if (!target) return;
    try {
      const result = (await call("open_path_in_explorer", target, true)) as Record<string, unknown> | null;
      if (result && result.ok === false) showToast(String(result.message || t("打不开这个位置")), "danger");
      else if (result && result.message) showToast(String(result.message), "info");
    } catch {
      /* call 已经弹过错误窗 */
    }
  }

  // ── 依赖 / 组件下载：没有暂停语义（ensure_all 是一条顺下来的流程）──────────
  async function startDeps(note = ""): Promise<void> {
    if (depTask.value && depTask.value.running) return;   // 已经在跑，别重复触发
    try {
      await call("start_full_update");
      if (note) showToast(note, "info");
    } catch {
      return;
    }
    await sleep(300);
    await refresh();
  }

  // ★ 启动页发现「缺系统模块」时把用户送到这里，本页自动从官方 CDN 补回，
  //   补完再把他送回启动页继续启动（用户已经点过一键启动了，不再弹确认框）。
  const waitingRepairResume = ref(false);

  function cancelRepairResume(): void {
    waitingRepairResume.value = false;
    store.resumeLaunchAfterRepair = false;
  }

  async function cancelOfficialRepair(): Promise<void> {
    cancelRepairResume();
    try {
      await call("game_original_cancel_repair");
      showToast(t("已取消官方文件修复"), "info");
    } catch { /* call() 已弹错误 */ }
    await refresh();
  }

  async function retryOfficialRepair(): Promise<void> {
    await startOfficialRepair();
  }

  function resumeLaunch(): void {
    waitingRepairResume.value = false;
    store.resumeLaunchAfterRepair = false;
    store.autoLaunchPending = true;      // 启动页 onActivated 看到就直接再启动一次
    store.tab = "launch";
  }

  function abortLaunchRepairResume(fromLaunch: boolean): void {
    cancelRepairResume();
    if (fromLaunch) {
      store.autoLaunchPending = false;   // 拉取失败只回启动页，绝不自动拉起 XXMI
      store.tab = "launch";
    }
  }

  async function startOfficialRepair(): Promise<void> {
    const note = store.autoStartOfficialNote || "";
    const fromLaunch = !!store.resumeLaunchAfterRepair;
    store.autoStartOfficialNote = "";
    if (note) showToast(note, "info");
    try {
      let start = (await call("game_original_apply_repair")) as Record<string, unknown> | null;
      // 还没有官方基线 ⇒ 先自动拉一次再重试（用户要的是"自动补回"）
      if (start && start.ok === false && String(start.state || "") === "official_unknown") {
        showToast(t("正在获取官方文件信息…"), "info");
        await call("game_original_fetch_official");
        start = (await call("game_original_apply_repair")) as Record<string, unknown> | null;
      }
      const plan = (start && start.plan && typeof start.plan === "object")
        ? (start.plan as Record<string, unknown>)
        : null;
      const probeFailed = plan && Array.isArray(plan.probe_failed) ? plan.probe_failed.length : 0;
      if (!start || start.ok === false) {
        showToast(String((start && start.message) || t("修复没能开始")), "danger");
        abortLaunchRepairResume(fromLaunch);
      } else if (start.nothing_to_do) {
        if (probeFailed > 0 || (plan && plan.ok === false)) {
          showToast(String(start.message || t("修复没能开始")), "danger");
          abortLaunchRepairResume(fromLaunch);
        } else {
          resumeLaunch();                    // 没有要补的（可能已被别处补过）⇒ 回去继续启动
        }
      } else {
        waitingRepairResume.value = fromLaunch;
        showToast(String(start.message || t("已开始补回官方文件")), "success");
      }
    } catch {
      abortLaunchRepairResume(fromLaunch);
    }
    await sleep(300);
    await refresh();
  }

  // 官方修复跑完（running 由 true 变 false）⇒ 决定要不要回启动页继续启动。
  // 还有文件没补回就**不硬启动**（再启动只会又崩一次），如实说出来。
  function maybeResumeAfterRepair(): void {
    if (!waitingRepairResume.value) return;
    const task = officialTask.value;
    if (!task || task.running) return;
    const failed = Number((task.counts && task.counts.failed) || 0);
    const remaining = ((task.verify && task.verify.remaining) || []) as string[];
    if (task.cancelled || failed > 0 || remaining.length) {
      cancelRepairResume();
      const why = remaining.length
        ? t("还有") + " " + remaining.length + " " + t("个文件没补回，先不自动启动")
        : (failed > 0 ? t("有") + " " + failed + " " + t("个文件修复失败，先不自动启动") : t("已取消修复，先不自动启动"));
      showToast(why, "danger");
      return;
    }
    resumeLaunch();
  }

  // 别的页面把我送过来时带的三面旗：
  //  * autoStartModDownload：Mod 下载那一步后端已经在跑了，接上轮询即可；
  //  * autoStartDeps：组件/依赖下载要由本页发起；
  //  * autoStartOfficialRepair：缺系统模块，自动从官方 CDN 补回。
  // ⚠️ 先清标志再动手：本函数会被 onMounted 与 onActivated 各调一次（首次进入两者都会触发），
  //   清标志在前 ⇒ 第二次什么都不做，不会重复起任务。
  async function consumeAutoStart(): Promise<void> {
    if (store.autoStartModDownload) {
      store.autoStartModDownload = false;
      await refresh();
    }
    if (store.autoStartDeps) {
      store.autoStartDeps = false;
      const note = store.autoStartDepsNote || "";
      store.autoStartDepsNote = "";
      await startDeps(note || t("开始补齐组件…"));
    }
    if (store.autoStartOfficialRepair) {
      store.autoStartOfficialRepair = false;
      await startOfficialRepair();
    }
  }

  function startPolling() {
    if (!timer) {
      timer = setInterval(() => {
        if (!document.hidden) void refresh();
      }, POLL_INTERVAL_MS);
    }
  }
  function stopPolling() {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
  }

  onMounted(async () => {
    await refresh();
    startPolling();
    await consumeAutoStart();
  });
  // ⚠️⚠️ KeepAlive 下 onMounted 只跑一次（App.vue 用 <KeepAlive> 包页面）。
  // 切走时暂停轮询，切回时恢复并立即刷新一次。
  onActivated(async () => {
    startPolling();
    void refresh();
    await consumeAutoStart();
  });
  onDeactivated(() => {
    stopPolling();
  });
  onUnmounted(() => {
    stopPolling();
  });

  return {
    // 数据
    tasks, loaded, errorMessage, modTask, depTask, avatarTask, avatarDone, officialTask,
    pendingItems, doneItems, queue, hasQueue, hasDone, nothing, queueAllDone,
    avatars, activeCount, summaryState, summaryBadge, summaryCells, logEntries, stalls,
    official, officialRows, officialPercent, officialText, officialBadge, officialCanRetry,
    depPercent, depText, depBadge,
    // 输入与动作
    draft, starting, controlBusy, setDraft, submit, control, openDir, openPath,
    refresh, retry, cancelOfficialRepair, retryOfficialRepair, stallOf,
    // 供模板判断的纯函数（都是领域层的再导出，避免视图自己算）
    itemProgressText: progressText,
    itemPercent,
    taskPercent,
    speedText,
  };
}